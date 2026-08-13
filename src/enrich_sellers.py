import os
import json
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

CANDIDATE_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "enrichment_candidates.csv"
)

CACHE_DIR = (
    PROJECT_ROOT
    / "data"
    / "cache"
)

CATEGORY_CACHE_FILE = (
    CACHE_DIR
    / "ebay_gb_target_category.json"
)

DEFAULT_OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "seller_inventory_enriched_20260813.csv"
)

DEFAULT_STATUS_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "seller_inventory_enrichment_status_20260813.csv"
)

load_dotenv(PROJECT_ROOT / ".env")


# --------------------------------------------------
# eBay configuration
# --------------------------------------------------

TOKEN_URL = (
    "https://api.ebay.com/"
    "identity/v1/oauth2/token"
)

SEARCH_URL = (
    "https://api.ebay.com/"
    "buy/browse/v1/item_summary/search"
)

DEFAULT_TREE_URL = (
    "https://api.ebay.com/"
    "commerce/taxonomy/v1/"
    "get_default_category_tree_id"
)

CATEGORY_TREE_URL = (
    "https://api.ebay.com/"
    "commerce/taxonomy/v1/category_tree"
)

MARKETPLACE_ID = "EBAY_GB"

TARGET_CATEGORY_NAME = (
    "Clothes, Shoes & Accessories"
)

DEFAULT_LISTINGS_PER_SELLER = 50

REQUEST_PAUSE_SECONDS = 0.25


# --------------------------------------------------
# Credentials
# --------------------------------------------------

CLIENT_ID = os.getenv("EBAY_CLIENT_ID")
CLIENT_SECRET = os.getenv("EBAY_CLIENT_SECRET")

if not CLIENT_ID or not CLIENT_SECRET:
    raise ValueError(
        "Missing EBAY_CLIENT_ID or "
        "EBAY_CLIENT_SECRET in .env"
    )


# --------------------------------------------------
# Command-line arguments
# --------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Collect target-category eBay inventory "
            "for enrichment candidate sellers."
        )
    )

    parser.add_argument(
        "--listings-per-seller",
        type=int,
        default=DEFAULT_LISTINGS_PER_SELLER,
        help=(
            "Maximum recent target-category listings "
            "to collect per seller. Default: 50."
        ),
    )

    parser.add_argument(
        "--max-sellers",
        type=int,
        default=None,
        help=(
            "Optional number of sellers to process. "
            "Useful for testing."
        ),
    )

    parser.add_argument(
        "--output",
        default=str(
            DEFAULT_OUTPUT_FILE.relative_to(
                PROJECT_ROOT
            )
        ),
        help="Inventory output CSV path.",
    )

    parser.add_argument(
        "--status-output",
        default=str(
            DEFAULT_STATUS_FILE.relative_to(
                PROJECT_ROOT
            )
        ),
        help="Seller-level status CSV path.",
    )

    parser.add_argument(
        "--resume",
        action="store_true",
        help=(
            "Skip sellers already successfully "
            "processed in the status file."
        ),
    )

    parser.add_argument(
        "--refresh-taxonomy",
        action="store_true",
        help=(
            "Ignore cached category resolution "
            "and refresh the eBay category tree."
        ),
    )

    return parser.parse_args()


# --------------------------------------------------
# Shared headers
# --------------------------------------------------

def auth_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "X-EBAY-C-MARKETPLACE-ID": (
            MARKETPLACE_ID
        ),
    }


# --------------------------------------------------
# OAuth
# --------------------------------------------------

