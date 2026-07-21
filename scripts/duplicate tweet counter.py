from pathlib import Path
import json
import pandas as pd

# ------------------------------------------------------------
# Project Paths
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_JSON = PROJECT_ROOT / "raw_json"
OUTPUT = PROJECT_ROOT / "scripts" / "duplicate_count.csv"

# ------------------------------------------------------------
# Check folder
# ------------------------------------------------------------

if not RAW_JSON.exists():
    raise FileNotFoundError(f"Folder not found:\n{RAW_JSON}")

json_files = list(RAW_JSON.glob("*.json"))

if not json_files:
    raise FileNotFoundError(f"No JSON files found in:\n{RAW_JSON}")

print(f"Found {len(json_files)} JSON files.\n")

# ------------------------------------------------------------
# Load all tweets
# ------------------------------------------------------------

all_tweets = []

for json_file in json_files:
    print(f"Reading {json_file.name}")

    try:
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        responses = data.get("responses", [])

        for response in responses:
            tweets = response.get("tweets", [])
            all_tweets.extend(tweets)

    except Exception as e:
        print(f"Could not read {json_file.name}: {e}")

print(f"\nTotal tweets loaded: {len(all_tweets)}")

if not all_tweets:
    raise ValueError("No tweets were extracted from the JSON files.")

# ------------------------------------------------------------
# Create DataFrame
# ------------------------------------------------------------

df = pd.DataFrame(all_tweets)

# ------------------------------------------------------------
# Verify Tweet ID column
# ------------------------------------------------------------

if "id" not in df.columns:
    raise ValueError(f"'id' column not found.\nAvailable columns:\n{list(df.columns)}")

# ------------------------------------------------------------
# Count duplicates
# ------------------------------------------------------------

total_tweets = len(df)
unique_tweets = df["id"].nunique()
duplicate_tweets = total_tweets - unique_tweets

duplicate_df = (
    df[df.duplicated(subset="id", keep=False)]
    .sort_values("id")
)

# ------------------------------------------------------------
# Save duplicate records
# ------------------------------------------------------------

duplicate_df.to_csv(OUTPUT, index=False)

# ------------------------------------------------------------
# Print Results
# ------------------------------------------------------------

print("\n" + "=" * 60)
print("DUPLICATE TWEET REPORT")
print("=" * 60)
print(f"Total Tweets           : {total_tweets}")
print(f"Unique Tweet IDs       : {unique_tweets}")
print(f"Duplicate Tweet IDs    : {duplicate_tweets}")
print(f"Duplicate Records Saved: {len(duplicate_df)}")
print(f"CSV Output             : {OUTPUT}")
print("=" * 60)