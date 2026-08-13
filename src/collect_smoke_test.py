import os
import base64
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv


# --------------------------------------------------
# Project paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

QUERY_FILE = PROJECT_ROOT / "config" / "queries.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "raw" / "smoke_test_listings.csv"
SUMMARY_FILE = PROJECT_ROOT / "data" / "raw" / "smoke_test_query_summary.csv"

load_dotenv(PROJECT_ROOT / ".env")


# --------------------------------------------------
# eBay credentials
# --------------------------------------------------

CLIENT_ID = os.getenv("EBAY_CLIENT_ID")
CLIENT_SECRET = os.getenv("EBAY_CLIENT_SECRET")

if not CLIENT_ID or not CLIENT_SECRET:
    raise ValueError(
        "Missing EBAY_CLIENT_ID or EBAY_CLIENT_SECRET in .env"
    )


# --------------------------------------------------
# Smoke-test queries
# One Brand/Product(or Model)/Theme query per cohort
# --------------------------------------------------

TEST_QUERY_IDS = [
    # Y2K
    "Y2K_BRAND_01",
    "Y2K_PRODUCT_01",
    "Y2K_THEME_01",

    # Sports & Streetwear
    "SPORT_BRAND_01",
    "SPORT_PRODUCT_01",
    "SPORT_THEME_01",

    # Sneakers
    "SNEAKER_BRAND_01",
    "SNEAKER_MODEL_01",
    "SNEAKER_THEME_01",
]

RESULTS_PER_QUERY = 20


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
# Search one query
# --------------------------------------------------

def search_ebay(token, query, limit=20):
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
# Convert API response into rows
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
            # Discovery information
            "query_id": query_row["query_id"],
            "cohort": query_row["cohort"],
            "query_type": query_row["query_type"],
            "search_query": query_row["search_query"],
            "search_rank": rank,

            # Listing information
            "item_id": item.get("itemId"),
            "title": item.get("title"),
            "price": price.get("value"),
            "currency": price.get("currency"),
            "condition": item.get("condition"),
            "category": (
                categories[-1].get("categoryName")
                if categories else None
            ),
            "item_url": item.get("itemWebUrl"),

            # Seller information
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

            # Location
            "item_country": location.get("country"),
            "item_city": location.get("city"),
        })

    return rows


# --------------------------------------------------
# Main collection
# --------------------------------------------------

def main():
    print("\nLoading queries...")

    queries = pd.read_csv(QUERY_FILE)

    # Make sure IDs are unique
    if queries["query_id"].duplicated().any():
        duplicates = queries.loc[
            queries["query_id"].duplicated(),
            "query_id"
        ].tolist()

        raise ValueError(
            f"Duplicate query IDs found: {duplicates}"
        )

    test_queries = queries[
        queries["query_id"].isin(TEST_QUERY_IDS)
    ].copy()

    # Preserve the order defined above
    test_queries["test_order"] = test_queries[
        "query_id"
    ].apply(TEST_QUERY_IDS.index)

    test_queries = test_queries.sort_values(
        "test_order"
    )

    missing_queries = set(TEST_QUERY_IDS) - set(
        test_queries["query_id"]
    )

    if missing_queries:
        raise ValueError(
            f"These query IDs are missing from queries.csv: "
            f"{missing_queries}"
        )

    print(
        f"Found {len(test_queries)} smoke-test queries."
    )

    # Get OAuth token once
    token = get_access_token()

    all_rows = []

    # Run each search
    for number, (_, query_row) in enumerate(
        test_queries.iterrows(),
        start=1,
    ):
        query_id = query_row["query_id"]
        search_query = query_row["search_query"]

        print(
            f"\n[{number}/{len(test_queries)}] "
            f"{query_id}: {search_query}"
        )

        try:
            data = search_ebay(
                token,
                search_query,
                RESULTS_PER_QUERY,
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
            print(
                f"❌ Failed: {query_id}"
            )
            print(error)

        # Small pause between requests
        time.sleep(0.5)

    # --------------------------------------------------
    # Save raw search-hit data
    # --------------------------------------------------

    df = pd.DataFrame(all_rows)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    # --------------------------------------------------
    # Basic query summary
    # --------------------------------------------------

    if not df.empty:
        summary = (
            df.groupby(
                [
                    "query_id",
                    "cohort",
                    "query_type",
                    "search_query",
                ],
                dropna=False,
            )
            .agg(
                results_returned=("item_id", "size"),
                unique_items=("item_id", "nunique"),
                unique_sellers=(
                    "seller_username",
                    "nunique",
                ),
                business_sellers=(
                    "seller_account_type",
                    lambda x: (
                        x == "BUSINESS"
                    ).sum(),
                ),
                individual_sellers=(
                    "seller_account_type",
                    lambda x: (
                        x == "INDIVIDUAL"
                    ).sum(),
                ),
                missing_seller_type=(
                    "seller_account_type",
                    lambda x: x.isna().sum(),
                ),
            )
            .reset_index()
        )

        summary.to_csv(
            SUMMARY_FILE,
            index=False,
        )

    # --------------------------------------------------
    # Final console summary
    # --------------------------------------------------

    print("\n------------------------------")
    print("Smoke test complete")
    print("------------------------------")

    print(f"Total search hits: {len(df)}")

    if not df.empty:
        print(
            f"Unique listings: "
            f"{df['item_id'].nunique()}"
        )

        print(
            f"Unique sellers: "
            f"{df['seller_username'].nunique()}"
        )

    print(f"\nRaw data:\n{OUTPUT_FILE}")
    print(f"\nQuery summary:\n{SUMMARY_FILE}")


if __name__ == "__main__":
    main()