import os
import base64
import time
import argparse
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv


# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUERY_FILE = PROJECT_ROOT / "config" / "queries.csv"

load_dotenv(PROJECT_ROOT / ".env")


# --------------------------------------------------
# eBay configuration
# --------------------------------------------------

TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"

SEARCH_URL = (
    "https://api.ebay.com/buy/browse/v1/item_summary/search"
)

MARKETPLACE_ID = "EBAY_GB"

# Number of listings requested per API page.
# Total results per query are controlled separately
# through --results-per-query.
PAGE_SIZE = 50

# Small client-side pause between API requests.
# This is just conservative pacing.
REQUEST_PAUSE_SECONDS = 0.25


# --------------------------------------------------
# Credentials
# --------------------------------------------------

CLIENT_ID = os.getenv("EBAY_CLIENT_ID")
CLIENT_SECRET = os.getenv("EBAY_CLIENT_SECRET")

if not CLIENT_ID or not CLIENT_SECRET:
    raise ValueError(
        "Missing EBAY_CLIENT_ID or EBAY_CLIENT_SECRET "
        "in project .env file."
    )


# --------------------------------------------------
# Command-line arguments
# --------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Collect eBay UK listings for selected "
            "queries from config/queries.csv."
        )
    )

    query_group = parser.add_mutually_exclusive_group(
        required=True
    )

    query_group.add_argument(
        "--query-ids",
        nargs="+",
        help=(
            "Specific query IDs from config/queries.csv "
            "to run."
        ),
    )

    query_group.add_argument(
        "--active-only",
        action="store_true",
        help=(
            "Run every query where active=TRUE "
            "in config/queries.csv."
        ),
    )

    parser.add_argument(
        "--results-per-query",
        "--limit",
        dest="results_per_query",
        type=int,
        default=20,
        help=(
            "Total number of listings to collect "
            "per query. Default: 20."
        ),
    )

    parser.add_argument(
        "--output",
        required=True,
        help=(
            "Output CSV path relative to project root, "
            "for example data/raw/test.csv"
        ),
    )

    return parser.parse_args()


# --------------------------------------------------
# Load queries
# --------------------------------------------------

def load_selected_queries(args):
    queries = pd.read_csv(QUERY_FILE)

    required_columns = {
        "query_id",
        "cohort",
        "query_type",
        "search_query",
        "active",
    }

    missing_columns = required_columns - set(
        queries.columns
    )

    if missing_columns:
        raise ValueError(
            "queries.csv is missing required columns: "
            f"{missing_columns}"
        )

    # ----------------------------------------------
    # Option A: all active queries
    # ----------------------------------------------

    if args.active_only:
        active_mask = (
            queries["active"]
            .astype(str)
            .str.strip()
            .str.upper()
            .eq("TRUE")
        )

        selected = queries[active_mask].copy()

    # ----------------------------------------------
    # Option B: explicitly selected query IDs
    # ----------------------------------------------

    else:
        selected = queries[
            queries["query_id"].isin(args.query_ids)
        ].copy()

        missing_ids = set(args.query_ids) - set(
            selected["query_id"]
        )

        if missing_ids:
            raise ValueError(
                "Query IDs not found in queries.csv: "
                f"{sorted(missing_ids)}"
            )

        # Preserve order entered in terminal
        query_order = {
            query_id: index
            for index, query_id in enumerate(
                args.query_ids
            )
        }

        selected["run_order"] = (
            selected["query_id"]
            .map(query_order)
        )

        selected = (
            selected
            .sort_values("run_order")
            .drop(columns="run_order")
        )

    if selected.empty:
        raise ValueError(
            "No queries selected. "
            "Check query IDs or active values."
        )

    return selected


# --------------------------------------------------
# OAuth
# --------------------------------------------------

def get_access_token():
    credentials = f"{CLIENT_ID}:{CLIENT_SECRET}"

    encoded_credentials = base64.b64encode(
        credentials.encode("utf-8")
    ).decode("utf-8")

    response = requests.post(
        TOKEN_URL,
        headers={
            "Authorization": (
                f"Basic {encoded_credentials}"
            ),
            "Content-Type": (
                "application/x-www-form-urlencoded"
            ),
        },
        data={
            "grant_type": "client_credentials",
            "scope": (
                "https://api.ebay.com/oauth/api_scope"
            ),
        },
        timeout=30,
    )

    print(
        f"OAuth status: {response.status_code}"
    )

    response.raise_for_status()

    return response.json()["access_token"]


# --------------------------------------------------
# eBay search
# --------------------------------------------------

