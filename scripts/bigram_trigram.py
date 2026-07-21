import json
import re

import pandas as pd
from nltk.corpus import stopwords
from sklearn.feature_extraction.text import CountVectorizer

# --------------------------------
# Configuration
# --------------------------------
from pathlib import Path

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

            # remove urls
            text = re.sub(r"http\S+", "", text)

            # remove @mentions
            text = re.sub(r"@\w+", "", text)

            # remove punctuation and numbers
            text = re.sub(r"[^a-zA-Z\s]", " ", text)

            documents.append(text)

print(f"\nTotal Tweets Loaded : {len(documents)}")

# --------------------------------
# Vectorizer
# --------------------------------
vectorizer = CountVectorizer(
    stop_words=list(stop_words),
    ngram_range=(2, 3),      # BIGRAMS + TRIGRAMS
    min_df=2                 # phrase must appear at least twice
)

X = vectorizer.fit_transform(documents)

phrases = vectorizer.get_feature_names_out()
counts = X.sum(axis=0).A1

df = pd.DataFrame({
    "Phrase": phrases,
    "Frequency": counts
})

df = df.sort_values("Frequency", ascending=False)

print("\nTop Phrases\n")
print(df.head(TOP_N))

df.to_csv("bigram_trigram_frequency.csv", index=False)

print("\nSaved as bigram_trigram_frequency.csv")