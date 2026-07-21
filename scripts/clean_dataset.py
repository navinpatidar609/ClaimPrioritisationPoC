"""
clean_dataset.py

Phase 1 of the AI-assisted Claim Prioritisation PoC

Purpose:
    Clean the master tweet dataset while preserving analytical integrity.

Input:
    outputs/master_dataset.csv

Outputs:
    cleaned/cleaned_dataset.csv
    cleaned/cleaned_dataset.xlsx

Author:
    NITI-HACK 2026 PoC
"""

from pathlib import Path
import logging
import re
import unicodedata

import pandas as pd
from langdetect import detect, DetectorFactory

# --------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------

DetectorFactory.seed = 0

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "outputs" / "master_dataset.csv"

OUTPUT_DIR = BASE_DIR / "cleaned"
OUTPUT_DIR.mkdir(exist_ok=True)

CSV_OUTPUT = OUTPUT_DIR / "cleaned_dataset.csv"
EXCEL_OUTPUT = OUTPUT_DIR / "cleaned_dataset.xlsx"

LOG_FILE = OUTPUT_DIR / "clean_dataset.log"

# --------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------
# Regex Patterns
# --------------------------------------------------------------------

URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")

MENTION_PATTERN = re.compile(r"@\w+")

MULTISPACE_PATTERN = re.compile(r"\s+")

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002700-\U000027BF"
    "\U000024C2-\U0001F251"
    "]+",
    flags=re.UNICODE,
)

# --------------------------------------------------------------------
# Cleaning Functions
# --------------------------------------------------------------------


def normalize_unicode(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def remove_urls(text: str) -> str:
    return URL_PATTERN.sub("", text)


def remove_emojis(text: str) -> str:
    return EMOJI_PATTERN.sub("", text)


def normalize_spaces(text: str) -> str:
    return MULTISPACE_PATTERN.sub(" ", text).strip()


def clean_text(text: str) -> str:

    if pd.isna(text):
        return ""

    text = str(text)

    text = normalize_unicode(text)

    text = remove_urls(text)

    text = remove_emojis(text)

    text = normalize_spaces(text)

    return text


def detect_language(text: str) -> str:

    if not text.strip():
        return "unknown"

    try:
        return detect(text)

    except Exception:
        return "unknown"


# --------------------------------------------------------------------
# Main
# --------------------------------------------------------------------


def main():

    logger.info("=" * 70)
    logger.info("PHASE 1 : DATA CLEANING")
    logger.info("=" * 70)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found:\n{INPUT_FILE}")

    logger.info("Loading dataset...")

    df = pd.read_csv(INPUT_FILE)

    original_rows = len(df)

    logger.info(f"Rows Loaded : {original_rows}")

    # --------------------------------------------------------------
    # Standardise Column Names
    # --------------------------------------------------------------

    df.columns = [c.strip() for c in df.columns]

    # --------------------------------------------------------------
    # Required Columns
    # --------------------------------------------------------------

    if "Tweet Text" not in df.columns:
        raise ValueError(
            "Column 'Tweet Text' not found.\n"
            f"Columns available:\n{list(df.columns)}"
        )

    # --------------------------------------------------------------
    # Duplicate Tweet IDs
    # --------------------------------------------------------------

    if "Tweet ID" in df.columns:

        before = len(df)

        df = df.drop_duplicates(subset="Tweet ID")

        logger.info(
            f"Removed Duplicate Tweet IDs : {before - len(df)}"
        )

    # --------------------------------------------------------------
    # Duplicate Text
    # --------------------------------------------------------------

    before = len(df)

    df = df.drop_duplicates(subset="Tweet Text")

    logger.info(
        f"Removed Duplicate Tweet Text : {before - len(df)}"
    )

    # --------------------------------------------------------------
    # Preserve Original Text
    # --------------------------------------------------------------

    df["Original Tweet"] = df["Tweet Text"]

    # --------------------------------------------------------------
    # Clean Text
    # --------------------------------------------------------------

    logger.info("Cleaning tweet text...")

    df["Cleaned Tweet"] = df["Tweet Text"].astype(str).apply(clean_text)

    # --------------------------------------------------------------
    # Remove Empty Tweets
    # --------------------------------------------------------------

    before = len(df)

    df = df[df["Cleaned Tweet"].str.strip() != ""]

    logger.info(
        f"Removed Empty Tweets : {before - len(df)}"
    )

    # --------------------------------------------------------------
    # Timestamp
    # --------------------------------------------------------------

    if "Date" in df.columns:

        df["Date"] = pd.to_datetime(
            df["Date"],
            errors="coerce",
            utc=True
        )

    # --------------------------------------------------------------
    # Language Detection
    # --------------------------------------------------------------

    if "Language" not in df.columns:

        logger.info("Detecting language...")

        df["Language"] = df["Cleaned Tweet"].apply(detect_language)

    # --------------------------------------------------------------
    # Save
    # --------------------------------------------------------------

    df.to_csv(
        CSV_OUTPUT,
        index=False,
        encoding="utf-8-sig"
    )

    df.to_excel(
        EXCEL_OUTPUT,
        index=False
    )

    # --------------------------------------------------------------
    # Summary
    # --------------------------------------------------------------

    logger.info("=" * 70)
    logger.info("CLEANING COMPLETE")
    logger.info("=" * 70)

    logger.info(f"Original Rows : {original_rows}")
    logger.info(f"Final Rows    : {len(df)}")
    logger.info(f"Removed Rows  : {original_rows - len(df)}")

    logger.info(f"\nCSV Saved   : {CSV_OUTPUT}")
    logger.info(f"Excel Saved : {EXCEL_OUTPUT}")


if __name__ == "__main__":
    main()