from statsbombpy import sb
from pathlib import Path

print('display.width',200)
comps = sb.competitions()
# print(type(comps))
# comps.to_csv('/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/statsbomb_data.csv')
# print(comps.columns)
# print(comps.competition_name," ",comps.competition_id," ",comps.season_id)

# matches
matches = sb.matches(competition_id=43,season_id=106)
last = matches.sort_values("match_date").tail(3)
matches_count = matches.groupby(["match_date", "kick_off"]).size()
same_matches = matches_count[matches_count > 1].reset_index(name="n")

matchday = matches.merge(same_matches, on=["match_date", "kick_off"])
# print("matchday matches:", len(matchday))
# print(matchday[["match_date", "kick_off", "match_id", "home_team", "away_team", "home_score", "away_score"]]
#       .sort_values(["match_date", "kick_off"])
#       .to_string(index=False))
cols = ["id", "index", "period", "timestamp", "minute", "second",
        "type", "team", "player", "location", "shot_outcome", "pass_outcome",
        "match_id", "match_date", "kick_off"]
out_dir = Path(__file__).resolve().parents[1] / "Data" / "live"
out_dir.mkdir(parents=True, exist_ok=True)

for m in matchday.itertuples():
    new_events = sb.events(match_id=m.match_id)
    new_events["match_id"] = m.match_id          # ← match ki info har event mein
    new_events["match_date"] = m.match_date
    new_events["kick_off"] = m.kick_off
    match_events = new_events[cols].sort_values("index")
    out_file = out_dir / f"events_{m.match_id}.jsonl"
    match_events.to_json(out_file, orient="records", lines=True)
    print(m.match_id, m.home_team, "vs", m.away_team, "→", len(match_events), m.match_date, "events saved")

# # events
# events = sb.events(match_id='3869685')
# events.to_csv(Path(__file__).resolve().parents[1] / "Data" / "statsbomb_events.csv")
# print("\nevents:", len(events))
# print("columns:", len(events.columns))
# print(events["type"].value_counts().head(15))
# cols = ["period", "minute", "second", "type", "team", "player"]
# print(events.sort_values(["period", "minute", "second"])[cols].head(10))
# shots = events[events['type'] == 'Shot']
# print('Shots',len(shots))


# keep = ["id", "index", "period", "timestamp", "minute", "second",
#         "type", "team", "player", "location", "shot_outcome", "pass_outcome"]

# final_events = events[keep].sort_values('index')
# out_dir = Path(__file__).resolve().parents[1] / "Data" / "live"
# out_dir.mkdir(parents=True, exist_ok=True)
# out_file = out_dir / "final_events.jsonl"

# final_events.to_json(out_file, orient="records", lines=True)
# print("saved:", len(final_events), "events →", out_file)
# print(final_events.head(3).to_json(orient="records", lines=True))