def get_access_token():
    credentials = (
        f"{CLIENT_ID}:{CLIENT_SECRET}"
    )

    encoded = base64.b64encode(
        credentials.encode("utf-8")
    ).decode("utf-8")

    response = requests.post(
        TOKEN_URL,
        headers={
            "Authorization": f"Basic {encoded}",
            "Content-Type": (
                "application/x-www-form-urlencoded"
            ),
        },
        data={
            "grant_type": "client_credentials",
            "scope": (
                "https://api.ebay.com/"
                "oauth/api_scope"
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
# eBay error handling
# --------------------------------------------------

def raise_for_ebay_error(
    response,
    context,
):
    if response.ok:
        return

    print(
        f"\n   eBay error during {context}:"
    )

    try:
        print(
            json.dumps(
                response.json(),
                indent=2,
            )
        )
    except ValueError:
        print(response.text)

    response.raise_for_status()


# --------------------------------------------------
# Taxonomy: current tree
# --------------------------------------------------

def get_default_category_tree(token):
    response = requests.get(
        DEFAULT_TREE_URL,
        headers=auth_headers(token),
        params={
            "marketplace_id": (
                MARKETPLACE_ID
            )
        },
        timeout=30,
    )

    raise_for_ebay_error(
        response,
        "default category tree lookup",
    )

    data = response.json()

    return {
        "category_tree_id":
            data["categoryTreeId"],

        "category_tree_version":
            data["categoryTreeVersion"],
    }


# --------------------------------------------------
# Taxonomy cache
# --------------------------------------------------

def load_category_cache():
    if not CATEGORY_CACHE_FILE.exists():
        return None

    try:
        with open(
            CATEGORY_CACHE_FILE,
            "r",
            encoding="utf-8",
        ) as file:
            return json.load(file)

    except (
        json.JSONDecodeError,
        OSError,
    ):
        return None


def save_category_cache(data):
    CACHE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        CATEGORY_CACHE_FILE,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            indent=2,
        )


# --------------------------------------------------
# Taxonomy tree traversal
# --------------------------------------------------

def find_category_matches(
    node,
    target_name,
    matches,
):
    """
    Recursively find exact category-name matches.

    We deliberately require an exact name match
    rather than fuzzy matching so a taxonomy change
    fails visibly instead of silently selecting the
    wrong category.
    """

    category = (
        node.get("category", {})
        or {}
    )

    category_name = (
        category.get("categoryName")
    )

    if category_name == target_name:
        matches.append({
            "category_id":
                category.get("categoryId"),

            "category_name":
                category_name,

            "category_level":
                node.get(
                    "categoryTreeNodeLevel"
                ),
        })

    children = (
        node.get(
            "childCategoryTreeNodes",
            [],
        )
        or []
    )

    for child in children:
        find_category_matches(
            child,
            target_name,
            matches,
        )


# --------------------------------------------------
# Taxonomy: retrieve full tree
# --------------------------------------------------

def fetch_category_tree(
    token,
    category_tree_id,
):
    url = (
        f"{CATEGORY_TREE_URL}/"
        f"{category_tree_id}"
    )

    response = requests.get(
        url,
        headers={
            **auth_headers(token),

            # eBay recommends compression because
            # the full taxonomy can be large.
            "Accept-Encoding": "gzip",
        },
        timeout=60,
    )

    raise_for_ebay_error(
        response,
        "category tree retrieval",
    )

    return response.json()


# --------------------------------------------------
# Resolve target fashion category
# --------------------------------------------------

def resolve_target_category(
    token,
    force_refresh=False,
):
    """
    Resolve Clothes, Shoes & Accessories once.

    Normal runs:
      1. get current tree ID/version
      2. reuse cache if version matches

    Only when the taxonomy changes or cache is
    missing do we download and traverse the full
    category tree.
    """

    tree_info = (
        get_default_category_tree(token)
    )

    tree_id = (
        tree_info["category_tree_id"]
    )

    tree_version = (
        tree_info[
            "category_tree_version"
        ]
    )

    print(
        f"eBay GB category tree: "
        f"{tree_id} "
        f"(version {tree_version})"
    )

    cached = load_category_cache()

    cache_is_valid = (
        cached is not None
        and not force_refresh
        and str(
            cached.get(
                "category_tree_id"
            )
        ) == str(tree_id)
        and str(
            cached.get(
                "category_tree_version"
            )
        ) == str(tree_version)
        and cached.get(
            "category_name"
        ) == TARGET_CATEGORY_NAME
        and cached.get(
            "category_id"
        )
    )

    if cache_is_valid:
        print(
            "✅ Using cached target category: "
            f"{cached['category_name']} "
            f"({cached['category_id']})"
        )

        return cached

    print(
        "Category cache missing or outdated."
    )

    print(
        "Retrieving current eBay GB taxonomy..."
    )

    tree = fetch_category_tree(
        token=token,
        category_tree_id=tree_id,
    )

    root = tree.get(
        "rootCategoryNode"
    )

    if not root:
        raise ValueError(
            "eBay taxonomy response did not "
            "contain rootCategoryNode."
        )

    matches = []

    find_category_matches(
        node=root,
        target_name=TARGET_CATEGORY_NAME,
        matches=matches,
    )

    if not matches:
        raise ValueError(
            "Could not find exact eBay GB "
            f"category '{TARGET_CATEGORY_NAME}'. "
            "Stop rather than guessing a "
            "replacement category."
        )

    # We intentionally want the broad top-level
    # fashion category.
    #
    # eBay category-tree level 0 is the root.
    # Top-level marketplace categories are level 1.
    top_level_matches = [
        match
        for match in matches
        if match["category_level"] == 1
    ]

    if not top_level_matches:
        raise ValueError(
            "Exact category-name matches were found, "
            "but none were top-level (level 1): "
            f"{matches}"
        )

    if len(top_level_matches) > 1:
        raise ValueError(
            "Multiple top-level exact matches found "
            f"for '{TARGET_CATEGORY_NAME}': "
            f"{top_level_matches}. "
            "Stop rather than selecting one silently."
        )

    match = top_level_matches[0]

    resolved = {
        "marketplace_id":
            MARKETPLACE_ID,

        "category_tree_id":
            tree_id,

        "category_tree_version":
            tree_version,

        "category_id":
            match["category_id"],

        "category_name":
            match["category_name"],

        "category_level":
            match["category_level"],

        "resolved_at_utc":
            datetime.now(
                timezone.utc
            ).isoformat(),
    }

    save_category_cache(
        resolved
    )

    print(
        "✅ Resolved target category: "
        f"{resolved['category_name']} "
        f"({resolved['category_id']})"
    )

    print(
        f"✅ Cached at:\n"
        f"{CATEGORY_CACHE_FILE}"
    )

    return resolved


# --------------------------------------------------
# Load enrichment candidates
# --------------------------------------------------

def load_candidates():
    if not CANDIDATE_FILE.exists():
        raise FileNotFoundError(
            f"Candidate file not found:\n"
            f"{CANDIDATE_FILE}"
        )

    candidates = pd.read_csv(
        CANDIDATE_FILE
    )

    if (
        "seller_username"
        not in candidates.columns
    ):
        raise ValueError(
            "seller_username column missing "
            "from enrichment_candidates.csv"
        )

    candidates = candidates[
        candidates[
            "seller_username"
        ].notna()
    ].copy()

    candidates["seller_username"] = (
        candidates[
            "seller_username"
        ]
        .astype(str)
        .str.strip()
    )

    candidates = candidates[
        candidates[
            "seller_username"
        ] != ""
    ].copy()

    return candidates


# --------------------------------------------------
# Seller inventory search
# --------------------------------------------------

def search_seller_inventory(
    token,
    seller_username,
    category_id,
    limit,
):
    """
    Search one seller within the broad target
    fashion category.

    category_ids provides the required search
    anchor.

    sellers restricts the results to one seller.
    """

    seller_filter = (
        f"sellers:{{{seller_username}}},"
        "itemLocationCountry:GB"
    )

    response = requests.get(
        SEARCH_URL,
        headers=auth_headers(token),
        params={
            "category_ids":
                category_id,

            "filter":
                seller_filter,

            "limit":
                limit,

            "sort":
                "newlyListed",

            "fieldgroups":
                "EXTENDED",
        },
        timeout=30,
    )

    raise_for_ebay_error(
        response,
        (
            "seller inventory search "
            f"for {seller_username}"
        ),
    )

    return response.json()


# --------------------------------------------------
# Extract listing rows
# --------------------------------------------------

def extract_inventory_rows(
    seller_username,
    data,
    collected_at,
    category_info,
):
    items = (
        data.get(
            "itemSummaries",
            [],
        )
        or []
    )

    # If `next` is present, more listings existed
    # beyond our requested sample.
    sample_capped = bool(
        data.get("next")
    )

    rows = []

    for rank, item in enumerate(
        items,
        start=1,
    ):
        seller = (
            item.get(
                "seller",
                {},
            )
            or {}
        )

        price = (
            item.get(
                "price",
                {},
            )
            or {}
        )

        location = (
            item.get(
                "itemLocation",
                {},
            )
            or {}
        )

        categories = (
            item.get(
                "categories",
                [],
            )
            or []
        )

        image = (
            item.get(
                "image",
                {},
            )
            or {}
        )

        # Search returns the category path,
        # including top/branch/leaf categories.
        category_names = [
            category.get(
                "categoryName"
            )
            for category in categories
            if category.get(
                "categoryName"
            )
        ]

        category_ids = [
            category.get(
                "categoryId"
            )
            for category in categories
            if category.get(
                "categoryId"
            )
        ]

        leaf_category_ids = (
            item.get(
                "leafCategoryIds",
                [],
            )
            or []
        )

        rows.append({
            "enrichment_seller_username":
                seller_username,

            "inventory_rank":
                rank,

            "item_id":
                item.get("itemId"),

            "title":
                item.get("title"),

            "short_description":
                item.get(
                    "shortDescription"
                ),

            "price":
                price.get("value"),

            "currency":
                price.get("currency"),

            "condition":
                item.get("condition"),

            "category_path":
                " > ".join(
                    category_names
                ),

            "category_id_path":
                " > ".join(
                    category_ids
                ),

            "leaf_category_ids":
                " | ".join(
                    leaf_category_ids
                ),

            "item_url":
                item.get(
                    "itemWebUrl"
                ),

            "image_url":
                image.get(
                    "imageUrl"
                ),

            "returned_seller_username":
                seller.get(
                    "username"
                ),

            "seller_account_type":
                seller.get(
                    "sellerAccountType"
                ),

            "seller_feedback_score":
                seller.get(
                    "feedbackScore"
                ),

            "seller_feedback_pct":
                seller.get(
                    "feedbackPercentage"
                ),

            "item_country":
                location.get(
                    "country"
                ),

            "item_city":
                location.get(
                    "city"
                ),

            "enrichment_category_id":
                category_info[
                    "category_id"
                ],

            "enrichment_category_name":
                category_info[
                    "category_name"
                ],

            "taxonomy_tree_version":
                category_info[
                    "category_tree_version"
                ],

            "inventory_sample_capped":
                sample_capped,

            "collected_at_utc":
                collected_at,
        })

    return rows


# --------------------------------------------------
# Resume helpers
# --------------------------------------------------

def load_completed_sellers(
    status_file,
):
    if not status_file.exists():
        return set()

    status = pd.read_csv(
        status_file
    )

    required = {
        "seller_username",
        "status",
    }

    if not required.issubset(
        status.columns
    ):
        return set()

    completed_statuses = {
        "SUCCESS",
        "NO_RESULTS",
    }

    completed = status[
        status["status"].isin(
            completed_statuses
        )
    ]

    return set(
        completed[
            "seller_username"
        ]
        .astype(str)
        .str.strip()
    )


# --------------------------------------------------
# Append checkpoint data
# --------------------------------------------------

def append_rows(
    rows,
    output_file,
):
    if not rows:
        return

    frame = pd.DataFrame(rows)

    write_header = (
        not output_file.exists()
    )

    frame.to_csv(
        output_file,
        mode="a",
        header=write_header,
        index=False,
    )


def append_status(
    status_row,
    status_file,
):
    frame = pd.DataFrame(
        [status_row]
    )

    write_header = (
        not status_file.exists()
    )

    frame.to_csv(
        status_file,
        mode="a",
        header=write_header,
        index=False,
    )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    args = parse_args()

    if (
        args.listings_per_seller <= 0
        or args.listings_per_seller > 200
    ):
        raise ValueError(
            "--listings-per-seller must "
            "be between 1 and 200."
        )

    output_file = (
        PROJECT_ROOT
        / args.output
    )

    status_file = (
        PROJECT_ROOT
        / args.status_output
    )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    status_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    candidates = load_candidates()

    if args.max_sellers is not None:
        candidates = (
            candidates
            .head(args.max_sellers)
            .copy()
        )

    completed_sellers = set()

    if args.resume:
        completed_sellers = (
            load_completed_sellers(
                status_file
            )
        )

        candidates = candidates[
            ~candidates[
                "seller_username"
            ].isin(
                completed_sellers
            )
        ].copy()

    print("\n------------------------------")
    print("Seller inventory enrichment")
    print("------------------------------")

    print(
        f"Sellers to process: "
        f"{len(candidates)}"
    )

    print(
        f"Max listings per seller: "
        f"{args.listings_per_seller}"
    )

    if args.resume:
        print(
            "Previously completed sellers "
            f"skipped: "
            f"{len(completed_sellers)}"
        )

    # ----------------------------------------------
    # Authenticate once
    # ----------------------------------------------

    token = get_access_token()

    # ----------------------------------------------
    # Resolve taxonomy once
    # ----------------------------------------------

    category_info = (
        resolve_target_category(
            token=token,
            force_refresh=(
                args.refresh_taxonomy
            ),
        )
    )

    print(
        "\nTarget enrichment category:"
    )

    print(
        f"  {category_info['category_name']}"
    )

    print(
        f"  category ID: "
        f"{category_info['category_id']}"
    )

    print(
        f"  taxonomy version: "
        f"{category_info['category_tree_version']}"
    )

    # ----------------------------------------------
    # Counters
    # ----------------------------------------------

    total_rows = 0
    success_count = 0
    no_result_count = 0
    failed_count = 0
    capped_count = 0

    # ----------------------------------------------
    # Process sellers one by one
    # ----------------------------------------------

    for number, (_, candidate) in enumerate(
        candidates.iterrows(),
        start=1,
    ):
        seller_username = (
            candidate[
                "seller_username"
            ]
        )

        print(
            f"\n[{number}/"
            f"{len(candidates)}] "
            f"{seller_username}"
        )

        collected_at = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        try:
            data = search_seller_inventory(
                token=token,
                seller_username=(
                    seller_username
                ),
                category_id=(
                    category_info[
                        "category_id"
                    ]
                ),
                limit=(
                    args.listings_per_seller
                ),
            )

            rows = extract_inventory_rows(
                seller_username=(
                    seller_username
                ),
                data=data,
                collected_at=(
                    collected_at
                ),
                category_info=(
                    category_info
                ),
            )

            # --------------------------------------
            # Listings found
            # --------------------------------------

            if rows:
                sample_capped = (
                    rows[0][
                        "inventory_sample_capped"
                    ]
                )

                append_rows(
                    rows,
                    output_file,
                )

                total_rows += len(rows)
                success_count += 1

                if sample_capped:
                    capped_count += 1

                append_status(
                    {
                        "seller_username":
                            seller_username,

                        "status":
                            "SUCCESS",

                        "listings_collected":
                            len(rows),

                        "sample_capped":
                            sample_capped,

                        "category_id":
                            category_info[
                                "category_id"
                            ],

                        "category_name":
                            category_info[
                                "category_name"
                            ],

                        "taxonomy_tree_version":
                            category_info[
                                "category_tree_version"
                            ],

                        "error":
                            None,

                        "processed_at_utc":
                            collected_at,
                    },
                    status_file,
                )

                print(
                    f"   ✅ {len(rows)} "
                    "target-category listings"
                )

                if sample_capped:
                    print(
                        "   ↳ additional listings "
                        "exist beyond sample cap"
                    )

            # --------------------------------------
            # No matching fashion inventory
            # --------------------------------------

            else:
                no_result_count += 1

                append_status(
                    {
                        "seller_username":
                            seller_username,

                        "status":
                            "NO_RESULTS",

                        "listings_collected":
                            0,

                        "sample_capped":
                            False,

                        "category_id":
                            category_info[
                                "category_id"
                            ],

                        "category_name":
                            category_info[
                                "category_name"
                            ],

                        "taxonomy_tree_version":
                            category_info[
                                "category_tree_version"
                            ],

                        "error":
                            None,

                        "processed_at_utc":
                            collected_at,
                    },
                    status_file,
                )

                print(
                    "   ⚪ No target-category "
                    "listings returned"
                )

        # ------------------------------------------
        # Request failed
        # ------------------------------------------

        except requests.RequestException as error:
            failed_count += 1

            error_message = str(error)

            append_status(
                {
                    "seller_username":
                        seller_username,

                    "status":
                        "FAILED",

                    "listings_collected":
                        0,

                    "sample_capped":
                        False,

                    "category_id":
                        category_info[
                            "category_id"
                        ],

                    "category_name":
                        category_info[
                            "category_name"
                        ],

                    "taxonomy_tree_version":
                        category_info[
                            "category_tree_version"
                        ],

                    "error":
                        error_message,

                    "processed_at_utc":
                        collected_at,
                },
                status_file,
            )

            print(
                f"   ❌ Failed: "
                f"{error_message}"
            )

        time.sleep(
            REQUEST_PAUSE_SECONDS
        )

    # ----------------------------------------------
    # Final summary
    # ----------------------------------------------

    print("\n------------------------------")
    print("Enrichment complete")
    print("------------------------------")

    print(
        f"Successful sellers: "
        f"{success_count}"
    )

    print(
        f"No-result sellers: "
        f"{no_result_count}"
    )

    print(
        f"Failed sellers: "
        f"{failed_count}"
    )

    print(
        f"Inventory rows collected: "
        f"{total_rows}"
    )

    print(
        f"Sellers hitting sample cap: "
        f"{capped_count}"
    )

    print(
        f"\n✅ Inventory saved to:\n"
        f"{output_file}"
    )

    print(
        f"\n✅ Status saved to:\n"
        f"{status_file}"
    )


if __name__ == "__main__":
    main()