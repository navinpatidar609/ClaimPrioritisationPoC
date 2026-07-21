import json
import re
from pathlib import Path

import pandas as pd
from nltk.corpus import stopwords
from sklearn.feature_extraction.text import CountVectorizer

# --------------------------------
# Configuration
# --------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TOP_N = 100

# --------------------------------
# Stopwords
# --------------------------------

stop_words = set(stopwords.words("english"))

custom_stopwords = {
    "https",
    "http",
    "amp",
    "rt",
    "co",
    "would",
    "could",
    "also",
    "still",
    "via",
    "one"
}

stop_words.update(custom_stopwords)

# --------------------------------
# Read Tweets from ALL JSON files
# --------------------------------

documents = []

json_files = list((PROJECT_ROOT / "raw_json").glob("*.json"))

print(f"Found {len(json_files)} JSON files")

for file in json_files:

    print(f"Reading {file.name}")

    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)

    for response in data["responses"]:
        for tweet in response["tweets"]:

            text = tweet.get("text", "").lower()

            # Remove URLs
            text = re.sub(r"http\S+", "", text)

            # Remove @mentions
            text = re.sub(r"@\w+", "", text)

            # Keep only letters
            text = re.sub(r"[^a-zA-Z\s]", " ", text)

            # Remove extra spaces
            text = re.sub(r"\s+", " ", text).strip()

            documents.append(text)

print(f"\nTotal Tweets Loaded : {len(documents)}")

# --------------------------------
# Vectorizer (UNIGRAMS)
# --------------------------------

vectorizer = CountVectorizer(
    stop_words=list(stop_words),
    ngram_range=(1, 1),      # SINGLE WORDS ONLY
    min_df=1                 # Count every word
)

X = vectorizer.fit_transform(documents)

words = vectorizer.get_feature_names_out()
counts = X.sum(axis=0).A1

df = pd.DataFrame({
    "Word": words,
    "Frequency": counts
})

df = df.sort_values("Frequency", ascending=False)

print("\nTop Words\n")
print(df.head(TOP_N))

df.to_csv("word_frequency.csv", index=False)

print("\nSaved as word_frequency.csv")