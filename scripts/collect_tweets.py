"""
collect_tweets.py
=================

Version : 2.0
Project : AI-assisted Claim Prioritisation Module
Competition : NITI-HACK 2026

Purpose
-------
Collect raw tweets from TwitterAPI.io using a deductive keyword strategy.

Features (Version 2.0)
----------------------
✓ Automatically loads unlimited API keys from .env
✓ Reads keywords from docs/keywords.json
✓ Automatic cursor pagination
✓ Saves one immutable JSON file per keyword
✓ Uses pathlib throughout
✓ Modular architecture
✓ Exception handling
✓ Type hints
✓ Production-ready code style

Not Included (Added in Version 2.1)
-----------------------------------
- Logging
- Retry logic
- Progress tracking
- Resume capability
- Duplicate protection

Author
------
NITI-HACK 2026 Team
"""


import json
import os
import time

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from urllib import response

import requests
from dotenv import load_dotenv
from datetime import UTC

# =============================================================================
# Project Paths
# =============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ENV_FILE = PROJECT_ROOT / ".env"
DOCS_DIR = PROJECT_ROOT / "docs"
RAW_JSON_DIR = PROJECT_ROOT / "raw_json"

KEYWORDS_FILE = DOCS_DIR / "keywords.json"

BASE_URL = "https://api.twitterapi.io/twitter/tweet/advanced_search"

QUERY_TYPE = "Latest"

REQUEST_TIMEOUT = 60


# =============================================================================
# Utility Functions
# =============================================================================


def create_required_directories() -> None:
    """
    Ensure required project directories exist.
    """

    RAW_JSON_DIR.mkdir(parents=True, exist_ok=True)


def load_environment() -> None:
    """
    Load environment variables from .env.
    """

    print(f"PROJECT_ROOT : {PROJECT_ROOT}")
    print(f"ENV_FILE     : {ENV_FILE}")
    print(f"Exists       : {ENV_FILE.exists()}")

    if not ENV_FILE.exists():
        raise FileNotFoundError(
            f".env file not found:\n{ENV_FILE}"
        )

    loaded = load_dotenv(dotenv_path=ENV_FILE, override=True)
    print("API_KEY   :", os.getenv("API_KEY"))
    print("API_KEY_1 :", os.getenv("API_KEY_1"))
    print("API_KEY_2 :", os.getenv("API_KEY_2"))

    print(f"load_dotenv() returned : {loaded}")


def load_api_keys() -> List[str]:
    """
    Automatically detect every environment variable beginning with API_KEY_.
    """

    print("\n===== DEBUG: Environment Variables =====")

    for key, value in os.environ.items():
        if "API" in key.upper():
            print(f"{key} = {value}")

    print("========================================\n")

    api_keys: List[str] = []

    for key, value in os.environ.items():

        if key.startswith("API_KEY_"):

            if value and value.strip():

                api_keys.append(value.strip())

    print(f"Detected API keys: {len(api_keys)}")

    if not api_keys:
        raise RuntimeError(
            "No API_KEY_* variables found inside .env"
        )

    return api_keys


def load_keywords() -> Dict[str, List[str]]:
    """
    Load keyword groups from docs/keywords.json.

    Expected format

    {
        "event":[...],
        "military":[...],
        "institutions":[...]
    }

    Returns
    -------
    dict
    """

    if not KEYWORDS_FILE.exists():
        raise FileNotFoundError(
            f"Keyword file not found:\n{KEYWORDS_FILE}"
        )

    with KEYWORDS_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(
            "keywords.json must contain a dictionary."
        )

    return data


def flatten_keywords(
    grouped_keywords: Dict[str, List[str]]
) -> List[str]:
    """
    Convert grouped keywords into one flat list.

    Duplicate keywords are removed while
    preserving insertion order.
    """

    keywords: List[str] = []

    seen = set()

    for category in grouped_keywords.values():

        for keyword in category:

            cleaned = keyword.strip()

            if cleaned and cleaned not in seen:

                keywords.append(cleaned)

                seen.add(cleaned)

    return keywords


def create_headers(api_key: str) -> Dict[str, str]:
    """
    Build HTTP headers for TwitterAPI.io requests.
    """

    return {
        "X-API-Key": api_key,
        "Accept": "application/json"
    }
