from pathlib import Path

import pandas as pd


# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILES = [
    PROJECT_ROOT
    / "data"
    / "raw"
    / "full_collection_20260813.csv",

    PROJECT_ROOT
    / "data"
    / "raw"
    / "full_collection_20260813_patch.csv",
]

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_observed.csv"
)


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def join_unique(values):
    """
    Join unique non-null values into a readable string.
    Useful for keeping discovery provenance.
    """
    cleaned = (
        pd.Series(values)
        .dropna()
        .astype(str)
        .str.strip()
    )

    cleaned = cleaned[
        cleaned != ""
    ]

    return " | ".join(
        sorted(cleaned.unique())
    )


def most_common_non_null(values):
    """
    Return the most frequently observed non-null value.
    Useful for seller metadata such as account type.
    """
    cleaned = (
        pd.Series(values)
        .dropna()
    )

    if cleaned.empty:
        return None

    return cleaned.mode().iloc[0]


# --------------------------------------------------
# Load collection
# --------------------------------------------------

def load_collection():
    frames = []

    for file_path in INPUT_FILES:
        if not file_path.exists():
            raise FileNotFoundError(
                f"Input file not found:\n{file_path}"
            )

        df = pd.read_csv(file_path)

        df["source_file"] = file_path.name

        frames.append(df)

    combined = pd.concat(
        frames,
        ignore_index=True,
    )

    return combined


# --------------------------------------------------
# Validate required columns
# --------------------------------------------------

def validate_columns(df):
    required_columns = {
        "query_id",
        "cohort",
        "query_type",
        "search_query",
        "item_id",
        "price",
        "seller_username",
        "seller_account_type",
        "seller_feedback_score",
        "seller_feedback_pct",
    }

    missing = required_columns - set(
        df.columns
    )

    if missing:
        raise ValueError(
            "Missing required columns: "
            f"{sorted(missing)}"
        )


# --------------------------------------------------
# Prepare data
# --------------------------------------------------

