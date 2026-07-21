"""
semantic_clustering.py

Purpose
-------
Groups semantically similar tweets using BERTopic.

Input
-----
outputs/master_dataset.csv

Outputs
-------
outputs/semantic_clusters.csv
    One row per tweet with assigned Cluster ID.

outputs/cluster_summary.csv
    One row per cluster containing:
        - Cluster ID
        - Number of Tweets
        - Top Keywords
        - Representative Tweet

outputs/representative_tweets.csv
    One representative tweet per cluster.
"""

from pathlib import Path
import logging

import pandas as pd
import numpy as np

from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from umap import UMAP
from hdbscan import HDBSCAN
from sklearn.feature_extraction.text import CountVectorizer

# ==========================================================
# PATH CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "outputs" / "master_dataset.csv"

OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

SEMANTIC_CLUSTER_FILE = OUTPUT_DIR / "semantic_clusters.csv"

CLUSTER_SUMMARY_FILE = OUTPUT_DIR / "cluster_summary.csv"

REPRESENTATIVE_FILE = OUTPUT_DIR / "representative_tweets.csv"

LOG_FILE = OUTPUT_DIR / "semantic_clustering.log"

# ==========================================================
# LOGGING
# ==========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

logger.info("=" * 70)
logger.info("SEMANTIC CLUSTERING USING BERTopic")
logger.info("=" * 70)

# ==========================================================
# LOAD DATASET
# ==========================================================

logger.info("Loading master dataset...")

df = pd.read_csv(INPUT_FILE)

logger.info(f"Tweets Loaded : {len(df):,}")

# Keep only usable tweets

df = (
    df.dropna(subset=["Tweet Text"])
      .copy()
)

df["Tweet Text"] = (
    df["Tweet Text"]
        .astype(str)
        .str.strip()
)

df = df[df["Tweet Text"] != ""]

import re

def preprocess_for_clustering(text: str) -> str:
    """
    Light preprocessing ONLY for semantic clustering.
    Original tweet remains unchanged.
    """

    text = str(text)

    # Remove URLs
    text = re.sub(r"http\S+|www\.\S+", " ", text)

    # Remove mentions
    text = re.sub(r"@\w+", " ", text)

    # Remove '#' but keep the word
    text = text.replace("#", "")

    # Remove repeated spaces
    text = re.sub(r"\s+", " ", text)

    return text.strip()


df["Processed Text"] = df["Tweet Text"].apply(
    preprocess_for_clustering
)

documents = df["Processed Text"].tolist()

logger.info(f"Valid Tweets : {len(df):,}")



# ==========================================================
# EMBEDDING MODEL
# ==========================================================

logger.info("Loading Sentence Transformer...")

embedding_model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)

logger.info("Embedding model loaded.")

# ==========================================================
# UMAP CONFIGURATION
# ==========================================================

umap_model = UMAP(
    n_neighbors=15,
    n_components=5,
    min_dist=0.0,
    metric="cosine",
    random_state=42
)

# ==========================================================
# HDBSCAN CONFIGURATION
# ==========================================================

hdbscan_model = HDBSCAN(
    min_cluster_size=15,
    min_samples=5,
    metric="euclidean",
    prediction_data=True
)
vectorizer_model = CountVectorizer(
    stop_words="english",
    ngram_range=(1, 2),
    min_df=5
)
# ==========================================================
# BERTopic MODEL
# ==========================================================

topic_model = BERTopic(
    embedding_model=embedding_model,
    umap_model=umap_model,
    hdbscan_model=hdbscan_model,
    vectorizer_model=vectorizer_model,
    calculate_probabilities=True,
    verbose=True
)

logger.info("BERTopic model initialized.")
# ==========================================================
# RUN BERTopic
# ==========================================================

logger.info("Starting semantic clustering...")
logger.info("This may take several minutes depending on dataset size...")

topics, probabilities = topic_model.fit_transform(documents)

logger.info("Semantic clustering completed.")

# ==========================================================
# ASSIGN CLUSTER IDs
# ==========================================================

df["Cluster ID"] = topics
# Highest probability assigned to the selected cluster
df["Cluster Confidence"] = [
    float(np.max(p)) if p is not None else None
    for p in probabilities
]

logger.info(
    f"Total Unique Clusters : {df['Cluster ID'].nunique():,}"
)

noise_count = (df["Cluster ID"] == -1).sum()

logger.info(f"Noise Tweets (-1) : {noise_count:,}")

# ==========================================================
# SAVE SEMANTIC CLUSTERS
# ==========================================================

semantic_df = df.copy()

semantic_df.to_csv(
    SEMANTIC_CLUSTER_FILE,
    index=False,
    encoding="utf-8-sig"
)

