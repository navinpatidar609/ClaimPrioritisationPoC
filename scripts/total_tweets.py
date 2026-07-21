import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

json_files = list((PROJECT_ROOT / "raw_json").glob("*.json"))

total_tweets = 0

for file in json_files:
    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)

    for response in data["responses"]:
        total_tweets += len(response["tweets"])

print(f"Total Tweets: {total_tweets}")