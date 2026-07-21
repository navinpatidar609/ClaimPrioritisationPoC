"""
=============================================================
Growth-based Keyword Discovery
Project Chanakya
=============================================================

Reads every JSON inside raw_json/

Extracts:
    createdAt
    text

Generates:
    Hourly bigram/trigram frequencies

Output:
    growth_keywords.csv
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime

import pandas as pd

from nltk.util import ngrams
from nltk.corpus import stopwords
import nltk

# ------------------------------------------------------------
# First Run Only
# ------------------------------------------------------------

nltk.download("stopwords", quiet=True)

STOPWORDS = set(stopwords.words("english"))

# ------------------------------------------------------------
# Project Paths
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_JSON = PROJECT_ROOT / "raw_json"

OUTPUT = PROJECT_ROOT / "scripts" / "growth_keywords.csv"

# ------------------------------------------------------------
# Cleaning
# ------------------------------------------------------------

URL_RE = re.compile(r"http\S+")

MENTION_RE = re.compile(r"@\w+")

PUNCT_RE = re.compile(r"[^a-zA-Z0-9\s]")


def clean_text(text: str) -> str:

    text = text.lower()

    text = URL_RE.sub("", text)

    text = MENTION_RE.sub("", text)

    text = text.replace("#", "")

    text = PUNCT_RE.sub(" ", text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ------------------------------------------------------------
# Tokenizer
# ------------------------------------------------------------

def tokenize(text: str):

    words = text.split()

    return [

        w

        for w in words

        if len(w) > 2

        and w not in STOPWORDS

    ]


# ------------------------------------------------------------
# Extract Bigrams + Trigrams
# ------------------------------------------------------------

def extract_phrases(tokens):

    phrases = []

    for gram in ngrams(tokens, 2):

        phrases.append(" ".join(gram))

    for gram in ngrams(tokens, 3):

        phrases.append(" ".join(gram))

    return phrases


# ------------------------------------------------------------
# Read JSON Files
# ------------------------------------------------------------

def load_tweets():

    tweets = []

    json_files = sorted(

        RAW_JSON.glob("*.json")

    )

    print()

    print("=" * 60)

    print(f"Reading {len(json_files)} JSON files...")

    print("=" * 60)

    for file in json_files:

        print(file.name)

        with open(

            file,

            encoding="utf-8"

        ) as f:

            data = json.load(f)

        responses = data.get("responses", [])

        for response in responses:

            for tweet in response.get("tweets", []):

                text = tweet.get("text")

                created = tweet.get("createdAt")

                if not text or not created:

                    continue

                dt = datetime.strptime(

                    created,

                    "%a %b %d %H:%M:%S %z %Y"

                )

                tweets.append({

                    "time": dt,

                    "text": text

                })

    print()

    print(f"Tweets Loaded : {len(tweets)}")

    return pd.DataFrame(tweets)
# ------------------------------------------------------------
# Build Hourly Phrase Counts
# ------------------------------------------------------------

def build_hourly_counts(df):

    hourly = defaultdict(Counter)

    print()
    print("=" * 60)
    print("Building Hourly Phrase Counts...")
    print("=" * 60)

    for _, row in df.iterrows():

        hour = row["time"].replace(

            minute=0,
            second=0,
            microsecond=0

        )

        text = clean_text(row["text"])

        tokens = tokenize(text)

        if len(tokens) < 2:
            continue

        phrases = extract_phrases(tokens)

        hourly[hour].update(phrases)

    print(f"Hours Found : {len(hourly)}")

    return hourly


# ------------------------------------------------------------
# Growth Calculation
# ------------------------------------------------------------

def calculate_growth(hourly):

    print()
    print("=" * 60)
    print("Calculating Growth...")
    print("=" * 60)

    rows = []

    hours = sorted(hourly.keys())

    previous_totals = Counter()

    previous_hours = 0

    for hour in hours:

        counter = hourly[hour]

        for phrase, current in counter.items():

            # Ignore very small counts
            if current < 8:
                continue

            if previous_hours == 0:

                previous_avg = 0

            else:

                previous_avg = (

                    previous_totals[phrase]

                    /

                    previous_hours

                )

            growth = (

                current + 1

            ) / (

                previous_avg + 1

            )

            # Ignore tiny growth
            if growth < 3:
                continue

            rows.append({

                "Hour": hour,

                "Phrase": phrase,

                "Current Count": current,

                "Previous Avg": round(previous_avg, 2),

                "Growth": round(growth, 2)

            })

        # Update history AFTER scoring
        previous_totals.update(counter)

        previous_hours += 1

    growth_df = pd.DataFrame(rows)

    if growth_df.empty:

        print("No growth phrases found.")

        return growth_df

    growth_df = growth_df.sort_values(

        [

            "Growth",

            "Current Count"

        ],

        ascending=[False, False]

    )

    return growth_df
# ------------------------------------------------------------
# Save Results
# ------------------------------------------------------------

def save_results(df):

    if df.empty:

        print("Nothing to save.")

        return

    df.to_csv(

        OUTPUT,

        index=False,

        encoding="utf-8-sig"

    )

    print()
    print("=" * 60)
    print("Results Saved")
    print("=" * 60)
    print(OUTPUT)


# ------------------------------------------------------------
# Display Top Growth Keywords
# ------------------------------------------------------------

def print_top_keywords(df, top_n=100):

    if df.empty:

        return

    print()
    print("=" * 100)
    print(f"TOP {top_n} EMERGING KEYWORDS")
    print("=" * 100)

    for _, row in df.head(top_n).iterrows():

        print(

            f"{row['Phrase']:<45}"

            f"Current={row['Current Count']:>4}"

            f"  PrevAvg={row['Previous Avg']:>7}"

            f"  Growth={row['Growth']:>7}"

        )


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():

    print()
    print("=" * 60)
    print("Growth-based Keyword Discovery")
    print("=" * 60)

    # Load Tweets
    df = load_tweets()

    # Remove duplicate tweets (same tweet ID isn't available here,
    # so use text as a simple deduplication step)
    df = df.drop_duplicates(subset=["text"])

    print(f"Unique Tweets : {len(df)}")

    # Build hourly phrase counts
    hourly = build_hourly_counts(df)

    # Calculate growth
    growth_df = calculate_growth(hourly)

    # Save CSV
    save_results(growth_df)

    # Print Top 100
    print_top_keywords(growth_df, top_n=100)

    print()
    print("=" * 60)
    print("Finished Successfully")
    print("=" * 60)


if __name__ == "__main__":
    main()