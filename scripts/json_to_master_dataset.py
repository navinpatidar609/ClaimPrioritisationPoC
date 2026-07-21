"""
json_to_master_dataset.py

Phase 0
Convert all raw JSON files into one master dataset.

Input:
    raw_json/*.json

Outputs:
    outputs/master_dataset.csv
    outputs/master_dataset.xlsx

Author:
    NITI-HACK 2026 PoC
"""

from pathlib import Path
from typing import Dict, List, Any
import json
import logging

import pandas as pd

# ============================================================
# PATH CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_JSON_DIR = BASE_DIR / "raw_json"

OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

CSV_OUTPUT = OUTPUT_DIR / "master_dataset.csv"
EXCEL_OUTPUT = OUTPUT_DIR / "master_dataset.xlsx"

LOG_FILE = OUTPUT_DIR / "json_to_master_dataset.log"

# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_get(dictionary: Dict, *keys, default=None):
    """
    Safely retrieve nested dictionary values.

    Example:
        safe_get(tweet, "author", "userName")
    """

    value = dictionary

    for key in keys:

        if isinstance(value, dict):

            value = value.get(key)

        else:

            return default

    return value if value is not None else default


def load_json(filepath: Path) -> Dict:
    """
    Load one JSON file.
    """

    try:

        with open(filepath, "r", encoding="utf-8") as f:

            return json.load(f)

    except Exception as e:

        logger.error(f"Failed to read {filepath.name}")

        logger.error(e)

        return {}


def extract_tweet(tweet: Dict, keyword: str, collected_at: str, filename: str) -> Dict:
    """
    Convert one raw tweet into one row for the master dataset.
    """

    author = tweet.get("author", {})

    row = {

        "Tweet ID": tweet.get("id"),

        "Date": tweet.get("createdAt"),

        "Username": author.get("userName"),

        "Display Name": author.get("name"),

        "User ID": author.get("id"),

        "Verified": (
            author.get("isVerified")
            or author.get("isBlueVerified")
        ),

        "Followers": author.get("followers"),

        "Following": author.get("following"),

        "Location": author.get("location"),

        "Language": tweet.get("lang"),

        "Tweet Text": tweet.get("text"),

        "Tweet URL": tweet.get("url"),

        "Source": tweet.get("source"),

        "Search Keyword": keyword,

        "Conversation ID": tweet.get("conversationId"),

        "In Reply To ID": tweet.get("inReplyToId"),

        "Is Reply": tweet.get("isReply"),

        "Likes": tweet.get("likeCount"),

        "Retweets": tweet.get("retweetCount"),

        "Replies": tweet.get("replyCount"),

        "Quotes": tweet.get("quoteCount"),

        "Views": tweet.get("viewCount"),

        "Bookmarks": tweet.get("bookmarkCount"),

        "Collected At": collected_at,

        "Raw JSON File": filename

    }

    return row
# ============================================================
# PROCESS ALL JSON FILES
# ============================================================

def process_json_file(filepath: Path) -> List[Dict]:
    """
    Read one JSON file and extract all tweets.
    """

    data = load_json(filepath)

    if not data:
        return []

    keyword = data.get("keyword", "")
    collected_at = data.get("collected_at", "")

    responses = data.get("responses", [])

    rows = []

    for response in responses:

        tweets = response.get("tweets", [])

        for tweet in tweets:

            try:

                row = extract_tweet(
                    tweet=tweet,
                    keyword=keyword,
                    collected_at=collected_at,
                    filename=filepath.name
                )

                rows.append(row)

            except Exception as e:

                logger.warning(
                    f"Skipping tweet in {filepath.name}"
                )

                logger.warning(e)

    logger.info(
        f"{filepath.name:<40} "
        f"{len(rows):>6} tweets"
    )

    return rows


# ============================================================
# BUILD MASTER DATASET
# ============================================================

def build_master_dataset() -> pd.DataFrame:
    """
    Scan every JSON file and build one master dataframe.
    """

    json_files = sorted(RAW_JSON_DIR.glob("*.json"))

    if not json_files:

        raise FileNotFoundError(
            f"No JSON files found in:\n{RAW_JSON_DIR}"
        )

    logger.info("=" * 70)
    logger.info("BUILDING MASTER DATASET")
    logger.info("=" * 70)

    logger.info(f"JSON Files Found : {len(json_files)}")

    all_rows = []

    total_files = len(json_files)

    for index, filepath in enumerate(json_files, start=1):

        logger.info(
            f"[{index}/{total_files}] Processing {filepath.name}"
        )

        rows = process_json_file(filepath)

        all_rows.extend(rows)

    logger.info("")
    logger.info("=" * 70)
    logger.info(f"Tweets Extracted : {len(all_rows):,}")
    logger.info("=" * 70)

    df = pd.DataFrame(all_rows)

    return df
# ============================================================
# SAVE OUTPUTS
# ============================================================

def save_outputs(df: pd.DataFrame) -> None:
    """
    Clean, deduplicate, sort, and save the master dataset.
    """

    original_rows = len(df)

    logger.info("")
    logger.info("Removing duplicate Tweet IDs...")

    df = df.drop_duplicates(
        subset="Tweet ID",
        keep="first"
    )

    duplicates_removed = original_rows - len(df)

    logger.info(f"Duplicates Removed : {duplicates_removed:,}")

    # --------------------------------------------------------
    # Convert Date
    # --------------------------------------------------------

    logger.info("Converting timestamps...")

    df["Date"] = (
    pd.to_datetime(
        df["Date"],
        errors="coerce",
        utc=True
    )
    .dt.tz_localize(None)
)

    df = df.sort_values(
        by="Date",
        ascending=True
    )

    # --------------------------------------------------------
    # Reset Index
    # --------------------------------------------------------

    df.reset_index(
        drop=True,
        inplace=True
    )

    # --------------------------------------------------------
    # Save CSV
    # --------------------------------------------------------

    logger.info("Saving CSV...")

    df.to_csv(
        CSV_OUTPUT,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # Save Excel
    # --------------------------------------------------------

    logger.info("Saving Excel...")

    df.to_excel(
        EXCEL_OUTPUT,
        index=False
    )

    # --------------------------------------------------------
    # Language Statistics
    # --------------------------------------------------------

    logger.info("")
    logger.info("=" * 70)
    logger.info("LANGUAGE DISTRIBUTION")
    logger.info("=" * 70)

    if "Language" in df.columns:

        language_counts = (
            df["Language"]
            .fillna("unknown")
            .value_counts()
        )

        for lang, count in language_counts.items():

            logger.info(f"{lang:<10} : {count:,}")

    # --------------------------------------------------------
    # Final Summary
    # --------------------------------------------------------

    logger.info("")
    logger.info("=" * 70)
    logger.info("MASTER DATASET CREATED")
    logger.info("=" * 70)

    logger.info(f"Tweets Read            : {original_rows:,}")
    logger.info(f"Unique Tweets          : {len(df):,}")
    logger.info(f"Duplicate Tweet IDs    : {duplicates_removed:,}")

    logger.info("")
    logger.info(f"CSV   : {CSV_OUTPUT}")
    logger.info(f"Excel : {EXCEL_OUTPUT}")


# ============================================================
# MAIN
# ============================================================

def main():

    logger.info("=" * 70)
    logger.info("JSON TO MASTER DATASET")
    logger.info("=" * 70)

    if not RAW_JSON_DIR.exists():

        raise FileNotFoundError(
            f"Directory not found:\n{RAW_JSON_DIR}"
        )

    df = build_master_dataset()

    save_outputs(df)


if __name__ == "__main__":
    main()