logger.info(
    f"Semantic clusters saved -> {SEMANTIC_CLUSTER_FILE.name}"
)

# ==========================================================
# BUILD CLUSTER SUMMARY
# ==========================================================

logger.info("Building cluster summary...")

topic_info = topic_model.get_topic_info()
topic_name_map = dict(
    zip(topic_info["Topic"], topic_info["Name"])
)

semantic_df["Topic Name"] = semantic_df["Cluster ID"].map(topic_name_map)

# Remove Noise Topic (-1)

topic_info = topic_info[
    topic_info["Topic"] != -1
].copy()

summary_rows = []

for _, row in topic_info.iterrows():

    topic_id = row["Topic"]

    cluster_tweets = semantic_df[
        semantic_df["Cluster ID"] == topic_id
    ]

    if cluster_tweets.empty:
        continue

    representative_tweet = (
        cluster_tweets.iloc[0]["Tweet Text"]
    )

    keywords = []

    topic_words = topic_model.get_topic(topic_id)

    if topic_words:

        keywords = [
            word
            for word, score in topic_words[:10]
        ]

    summary_rows.append({

        "Cluster ID": topic_id,

        "Number of Tweets": len(cluster_tweets),

        "Top Keywords": ", ".join(keywords),

        "Representative Tweet": representative_tweet

    })

cluster_summary = pd.DataFrame(summary_rows)

cluster_summary = cluster_summary.sort_values(
    by="Number of Tweets",
    ascending=False
)

cluster_summary.to_csv(
    CLUSTER_SUMMARY_FILE,
    index=False,
    encoding="utf-8-sig"
)

logger.info(
    f"Cluster summary saved -> {CLUSTER_SUMMARY_FILE.name}"
)
# ==========================================================
# REPRESENTATIVE TWEETS
# ==========================================================

logger.info("Extracting representative tweets...")

representative_docs = topic_model.get_representative_docs()

representative_rows = []

for topic_id, docs in representative_docs.items():

    # Skip noise cluster
    if topic_id == -1:
        continue

    if not docs:
        continue

    representative_tweet = docs[0]

    cluster_size = (
        semantic_df["Cluster ID"] == topic_id
    ).sum()

    topic_words = topic_model.get_topic(topic_id)

    keywords = ""

    if topic_words:
        keywords = ", ".join(
            word for word, _ in topic_words[:10]
        )

    representative_rows.append({

        "Cluster ID": topic_id,
        "Cluster Size": cluster_size,
        "Top Keywords": keywords,
        "Representative Tweet": representative_tweet

    })

representative_df = pd.DataFrame(representative_rows)

representative_df = representative_df.sort_values(
    by=["Cluster Size", "Cluster ID"],
    ascending=[False, True]
)

representative_df.to_csv(
    REPRESENTATIVE_FILE,
    index=False,
    encoding="utf-8-sig"
)

logger.info(
    f"Representative tweets saved -> {REPRESENTATIVE_FILE.name}"
)
representative_df = pd.DataFrame(representative_rows)

representative_df = representative_df.sort_values(
    by=["Cluster Size", "Cluster ID"],
    ascending=[False, True]
)
representative_df.to_csv(
    REPRESENTATIVE_FILE,
    index=False,
    encoding="utf-8-sig"
)

logger.info(
    f"Representative tweets saved -> {REPRESENTATIVE_FILE.name}"
)

# ==========================================================
# SAVE MODEL
# ==========================================================

MODEL_DIR = OUTPUT_DIR / "bertopic_model"

logger.info("Saving BERTopic model...")

topic_model.save(
    str(MODEL_DIR),
    serialization="safetensors"
)

logger.info(f"Model saved -> {MODEL_DIR}")

# ==========================================================
# FINAL SUMMARY
# ==========================================================

logger.info("=" * 70)
logger.info("SEMANTIC CLUSTERING COMPLETE")
logger.info("=" * 70)

logger.info(f"Total Tweets            : {len(semantic_df):,}")
logger.info(f"Clusters Found          : {len(cluster_summary):,}")
logger.info(f"Noise Tweets            : {noise_count:,}")
logger.info(f"Semantic Clusters File  : {SEMANTIC_CLUSTER_FILE.name}")
logger.info(f"Cluster Summary File    : {CLUSTER_SUMMARY_FILE.name}")
logger.info(f"Representative File     : {REPRESENTATIVE_FILE.name}")

print("\n" + "=" * 70)
print("SEMANTIC CLUSTERING COMPLETE")
print("=" * 70)
print(f"Tweets Processed     : {len(semantic_df):,}")
print(f"Clusters Found       : {len(cluster_summary):,}")
print(f"Noise Tweets         : {noise_count:,}")
print(f"Representative Tweets: {len(representative_df):,}")
print("=" * 70)