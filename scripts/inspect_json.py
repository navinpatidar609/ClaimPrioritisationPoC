import json
from pathlib import Path

# Project root
project_root = Path(__file__).resolve().parent.parent

json_file = project_root / "raw_json" / "operation_sindoor.json"

print("Looking for:")
print(json_file)

with open(json_file, "r", encoding="utf-8") as f:
    data = json.load(f)

print("\nTop-level keys:")
print(data.keys())

tweets = data.get("tweets", [])

print("\nNumber of tweets:", len(tweets))

if tweets:
    print("\n========== FIRST TWEET ==========\n")
    print(json.dumps(tweets[0], indent=4, ensure_ascii=False))
    