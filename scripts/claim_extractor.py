"""
claim_extractor.py

Reads representative_tweets.csv

Uses Gemini to convert every semantic cluster into
a structured canonical claim.

Output:
outputs/canonical_claims.csv
"""

from pathlib import Path
import json
import time
import logging

import pandas as pd

from dotenv import load_dotenv
import os

from google import genai


# ==========================================================
# PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "outputs" / "representative_tweets.csv"

OUTPUT_FILE = BASE_DIR / "outputs" / "canonical_claims.csv"

LOG_FILE = BASE_DIR / "outputs" / "claim_extractor.log"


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


API_KEY ="AQ.xxxxxxxxxxxxxxxxxxxWJTwiQ"

client = genai.Client(api_key=API_KEY)

# ==========================================================
# LOAD DATA
# ==========================================================

df = pd.read_csv(INPUT_FILE)

# Process only the first 20 clusters
df = df.head(20)

logger.info(f"Clusters Loaded : {len(df)}")

# ==========================================================
# PROMPT
# ==========================================================

SYSTEM_PROMPT = """
You are an analyst working for a national fact-checking unit.

You will receive:

- Cluster Size
- Top Keywords
- Representative Tweet

Return ONLY valid JSON.

Schema:

{
  "claim":"",
  "category":"",
  "entities":[
      ""
  ],
  "risk_level":"Low | Medium | High",
  "requires_fact_check":true
}

Rules:

- claim must be one factual sentence.
- Do NOT copy hashtags.
- Remove emojis.
- Be objective.
- No markdown.
"""


# ==========================================================
# PROCESS
# ==========================================================

results = []

for index, row in df.iterrows():

    logger.info(f"{index+1}/{len(df)}")

    prompt = f"""
Cluster Size:
{row['Cluster Size']}

Top Keywords:
{row['Top Keywords']}

Representative Tweet:
{row['Representative Tweet']}
"""

    try:

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=SYSTEM_PROMPT + prompt
        )

        text = response.text.strip()

        if text.startswith("```"):
            text = text.replace("```json", "")
            text = text.replace("```", "")
            text = text.strip()

        data = json.loads(text)

        results.append({

            "Cluster ID": row["Cluster ID"],

            "Cluster Size": row["Cluster Size"],

            "Claim": data.get("claim", ""),

            "Category": data.get("category", ""),

            "Entities": ", ".join(data.get("entities", [])),

            "Risk Level": data.get("risk_level", ""),

            "Requires Fact Check": data.get("requires_fact_check", True)

        })

    except Exception as e:

        logger.error(e)

        # If quota/rate limit is hit, wait before continuing
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            logger.info("Rate limit reached. Waiting 30 seconds...")
            time.sleep(30)

        results.append({

            "Cluster ID": row["Cluster ID"],
            "Cluster Size": row["Cluster Size"],
            "Claim": "",
            "Category": "",
            "Entities": "",
            "Risk Level": "",
            "Requires Fact Check": True

        })

    time.sleep(7)


# ==========================================================
# SAVE
# ==========================================================

output = pd.DataFrame(results)

output.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

logger.info(f"Saved -> {OUTPUT_FILE.name}")

print("=" * 60)
print("CLAIM EXTRACTION COMPLETE")
print("=" * 60)
print(f"Clusters Processed : {len(output)}")
print(f"Output File        : {OUTPUT_FILE.name}")
print("=" * 60)
from google import genai

client = genai.Client(api_key="xxxxxxxxxxxxxx")

for model in client.models.list():
    print(model.name)