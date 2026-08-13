import os
import base64
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("EBAY_CLIENT_ID")
CLIENT_SECRET = os.getenv("EBAY_CLIENT_SECRET")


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

    print("OAuth status:", response.status_code)
    response.raise_for_status()

    return response.json()["access_token"]


def search_ebay(token, query="Miss Sixty vintage", limit=20):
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

    print("Search status:", response.status_code)

    if response.status_code != 200:
        print(response.text)

    response.raise_for_status()

    return response.json()


def main():
    token = get_access_token()

    data = search_ebay(
        token,
        query="Miss Sixty vintage",
        limit=20,
    )

    rows = []

    for item in data.get("itemSummaries", []):
        seller = item.get("seller", {})
        price = item.get("price", {})
        location = item.get("itemLocation", {})
        categories = item.get("categories", [])

        rows.append({
            "query_id": "Y2K_BRAND_01",
            "cohort": "y2k_womenswear",
            "search_query": "Miss Sixty vintage",
            "item_id": item.get("itemId"),
            "title": item.get("title"),
            "price": price.get("value"),
            "currency": price.get("currency"),
            "condition": item.get("condition"),
            "seller_username": seller.get("username"),
            "seller_account_type": seller.get("sellerAccountType"),
            "seller_feedback_score": seller.get("feedbackScore"),
            "seller_feedback_pct": seller.get("feedbackPercentage"),
            "item_country": location.get("country"),
            "item_city": location.get("city"),
            "category": (
                categories[-1].get("categoryName")
                if categories else None
            ),
            "item_url": item.get("itemWebUrl"),
        })

    df = pd.DataFrame(rows)

    os.makedirs("data/raw", exist_ok=True)

    df.to_csv(
        "data/raw/smoke_test_miss_sixty.csv",
        index=False,
    )

    print(f"\n✅ Saved {len(df)} listings")
    print()
    print(
        df[
            [
                "title",
                "price",
                "seller_username",
                "seller_account_type",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()