def create_output_filename(keyword: str) -> Path:
    """
    Create an output filename for a keyword.

    Existing files are never overwritten.
    """


    safe_name = (
        keyword.lower()
        .replace(" ", "_")
        .replace("/", "_")
        .replace("\\", "_")
        .replace(":", "_")
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename = f"{safe_name}_{timestamp}.json"

    return RAW_JSON_DIR / filename



def build_request_params(
    keyword: str,
    cursor: Optional[str] = None
) -> Dict[str, str]:
    """
    Build request parameters.

    Parameters
    ----------
    keyword
        Search keyword.

    cursor
        Pagination cursor.
    """

    params = {
        "query": (
            f"{keyword} "
            "since_time:1746835200 "
            "until_time:1746921600"
        ),
        "queryType": QUERY_TYPE,
    }
    if cursor:

        params["cursor"] = cursor

    return params


def print_banner() -> None:
    """
    Display collector information.
    """

    print("=" * 70)
    print("AI-assisted Claim Prioritisation Module")
    print("Twitter Collector Version 2.0")
    print("=" * 70)
    print()


def validate_environment() -> None:
    """
    Perform startup validation.
    """

    create_required_directories()

    load_environment()

    if not KEYWORDS_FILE.exists():
        raise FileNotFoundError(KEYWORDS_FILE)


class TwitterAPIClient:
    """
    TwitterAPI.io client.

    Version 2.0 responsibilities

    - Send requests
    - Handle pagination
    - Rotate API keys (if required manually by caller)
    """

    def __init__(self, api_key: str):

        self.api_key = api_key

        self.session = requests.Session()

        self.session.headers.update(
            create_headers(api_key)
        )
    def update_api_key(self, api_key: str) -> None:
        """
        Update the active API key without recreating
        the session object.
        """

        self.api_key = api_key

        self.session.headers.update(
            create_headers(api_key)
        )

    def search_tweets(
        self,
        keyword: str,
        cursor: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute one request to TwitterAPI.io.
        """

        params = build_request_params(
            keyword=keyword,
            cursor=cursor
        )

        print("\n================ REQUEST DEBUG ================")
        print("URL:", BASE_URL)
        print("Headers:", self.session.headers)
        print("Params:", params)
        print("==============================================")

        response = self.session.get(
        BASE_URL,
        params=params,
        timeout=REQUEST_TIMEOUT
        )
        print("\n===== RESPONSE STATUS =====")
        print(response.status_code)
        print(response.text)
        print("===========================\n")

        #
        # HTTP Status Handling
        #

        if response.status_code == 429:

            print("Rate limit reached. Waiting 6 seconds...")
            time.sleep(6)

            return self.search_tweets(
            keyword=keyword,
            cursor=cursor
            )

        if response.status_code == 402:
            raise RuntimeError("NO_CREDITS")

        if response.status_code >= 400:

            raise RuntimeError(
            f"HTTP {response.status_code}\n{response.text}"
            )
        try:

            payload = response.json()

        except Exception as error:

            raise RuntimeError(
                "Invalid JSON returned by API."
            ) from error

        #
        # TwitterAPI.io sometimes returns an error object
        # even with HTTP 200.
        #

        if isinstance(payload, dict):

            message = str(
                payload.get("message", "")
            ).lower()

            if "quota" in message:

                raise RuntimeError("RATE_LIMIT")

            if "limit" in message:

                raise RuntimeError("RATE_LIMIT")

            if "credit" in message:

                raise RuntimeError("RATE_LIMIT")

        return payload


# =============================================================================
# API Key Manager
# =============================================================================


class APIKeyManager:
    """
    Handles automatic API-key rotation.

    Version 2.0

    Behaviour

    API_KEY_1

    ↓

    exhausted?

    ↓

    API_KEY_2

    ↓

    exhausted?

    ↓

    API_KEY_3

    ...

    No code modification required.
    """

    def __init__(
        self,
        api_keys: List[str]
    ):

        if not api_keys:

            raise RuntimeError(
                "No API keys available."
            )

        self.api_keys = api_keys

        self.current_index = 0

    @property
    def current_key(self) -> str:

        return self.api_keys[self.current_index]

    @property
    def current_number(self) -> int:

        return self.current_index + 1

    @property
    def total_keys(self) -> int:

        return len(self.api_keys)

    def rotate(self) -> bool:
        """
        Move to the next API key.

        Returns
        -------
        bool

        True
            Successfully switched.

        False
            No remaining API keys.
        """

        if self.current_index + 1 >= len(
            self.api_keys
        ):

            return False

        self.current_index += 1

        print()

        print("=" * 70)

        print(
            f"Switching to API_KEY_{self.current_number}"
        )

        print("=" * 70)

        print()

        return True


# =============================================================================
# Request Wrapper
# =============================================================================


def fetch_page(
    client: TwitterAPIClient,
    manager: APIKeyManager,
    keyword: str,
    cursor: Optional[str]
) -> Dict[str, Any]:
    """
    Fetch one page.

    Automatically switches API keys if
    quota is exhausted.

    The same request is retried using the
    next available key.

    Cursor is preserved.
    """

    while True:

        try:

            return client.search_tweets(
                keyword=keyword,
                cursor=cursor
            )

        except RuntimeError as error:

            message = str(error)

            if message == "NO_CREDITS":

                print(f"\nAPI_KEY_{manager.current_number} has no credits.")

                switched = manager.rotate()

                if not switched:
                    raise RuntimeError("All configured API keys are exhausted.")

                client.update_api_key(manager.current_key)

                print(f"Using API_KEY_{manager.current_number}")

                continue

            raise
# =============================================================================
# JSON Storage
# =============================================================================


def count_tweets(responses: List[Dict[str, Any]]) -> int:
    """
    Count the total number of tweets across all API pages.
    """

    total = 0

    for page in responses:

        tweets = page.get("tweets", [])

        if isinstance(tweets, list):
            total += len(tweets)

    return total


def save_raw_json(
    output_file: Path,
    keyword: str,
    responses: List[Dict[str, Any]]
) -> Path:
    """
    Save immutable raw API responses.

    The API payload itself is never modified.
    Only wrapper metadata is added.
    """


    payload = {
        "keyword": keyword,
        "collected_at": datetime.now(UTC).isoformat() + "Z",
        "api_pages": len(responses),
        "tweets_collected": count_tweets(responses),
        "responses": responses
    }

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            payload,
            file,
            indent=4,
            ensure_ascii=False
        )

    return output_file


# =============================================================================
# Tweet Collection
# =============================================================================


def collect_keyword(
    client: TwitterAPIClient,
    manager: APIKeyManager,
    keyword: str
) -> Path:
    """
    Collect every available page for one keyword.
    """

    print()
    print("=" * 70)
    print(f"Keyword : {keyword}")
    print("=" * 70)

    responses: List[Dict[str, Any]] = []
    output = create_output_filename(keyword)

    cursor: Optional[str] = None

    page_number = 1

    while True:

        print(f"Collecting page {page_number}")

        data = fetch_page(
            client=client,
            manager=manager,
            keyword=keyword,
            cursor=cursor
        )

        responses.append(data)
        time.sleep(5.2)
        tweets = data.get("tweets", [])

        print(
            f"Tweets on page : {len(tweets)}"
        )
        print(f"Has Next Page : {data.get('has_next_page')}")
        print(f"Next Cursor   : {data.get('next_cursor')}")
        save_raw_json(
        output_file=output,
        keyword=keyword,
        responses=responses
        )


        has_next_page = data.get(
            "has_next_page",
            False
        )

        next_cursor = data.get(
            "next_cursor"
        )

        #
        # No additional pages.
        #

        if not has_next_page:

            break

        #
        # Safety check.
        #

        if not next_cursor:

            break

        cursor = next_cursor

        page_number += 1

    page_number += 1

    print()

    print(
    f"Saved : {output.name}"
    )
    print()

    print(
        f"Saved : {output.name}"
    )

    print(
        f"Pages : {len(responses)}"
    )

    print(
        f"Tweets : {count_tweets(responses)}"
    )

    return output


# =============================================================================
# Master Collection
# =============================================================================


def collect_all_keywords(
    api_keys: List[str],
    keywords: List[str]
) -> List[Path]:
    """
    Collect tweets for every keyword.
    """

    manager = APIKeyManager(api_keys)

    client = TwitterAPIClient(
        manager.current_key
    )

    outputs: List[Path] = []

    total_keywords = len(keywords)

    print()
    print("=" * 70)
    print(f"Keywords to collect : {total_keywords}")
    print("=" * 70)

    for index, keyword in enumerate(
        keywords,
        start=1
    ):

        print()
        print(
            f"[{index}/{total_keywords}] {keyword}"
        )

        try:

            output = collect_keyword(
                client=client,
                manager=manager,
                keyword=keyword
            )

            outputs.append(output)

        except Exception as error:

            print()

            print(
                "=" * 70
            )

            print(
                f"Collection failed : {keyword}"
            )

            print(error)

            print(
                "=" * 70
            )

            #
            # Continue with the next keyword.
            #

            continue

    return outputs
# =============================================================================
# Main Program
# =============================================================================


def main() -> None:
    """
    Main entry point for the collector.
    """

    print_banner()

    try:

        #
        # Validate project structure
        #
        validate_environment()

        #
        # Load API Keys
        #
        api_keys = load_api_keys()

        #
        # Load keyword dictionary
        #
        grouped_keywords = load_keywords()

        #
        # Flatten grouped keywords
        #
        keywords = flatten_keywords(
            grouped_keywords
        )

        if not keywords:

            raise RuntimeError(
                "No keywords found inside keywords.json"
            )

        print()

        print("=" * 70)
        print(f"Total API Keys : {len(api_keys)}")
        print(f"Total Keywords : {len(keywords)}")
        print("=" * 70)

        #
        # Begin Collection
        #
        outputs = collect_all_keywords(
            api_keys=api_keys,
            keywords=keywords
        )

        #
        # Final Summary
        #
        print()
        print("=" * 70)
        print("COLLECTION COMPLETE")
        print("=" * 70)

        print(f"Keywords Processed : {len(keywords)}")
        print(f"Files Saved        : {len(outputs)}")
        print(f"Output Directory   : {RAW_JSON_DIR}")

        if outputs:

            print()
            print("Generated Files")

            for file in outputs:

                print(f"  - {file.name}")

        print("=" * 70)

    except KeyboardInterrupt:

        print()
        print("=" * 70)
        print("Collection interrupted by user.")
        print("=" * 70)

    except Exception as error:

        print()
        print("=" * 70)
        print("COLLECTION FAILED")
        print("=" * 70)
        print(error)
        print("=" * 70)


# =============================================================================
# Program Entry Point
# =============================================================================

if __name__ == "__main__":

    main()