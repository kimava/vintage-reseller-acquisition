import os
import base64
import time
import argparse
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
# Credentials
# --------------------------------------------------

CLIENT_ID = os.getenv("EBAY_CLIENT_ID")
CLIENT_SECRET = os.getenv("EBAY_CLIENT_SECRET")

if not CLIENT_ID or not CLIENT_SECRET:
    raise ValueError(
        "Missing EBAY_CLIENT_ID or EBAY_CLIENT_SECRET in .env"
    )


# --------------------------------------------------
# CLI arguments
# --------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Collect eBay listings for selected query IDs."
    )

    parser.add_argument(
        "--query-ids",
        nargs="+",
        required=True,
        help="Query IDs from config/queries.csv",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Number of listings to collect per query",
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Output CSV path relative to project root",
    )

    return parser.parse_args()


# --------------------------------------------------
# OAuth
# --------------------------------------------------

def get_access_token():
    credentials = f"{CLIENT_ID}:{CLIENT_SECRET}"

    encoded_credentials = base64.b64encode(
        credentials.encode()
    ).decode()

    response = requests.post(
        "https://api.ebay.com/identity/v1/oauth2/token",
        headers={
            "Authorization": f"Basic {encoded_credentials}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        data={
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope",
        },
        timeout=30,
    )

    print(f"OAuth status: {response.status_code}")
    response.raise_for_status()

    return response.json()["access_token"]


# --------------------------------------------------
# Search
# --------------------------------------------------

def search_ebay(token, query, limit):
    response = requests.get(
        "https://api.ebay.com/buy/browse/v1/item_summary/search",
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_GB",
        },
        params={
            "q": query,
            "limit": limit,
            "filter": "itemLocationCountry:GB",
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


# --------------------------------------------------
# Parse listings
# --------------------------------------------------

def extract_rows(query_row, data):
    rows = []

    for rank, item in enumerate(
        data.get("itemSummaries", []),
        start=1,
    ):
        seller = item.get("seller", {}) or {}
        price = item.get("price", {}) or {}
        location = item.get("itemLocation", {}) or {}
        categories = item.get("categories", []) or []

        rows.append({
            "query_id": query_row["query_id"],
            "cohort": query_row["cohort"],
            "query_type": query_row["query_type"],
            "search_query": query_row["search_query"],
            "search_rank": rank,

            "item_id": item.get("itemId"),
            "title": item.get("title"),
            "price": price.get("value"),
            "currency": price.get("currency"),
            "condition": item.get("condition"),

            "category": (
                categories[-1].get("categoryName")
                if categories
                else None
            ),

            "item_url": item.get("itemWebUrl"),

            "seller_username": seller.get("username"),
            "seller_account_type": seller.get(
                "sellerAccountType"
            ),
            "seller_feedback_score": seller.get(
                "feedbackScore"
            ),
            "seller_feedback_pct": seller.get(
                "feedbackPercentage"
            ),

            "item_country": location.get("country"),
            "item_city": location.get("city"),
        })

    return rows


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    args = parse_args()

    queries = pd.read_csv(QUERY_FILE)

    # Validate query IDs
    selected = queries[
        queries["query_id"].isin(args.query_ids)
    ].copy()

    missing = set(args.query_ids) - set(
        selected["query_id"]
    )

    if missing:
        raise ValueError(
            f"Query IDs not found in queries.csv: {missing}"
        )

    # Preserve CLI order
    selected["run_order"] = selected[
        "query_id"
    ].apply(args.query_ids.index)

    selected = selected.sort_values("run_order")

    print(
        f"\nRunning {len(selected)} queries "
        f"with limit={args.limit}"
    )

    token = get_access_token()

    all_rows = []

    for number, (_, query_row) in enumerate(
        selected.iterrows(),
        start=1,
    ):
        query_id = query_row["query_id"]
        search_query = query_row["search_query"]

        print(
            f"\n[{number}/{len(selected)}] "
            f"{query_id}: {search_query}"
        )

        try:
            data = search_ebay(
                token,
                search_query,
                args.limit,
            )

            rows = extract_rows(
                query_row,
                data,
            )

            all_rows.extend(rows)

            print(
                f"✅ Retrieved {len(rows)} listings"
            )

        except requests.RequestException as error:
            print(f"❌ Failed: {query_id}")
            print(error)

        time.sleep(0.5)

    df = pd.DataFrame(all_rows)

    output_file = PROJECT_ROOT / args.output

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        output_file,
        index=False,
    )

    print("\n------------------------------")
    print("Collection complete")
    print("------------------------------")

    print(f"Search hits: {len(df)}")

    if not df.empty:
        print(
            f"Unique listings: "
            f"{df['item_id'].nunique()}"
        )

        print(
            f"Unique sellers: "
            f"{df['seller_username'].nunique()}"
        )

    print(f"\n✅ Saved to:\n{output_file}")


if __name__ == "__main__":
    main()