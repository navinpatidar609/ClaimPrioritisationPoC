import json
from pathlib import Path
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_JSON = PROJECT_ROOT / "raw_json"

hour_counter = Counter()

for file in RAW_JSON.glob("*.json"):

    print(f"Reading {file.name}")
    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)

    for response in data["responses"]:
        for tweet in response["tweets"]:

            created = tweet.get("createdAt")

            if not created:
                continue

            try:
                dt = datetime.strptime(
                    created,
                    "%a %b %d %H:%M:%S %z %Y"
                )

                dt = dt.astimezone(
                    ZoneInfo("Asia/Kolkata")
                )

                hour_counter[dt.hour] += 1

            except Exception:
                pass

print("\nTweets by Hour (IST)\n")

for hour in range(24):
    print(
        f"{hour:02d}:00 - {hour:02d}:59 : {hour_counter[hour]}"
    )