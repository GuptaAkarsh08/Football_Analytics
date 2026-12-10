import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from kafka import KafkaProducer

TOPIC = "raw.live_events"
MATCH_ID = 3869685      # ← apna final ka match_id
SPEED = 60              # 60x fast: 1 match-minute = 1 asli second

EVENTS_FILE = Path(__file__).resolve().parents[1] / "Data" / "live" / "final_events.jsonl"

producer = KafkaProducer(
    bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    key_serializer=lambda k: str(k).encode("utf-8"),
)

prev_sec = None
sent = 0

with open(EVENTS_FILE) as f:
    for line in f:
        event = json.loads(line)

        # match ka time seconds mein
        game_sec = event["minute"] * 60 + event["second"]

        # pichhle event se kitna gap tha → utna (60x chhota) ruko
        if prev_sec is not None:
            gap = max(game_sec - prev_sec, 0)
            time.sleep(gap / SPEED)
        prev_sec = game_sec

        event["match_id"] = MATCH_ID
        event["_sent_at"] = datetime.now(timezone.utc).isoformat()

        producer.send(TOPIC, key=MATCH_ID, value=event)
        sent += 1

        if event["type"] == "Shot":
            print(f"{event['minute']}' SHOT  {event['team']} — {event['player']} → {event['shot_outcome']}")
        elif sent % 500 == 0:
            print(f"... {sent} events sent (minute {event['minute']})")

producer.flush()
print("done. total sent:", sent)