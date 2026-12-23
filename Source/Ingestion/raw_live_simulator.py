import json, os, time
from datetime import datetime, timezone
from pathlib import Path
from kafka import KafkaProducer

TOPIC = "raw.live_events"
SPEED = 60
MAX_SLEEP = 2          # do slots ke beech ka lamba gap → bas 2 sec ruko
EVENTS_FOLDER = Path(__file__).resolve().parents[1] / "Data" / "live"

# ① + ② saari files padho, har event ka replay time nikalo
all_events = []
for file in sorted(EVENTS_FOLDER.glob("events_*.jsonl")):          # final_events.jsonl nahi aayega
    clock = 0
    with open(file) as f:
        for line in f:
            e = json.loads(line)
            kickoff = datetime.strptime(f"{e['match_date']} {e['kick_off'][:8]}", "%Y-%m-%d %H:%M:%S") \
                              .replace(tzinfo=timezone.utc).timestamp()
            clock = max(clock, e["minute"] * 60 + e["second"])       # half-time pe peeche na jaaye
            e["_replay_ts"] = kickoff + clock
            all_events.append(e)
    print("loaded:", file.name)

# ③ ek baar sort — same din ke matches mix, dates aage
all_events.sort(key=lambda e: (e["_replay_ts"], e["match_id"], e["index"]))
print("total events:", len(all_events))

# ④ ek producer, ek loop
producer = KafkaProducer(
    bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    key_serializer=lambda k: str(k).encode("utf-8"),
)

prev = None
for sent, e in enumerate(all_events, start=1):
    if prev is not None:
        time.sleep(min(max(e["_replay_ts"] - prev, 0) / SPEED, MAX_SLEEP))
    prev = e["_replay_ts"]

    e["_sent_at"] = datetime.now(timezone.utc).isoformat()
    producer.send(TOPIC, key=e["match_id"], value=e)                  # apna match_id = apna partition

    if e["type"] == "Shot" and e["shot_outcome"] == "Goal":
        print(f"{e['match_date']} {e['minute']}' GOAL ⚽ {e['team']} — {e['player']}")
    elif sent % 2000 == 0:
        print(f"... {sent} sent ({e['match_date']})")

producer.flush()
print("done. total sent:", len(all_events))