def prepare_data(df):
    df = df.copy()

    # Remove rows where seller identity is missing.
    # We cannot aggregate these meaningfully.
    df = df[
        df["seller_username"].notna()
    ].copy()

    df["seller_username"] = (
        df["seller_username"]
        .astype(str)
        .str.strip()
    )

    df = df[
        df["seller_username"] != ""
    ].copy()

    # Ensure numeric fields behave correctly.
    numeric_columns = [
        "price",
        "seller_feedback_score",
        "seller_feedback_pct",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    return df


# --------------------------------------------------
# Build seller-level aggregation
# --------------------------------------------------

def aggregate_sellers(df):

    # ==================================================
    # 1. Search-hit level metrics
    # ==================================================
    #
    # This preserves how often a seller appeared across
    # the discovery process.
    #
    # Same listing appearing in multiple queries counts
    # as multiple search hits here.
    # ==================================================

    search_metrics = (
        df.groupby("seller_username")
        .agg(
            search_hit_count=(
                "item_id",
                "size",
            ),

            unique_query_count=(
                "query_id",
                "nunique",
            ),

            unique_cohort_count=(
                "cohort",
                "nunique",
            ),

            unique_query_type_count=(
                "query_type",
                "nunique",
            ),

            matched_query_ids=(
                "query_id",
                join_unique,
            ),

            matched_queries=(
                "search_query",
                join_unique,
            ),

            matched_cohorts=(
                "cohort",
                join_unique,
            ),
        )
        .reset_index()
    )

    # ==================================================
    # 2. Unique seller-listing table
    # ==================================================
    #
    # Critical:
    #
    # The same eBay item may have appeared through
    # multiple search queries.
    #
    # We do NOT want that to inflate:
    #
    # - observed listing count
    # - median price
    # - inventory breadth
    #
    # So create one row per seller + item.
    # ==================================================

    unique_listings = (
        df.sort_values(
            [
                "seller_username",
                "item_id",
            ]
        )
        .drop_duplicates(
            subset=[
                "seller_username",
                "item_id",
            ],
            keep="first",
        )
        .copy()
    )

    listing_metrics = (
        unique_listings
        .groupby("seller_username")
        .agg(
            observed_listing_count=(
                "item_id",
                "nunique",
            ),

            median_observed_price=(
                "price",
                "median",
            ),

            min_observed_price=(
                "price",
                "min",
            ),

            max_observed_price=(
                "price",
                "max",
            ),
        )
        .reset_index()
    )

    # ==================================================
    # 3. Cohort-specific unique listing counts
    # ==================================================
    #
    # A seller may appear in Y2K, sports and sneakers.
    #
    # We count unique items observed within each cohort.
    # ==================================================

    seller_cohort_items = (
        df[
            [
                "seller_username",
                "item_id",
                "cohort",
            ]
        ]
        .drop_duplicates()
    )

    cohort_counts = (
        seller_cohort_items
        .groupby(
            [
                "seller_username",
                "cohort",
            ]
        )
        .size()
        .unstack(
            fill_value=0
        )
        .reset_index()
    )

    # Ensure all expected cohort columns exist.
    expected_cohorts = {
        "y2k_womenswear":
            "y2k_observed_listing_count",

        "sports_streetwear":
            "sports_observed_listing_count",

        "sneakers":
            "sneaker_observed_listing_count",
    }

    for original, renamed in (
        expected_cohorts.items()
    ):
        if original not in cohort_counts.columns:
            cohort_counts[original] = 0

    cohort_counts = cohort_counts.rename(
        columns=expected_cohorts
    )

    cohort_columns = [
        "seller_username",
        "y2k_observed_listing_count",
        "sports_observed_listing_count",
        "sneaker_observed_listing_count",
    ]

    cohort_counts = cohort_counts[
        cohort_columns
    ]

    # ==================================================
    # 4. Seller metadata
    # ==================================================
    #
    # Account type and feedback are supporting context,
    # not qualification criteria.
    #
    # Account type:
    # use most commonly observed value.
    #
    # Feedback:
    # use maximum observed value because it is a
    # cumulative seller signal and may vary slightly
    # between collection requests.
    # ==================================================

    seller_metadata = (
        df.groupby("seller_username")
        .agg(
            seller_account_type=(
                "seller_account_type",
                most_common_non_null,
            ),

            seller_feedback_score=(
                "seller_feedback_score",
                "max",
            ),

            seller_feedback_pct=(
                "seller_feedback_pct",
                "max",
            ),
        )
        .reset_index()
    )

    # ==================================================
    # 5. Merge seller-level features
    # ==================================================

    sellers = (
        search_metrics
        .merge(
            listing_metrics,
            on="seller_username",
            how="left",
        )
        .merge(
            cohort_counts,
            on="seller_username",
            how="left",
        )
        .merge(
            seller_metadata,
            on="seller_username",
            how="left",
        )
    )

    # ==================================================
    # 6. Derived discovery features
    # ==================================================

    sellers[
        "query_overlap_count"
    ] = (
        sellers["search_hit_count"]
        - sellers["observed_listing_count"]
    )

    sellers[
        "query_overlap_rate"
    ] = (
        sellers["query_overlap_count"]
        / sellers["search_hit_count"]
    ).round(3)

    # Share of observed listings associated with
    # each discovery cohort.
    #
    # NOTE:
    # Because one item can appear in more than one
    # cohort, these shares are NOT guaranteed to sum
    # to 1. This is intentional.

    sellers[
        "y2k_discovery_share"
    ] = (
        sellers[
            "y2k_observed_listing_count"
        ]
        / sellers["observed_listing_count"]
    ).round(3)

    sellers[
        "sports_discovery_share"
    ] = (
        sellers[
            "sports_observed_listing_count"
        ]
        / sellers["observed_listing_count"]
    ).round(3)

    sellers[
        "sneaker_discovery_share"
    ] = (
        sellers[
            "sneaker_observed_listing_count"
        ]
        / sellers["observed_listing_count"]
    ).round(3)

    # ==================================================
    # 7. Sort
    # ==================================================
    #
    # This is NOT seller scoring.
    #
    # Sorting simply puts sellers with more observed
    # discovery evidence near the top for inspection.
    # ==================================================

    sellers = sellers.sort_values(
        by=[
            "observed_listing_count",
            "unique_query_count",
            "search_hit_count",
        ],
        ascending=[
            False,
            False,
            False,
        ],
    ).reset_index(drop=True)

    return sellers


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    print("\n------------------------------")
    print("Seller aggregation")
    print("------------------------------")

    # Load
    df = load_collection()

    print(
        f"Combined search hits: {len(df)}"
    )

    # Validate
    validate_columns(df)

    # Prepare
    df = prepare_data(df)

    print(
        f"Rows with seller identity: {len(df)}"
    )

    print(
        f"Unique sellers before aggregation: "
        f"{df['seller_username'].nunique()}"
    )

    # Aggregate
    sellers = aggregate_sellers(df)

    # Save
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    sellers.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    # Summary
    print("\n------------------------------")
    print("Aggregation complete")
    print("------------------------------")

    print(
        f"Seller rows: {len(sellers)}"
    )

    print(
        f"Median observed listings per seller: "
        f"{sellers['observed_listing_count'].median():.1f}"
    )

    print(
        f"Max observed listings for one seller: "
        f"{sellers['observed_listing_count'].max()}"
    )

    print(
        f"Sellers found through >1 query: "
        f"{(sellers['unique_query_count'] > 1).sum()}"
    )

    print(
        f"Sellers found across >1 cohort: "
        f"{(sellers['unique_cohort_count'] > 1).sum()}"
    )

    print("\nTop 10 sellers by observed listings:\n")

    preview_columns = [
        "seller_username",
        "observed_listing_count",
        "search_hit_count",
        "unique_query_count",
        "unique_cohort_count",
        "median_observed_price",
        "y2k_observed_listing_count",
        "sports_observed_listing_count",
        "sneaker_observed_listing_count",
    ]

    print(
        sellers[
            preview_columns
        ]
        .head(10)
        .to_string(index=False)
    )

    print(
        f"\n✅ Saved to:\n{OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()