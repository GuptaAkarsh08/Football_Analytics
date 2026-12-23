"""
Football Analytics dashboard.

Reads the Silver and Gold Delta tables straight from Source/Data with the
`deltalake` library (no Spark needed) and shows:

  Live now   - every replayed match: score, minute, goals, 5-minute shot chart
  Results    - finished league matches from the batch track
  Standings  - league tables
  Scorers    - top scorers per league

Run from the project root:
    pip install -r Source/Serving/requirements.txt
    streamlit run Source/Serving/dashboard.py
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from deltalake import DeltaTable

DATA = Path(__file__).resolve().parents[1] / "Data"

TABLES = {
    "live_events": DATA / "silver" / "live_events",
    "live_team_5min": DATA / "gold" / "live_team_5min",
    "matches": DATA / "silver" / "matches",
    "standings": DATA / "silver" / "standings",
    "scorers": DATA / "silver" / "scorers",
}

# Which job fills each table, shown when a table is missing.
JOBS = {
    "live_events": "Processing/Silver_live_events.py",
    "live_team_5min": "Processing/Gold_live_team_5min.py",
    "matches": "Processing/Silver_matches.py",
    "standings": "Processing/Silver_Standings.py",
    "scorers": "Processing/Silver_Scorers.py",
}

LEAGUES = {"PL": "Premier League", "PD": "La Liga", "SA": "Serie A", "BL1": "Bundesliga", "FL1": "Ligue 1"}

PITCH = "#0f5132"
RED = "#c8102e"

st.set_page_config(page_title="Football Analytics", page_icon="⚽", layout="wide")


# ---------------------------------------------------------------- reading ---

@st.cache_data(ttl=10, show_spinner=False)
def read_table(name: str, columns: tuple | None = None) -> pd.DataFrame | None:
    """Read one Delta table into pandas. Returns None if the table doesn't exist yet.
    Cached for 10 seconds, so the live tab picks up new streaming batches."""
    path = TABLES[name]
    if not (path / "_delta_log").exists():
        return None
    # flatten() turns struct columns such as window{start, end} into window.start / window.end
    table = DeltaTable(str(path)).to_pyarrow_table(columns=list(columns) if columns else None).flatten()
    return table.to_pandas()


def missing(name: str) -> None:
    st.info(f"No data yet for **{name}**. Run `Source/{JOBS[name]}` first, then refresh.")


# ------------------------------------------------------------- live logic ---

def match_summary(events: pd.DataFrame) -> pd.DataFrame:
    """One row per match: teams, score, current minute, status."""
    rows = []
    for match_id, ev in events.groupby("match_id"):
        ev = ev.sort_values("index")

        # Team order: the first team to appear (Starting XI comes first) is shown on the left.
        teams = list(dict.fromkeys(ev["team"].dropna()))[:2]
        if len(teams) < 2:
            continue
        home, away = teams

        # A goal is a shot that went in, or an own goal credited to the team that benefits.
        goal = ((ev["type"] == "Shot") & (ev["shot_outcome"] == "Goal")) | (ev["type"] == "Own Goal For")
        goals = ev[goal]
        score_home = int((goals["team"] == home).sum())
        score_away = int((goals["team"] == away).sum())

        last = ev.iloc[-1]
        ended = ((ev["type"] == "Half End") & (ev["period"] >= 2)).sum() >= 2  # both teams log a Half End
        status = "FT" if ended else f"{int(last['minute']) + 1}'"            # StatsBomb minute 0 = 1st minute

        rows.append({
            "match_id": match_id,
            "date": last["match_date"],
            "kick_off": str(last["kick_off"])[:5],
            "home": home,
            "away": away,
            "home_goals": score_home,
            "away_goals": score_away,
            "status": status,
            "events": len(ev),
        })
    return pd.DataFrame(rows).sort_values(["date", "kick_off", "home"]) if rows else pd.DataFrame()


def goal_list(events: pd.DataFrame, match_id) -> pd.DataFrame:
    ev = events[events["match_id"] == match_id].sort_values("index")
    shot_goal = (ev["type"] == "Shot") & (ev["shot_outcome"] == "Goal")
    own_goal = ev["type"] == "Own Goal For"
    g = ev[shot_goal | own_goal].copy()
    g["Minute"] = (g["minute"] + 1).astype(str) + "'"
    g["Scorer"] = g["player"].fillna("Own goal")
    g.loc[g["type"] == "Own Goal For", "Scorer"] = "Own goal"
    return g[["Minute", "team", "Scorer"]].rename(columns={"team": "Team"})


# ------------------------------------------------------------------- page ---

st.title("⚽ Football Analytics")
st.caption("Silver and Gold Delta tables from the batch and live pipelines. The live tab refreshes every 10 seconds.")

tab_live, tab_results, tab_table, tab_scorers = st.tabs(["🔴 Live now", "Results", "Standings", "Top scorers"])


# ---- Live now -----------------------------------------------------------------
with tab_live:

    @st.fragment(run_every="10s")
    def live_tab():
        events = read_table("live_events", (
            "id", "index", "period", "minute", "second", "type", "team", "player",
            "shot_outcome", "match_id", "match_date", "kick_off",
        ))
        if events is None or events.empty:
            missing("live_events")
            return

        summary = match_summary(events)
        st.subheader(f"{len(summary)} matches · {len(events):,} events")

        # Match cards, grouped by kick-off slot
        for (date, ko), slot in summary.groupby(["date", "kick_off"], sort=True):
            st.markdown(f"**{date} · {ko}**")
            cols = st.columns(max(len(slot), 2))
            for col, m in zip(cols, slot.itertuples()):
                with col.container(border=True):
                    a, b, c = st.columns([5, 3, 5])
                    a.markdown(f"**{m.home}**")
                    b.markdown(f"<div style='text-align:center;font-size:26px;font-weight:700'>"
                               f"{m.home_goals} – {m.away_goals}</div>", unsafe_allow_html=True)
                    c.markdown(f"<div style='text-align:right'><b>{m.away}</b></div>", unsafe_allow_html=True)
                    colour = PITCH if m.status == "FT" else RED
                    st.markdown(f"<span style='color:{colour};font-weight:600'>{m.status}</span>"
                                f" &nbsp;·&nbsp; {m.events:,} events", unsafe_allow_html=True)

        st.divider()

        # Match detail
        labels = {f"{m.home} {m.home_goals}–{m.away_goals} {m.away}  ({m.date})": m.match_id
                  for m in summary.itertuples()}
        choice = st.selectbox("Match detail", list(labels), key="live_match")
        match_id = labels[choice]

        left, right = st.columns([1, 2])
        with left:
            st.markdown("**Goals**")
            goals = goal_list(events, match_id)
            if goals.empty:
                st.write("No goals.")
            else:
                st.dataframe(goals, hide_index=True, use_container_width=True)

        with right:
            gold = read_table("live_team_5min")
            if gold is None:
                missing("live_team_5min")
            else:
                g = gold[gold["match_id"] == match_id].copy()
                if g.empty:
                    st.write("No 5-minute windows for this match yet.")
                else:
                    start = g["window.start"].min()
                    g["From minute"] = ((g["window.start"] - start).dt.total_seconds() // 60).astype(int)
                    metric = st.radio("Per 5 minutes", ["Shots", "Passes", "Fouls_Committed"],
                                      horizontal=True, key="live_metric")
                    chart = (
                        alt.Chart(g)
                        .mark_bar()
                        .encode(
                            x=alt.X("From minute:O", title="Match minute (5-minute windows)"),
                            y=alt.Y(f"{metric}:Q", title=metric.replace("_", " ")),
                            color=alt.Color("team:N", title=None,
                                            scale=alt.Scale(range=[PITCH, RED])),
                            xOffset="team:N",
                            tooltip=["team", "From minute", "Shots", "Goals", "Passes", "Fouls_Committed"],
                        )
                        .properties(height=280)
                    )
                    st.altair_chart(chart, use_container_width=True)
                    st.caption(f"Gold: {len(g)} windows for this match, "
                               f"{int(g['Goals'].sum())} shot goals (own goals are not shots).")

    live_tab()


# ---- Results ------------------------------------------------------------------
with tab_results:
    matches = read_table("matches")
    if matches is None:
        missing("matches")
    else:
        matches = matches.sort_values("utc_date", ascending=False)
        days = sorted(matches["matchday"].dropna().unique())
        pick = st.multiselect("Matchday", days, default=days[-1:] if days else [])
        shown = matches[matches["matchday"].isin(pick)] if pick else matches
        shown = shown.assign(
            Date=shown["utc_date"].dt.strftime("%d %b %Y"),
            Score=shown["home_goals"].astype("Int64").astype(str) + " – " + shown["away_goals"].astype("Int64").astype(str),
        )
        st.dataframe(
            shown[["Date", "matchday", "home_team", "Score", "away_team", "result"]]
            .rename(columns={"matchday": "Matchday", "home_team": "Home", "away_team": "Away", "result": "Result"}),
            hide_index=True, use_container_width=True,
        )
        st.caption(f"{len(shown)} of {len(matches)} finished matches. "
                   "Silver matches has no league column yet, so all 5 leagues are mixed.")


# ---- Standings ----------------------------------------------------------------
with tab_table:
    standings = read_table("standings")
    if standings is None:
        missing("standings")
    else:
        codes = [c for c in LEAGUES if c in set(standings["league"])]
        league = st.radio("League", codes, format_func=LEAGUES.get, horizontal=True, key="table_league")
        t = standings[standings["league"] == league].sort_values("position")
        st.dataframe(
            t[["position", "team_name", "played", "won", "draw", "lost",
               "goals_for", "goals_against", "goal_diff", "points"]]
            .rename(columns={"position": "#", "team_name": "Team", "played": "P", "won": "W", "draw": "D",
                             "lost": "L", "goals_for": "GF", "goals_against": "GA", "goal_diff": "GD",
                             "points": "Pts"}),
            hide_index=True, use_container_width=True, height=36 * (len(t) + 1) + 4,
        )


# ---- Top scorers --------------------------------------------------------------
with tab_scorers:
    scorers = read_table("scorers")
    if scorers is None:
        missing("scorers")
    else:
        codes = [c for c in LEAGUES if c in set(scorers["league"])]
        league = st.radio("League", codes, format_func=LEAGUES.get, horizontal=True, key="scorer_league")
        s = scorers[scorers["league"] == league].sort_values(["goals", "assists"], ascending=False)
        chart = (
            alt.Chart(s)
            .mark_bar(color=PITCH)
            .encode(
                x=alt.X("goals:Q", title="Goals"),
                y=alt.Y("player_name:N", sort="-x", title=None),
                tooltip=["player_name", "team_name", "goals", "assists", "penalties", "played"],
            )
            .properties(height=32 * len(s) + 20)
        )
        st.altair_chart(chart, use_container_width=True)
        st.dataframe(
            s[["player_name", "team_name", "nationality", "played", "goals", "assists", "penalties"]]
            .rename(columns={"player_name": "Player", "team_name": "Team", "nationality": "Nationality",
                             "played": "Played", "goals": "Goals", "assists": "Assists", "penalties": "Penalties"}),
            hide_index=True, use_container_width=True,
        )