def search_first_page(
    token,
    search_query,
    page_limit,
):
    response = requests.get(
        SEARCH_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": (
                MARKETPLACE_ID
            ),
        },
        params={
            "q": search_query,
            "limit": page_limit,
            "filter": "itemLocationCountry:GB",
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


def search_next_page(
    token,
    next_url,
):
    response = requests.get(
        next_url,
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": (
                MARKETPLACE_ID
            ),
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


# --------------------------------------------------
# Extract listing rows
# --------------------------------------------------

def extract_rows(
    query_row,
    items,
    starting_rank,
    collected_at,
):
    rows = []

    for index, item in enumerate(items):
        seller = item.get("seller", {}) or {}
        price = item.get("price", {}) or {}

        location = (
            item.get("itemLocation", {}) or {}
        )

        categories = (
            item.get("categories", []) or []
        )

        category_name = None

        if categories:
            category_name = categories[-1].get(
                "categoryName"
            )

        rows.append({
            "query_id": query_row["query_id"],
            "cohort": query_row["cohort"],
            "query_type": query_row["query_type"],
            "search_query": (
                query_row["search_query"]
            ),

            "search_rank": (
                starting_rank + index
            ),

            "item_id": item.get("itemId"),
            "title": item.get("title"),

            "price": price.get("value"),
            "currency": price.get("currency"),

            "condition": item.get("condition"),
            "category": category_name,

            "item_url": item.get("itemWebUrl"),

            "seller_username": seller.get(
                "username"
            ),

            "seller_account_type": seller.get(
                "sellerAccountType"
            ),

            "seller_feedback_score": seller.get(
                "feedbackScore"
            ),

            "seller_feedback_pct": seller.get(
                "feedbackPercentage"
            ),

            "item_country": location.get(
                "country"
            ),

            "item_city": location.get(
                "city"
            ),

            "collected_at_utc": collected_at,
        })

    return rows


# --------------------------------------------------
# Collect one query with pagination
# --------------------------------------------------

def collect_query(
    token,
    query_row,
    results_per_query,
):
    search_query = query_row["search_query"]

    all_rows = []

    collected_at = datetime.now(
        timezone.utc
    ).isoformat()

    # ----------------------------------------------
    # First page
    # ----------------------------------------------

    first_page_limit = min(
        PAGE_SIZE,
        results_per_query,
    )

    data = search_first_page(
        token=token,
        search_query=search_query,
        page_limit=first_page_limit,
    )

    items = data.get(
        "itemSummaries",
        [],
    ) or []

    remaining = (
        results_per_query - len(all_rows)
    )

    items = items[:remaining]

    rows = extract_rows(
        query_row=query_row,
        items=items,
        starting_rank=1,
        collected_at=collected_at,
    )

    all_rows.extend(rows)

    print(
        f"   Page 1: {len(rows)} listings"
    )

    next_url = data.get("next")
    page_number = 1

    # ----------------------------------------------
    # Additional pages
    # ----------------------------------------------

    while (
        next_url
        and len(all_rows) < results_per_query
    ):
        time.sleep(REQUEST_PAUSE_SECONDS)

        page_number += 1

        data = search_next_page(
            token=token,
            next_url=next_url,
        )

        items = data.get(
            "itemSummaries",
            [],
        ) or []

        remaining = (
            results_per_query
            - len(all_rows)
        )

        items = items[:remaining]

        if not items:
            break

        starting_rank = len(all_rows) + 1

        rows = extract_rows(
            query_row=query_row,
            items=items,
            starting_rank=starting_rank,
            collected_at=collected_at,
        )

        all_rows.extend(rows)

        print(
            f"   Page {page_number}: "
            f"{len(rows)} listings "
            f"(total {len(all_rows)})"
        )

        next_url = data.get("next")

    return all_rows


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    args = parse_args()

    if args.results_per_query <= 0:
        raise ValueError(
            "--results-per-query must be "
            "greater than 0."
        )

    selected_queries = load_selected_queries(
        args
    )

    print("\n------------------------------")
    print("eBay query collection")
    print("------------------------------")

    print(
        f"Queries selected: "
        f"{len(selected_queries)}"
    )

    print(
        f"Target results per query: "
        f"{args.results_per_query}"
    )

    print("\nQueries:")

    for _, row in selected_queries.iterrows():
        print(
            f"  - {row['query_id']}: "
            f"{row['search_query']}"
        )

    print()

    token = get_access_token()

    all_rows = []

    # ----------------------------------------------
    # Run selected queries
    # ----------------------------------------------

    for number, (_, query_row) in enumerate(
        selected_queries.iterrows(),
        start=1,
    ):
        query_id = query_row["query_id"]
        search_query = query_row[
            "search_query"
        ]

        print(
            f"\n[{number}/"
            f"{len(selected_queries)}] "
            f"{query_id}"
        )

        print(
            f"   Search: {search_query}"
        )

        try:
            rows = collect_query(
                token=token,
                query_row=query_row,
                results_per_query=(
                    args.results_per_query
                ),
            )

            all_rows.extend(rows)

            print(
                f"   ✅ Collected: "
                f"{len(rows)} listings"
            )

        except requests.RequestException as error:
            print(
                f"   ❌ Failed: {query_id}"
            )

            print(
                f"   {error}"
            )

        time.sleep(REQUEST_PAUSE_SECONDS)

    # ----------------------------------------------
    # Save results
    # ----------------------------------------------

    df = pd.DataFrame(all_rows)

    output_file = (
        PROJECT_ROOT / args.output
    )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        output_file,
        index=False,
    )

    # ----------------------------------------------
    # Summary
    # ----------------------------------------------

    print("\n------------------------------")
    print("Collection complete")
    print("------------------------------")

    print(
        f"Search hits: {len(df)}"
    )

    if not df.empty:
        print(
            f"Unique listings: "
            f"{df['item_id'].nunique()}"
        )

        print(
            f"Unique sellers: "
            f"{df['seller_username'].nunique()}"
        )

        print(
            f"Queries completed: "
            f"{df['query_id'].nunique()}"
        )

        print(
            "\nRows by cohort:"
        )

        print(
            df.groupby("cohort")
            .size()
            .to_string()
        )

    print(
        f"\n✅ Saved to:\n{output_file}"
    )


if __name__ == "__main__":
    main()