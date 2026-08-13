import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_CLASSIFIED_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "inventory_classified_rules.csv"
)

DEFAULT_OBSERVED_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_observed.csv"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_classified_features.csv"
)


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def resolve_path(path_value):
    path = Path(path_value)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path


def find_seller_column(df):
    """
    Prefer the requested seller username because
    enrichment was performed seller-by-seller.
    """

    candidates = [
        "requested_seller_username",
        "seller_username",
        "returned_seller_username",
        "seller",
        "username",
    ]

    for column in candidates:
        if column in df.columns:
            return column

    raise ValueError(
        "Could not find seller username column. "
        f"Checked: {candidates}"
    )


def normalise_bool(series):
    """
    Handles actual booleans and CSV strings.
    """

    return (
        series
        .fillna(False)
        .astype(str)
        .str.strip()
        .str.lower()
        .isin([
            "true",
            "1",
            "yes",
            "y",
        ])
    )


def safe_ratio(
    numerator,
    denominator,
):
    if denominator == 0:
        return 0.0

    return numerator / denominator


# --------------------------------------------------
# Seller aggregation
# --------------------------------------------------

def aggregate_seller(group):
    sampled_count = len(group)

    relevance = (
        group["rule_vintage_relevance"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    relevant_count = int(
        (relevance == "relevant").sum()
    )

    borderline_count = int(
        (relevance == "borderline").sum()
    )

    not_relevant_count = int(
        (relevance == "not_relevant").sum()
    )

    # ----------------------------------------------
    # Review / uncertainty
    # ----------------------------------------------

    needs_review = normalise_bool(
        group["needs_review"]
    )

    needs_review_count = int(
        needs_review.sum()
    )

    # ----------------------------------------------
    # Cohorts
    # ----------------------------------------------

    y2k = normalise_bool(
        group["rule_cohort_y2k"]
    )

    sports = normalise_bool(
        group[
            "rule_cohort_sports_streetwear"
        ]
    )

    sneakers = normalise_bool(
        group["rule_cohort_sneakers"]
    )

    y2k_count = int(
        y2k.sum()
    )

    sports_count = int(
        sports.sum()
    )

    sneaker_count = int(
        sneakers.sum()
    )

    # ----------------------------------------------
    # Conditions
    # ----------------------------------------------

    condition = (
        group["condition"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    new_with_tags_count = int(
        condition
        .str.contains(
            "new with tags",
            regex=False,
        )
        .sum()
    )

    pre_owned_count = int(
        condition
        .str.startswith(
            "pre-owned"
        )
        .sum()
    )

    # Optional broader new-item signal.
    new_item_count = int(
        condition
        .str.startswith("new")
        .sum()
    )

    # ----------------------------------------------
    # eBay assortment breadth
    # ----------------------------------------------

    category_path = (
        group["category_path"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    valid_categories = (
        category_path[
            category_path != ""
        ]
    )

    ebay_category_breadth = int(
        valid_categories.nunique()
    )

    # Keep dominant category for later QA /
    # interpretation.
    if len(valid_categories):
        dominant_category_path = (
            valid_categories
            .value_counts()
            .index[0]
        )
    else:
        dominant_category_path = ""

    # ----------------------------------------------
    # Confidence
    # ----------------------------------------------

    confidence = (
        group[
            "rule_classification_confidence"
        ]
        .fillna("")
        .astype(str)
        .str.lower()
    )

    low_confidence_count = int(
        (confidence == "low").sum()
    )

    # ----------------------------------------------
    # Return features
    # ----------------------------------------------

    return pd.Series({
        "sampled_listing_count":
            sampled_count,

        "vintage_relevant_count":
            relevant_count,

        "vintage_borderline_count":
            borderline_count,

        "vintage_not_relevant_count":
            not_relevant_count,

        "vintage_relevant_ratio":
            safe_ratio(
                relevant_count,
                sampled_count,
            ),

        "borderline_ratio":
            safe_ratio(
                borderline_count,
                sampled_count,
            ),

        "needs_review_count":
            needs_review_count,

        "needs_review_ratio":
            safe_ratio(
                needs_review_count,
                sampled_count,
            ),

        "low_confidence_count":
            low_confidence_count,

        "low_confidence_ratio":
            safe_ratio(
                low_confidence_count,
                sampled_count,
            ),

        "y2k_count":
            y2k_count,

        "y2k_ratio":
            safe_ratio(
                y2k_count,
                sampled_count,
            ),

        "sports_streetwear_count":
            sports_count,

        "sports_streetwear_ratio":
            safe_ratio(
                sports_count,
                sampled_count,
            ),

        "sneaker_count":
            sneaker_count,

        "sneaker_ratio":
            safe_ratio(
                sneaker_count,
                sampled_count,
            ),

        "ebay_category_breadth":
            ebay_category_breadth,

        "dominant_category_path":
            dominant_category_path,

        "new_with_tags_count":
            new_with_tags_count,

        "new_with_tags_ratio":
            safe_ratio(
                new_with_tags_count,
                sampled_count,
            ),

        "new_item_count":
            new_item_count,

        "new_item_ratio":
            safe_ratio(
                new_item_count,
                sampled_count,
            ),

        "pre_owned_count":
            pre_owned_count,

        "pre_owned_ratio":
            safe_ratio(
                pre_owned_count,
                sampled_count,
            ),
    })


# --------------------------------------------------
# Discovery-data merge
# --------------------------------------------------

def merge_observed_data(
    sellers,
    observed_file,
):
    """
    Merge discovery-stage seller evidence where
    available.

    This keeps discovery evidence separate from
    enriched-inventory evidence.
    """

    if not observed_file.exists():
        print(
            "\nObserved seller file not found. "
            "Skipping discovery-data merge."
        )

        return sellers

    observed = pd.read_csv(
        observed_file
    )

    observed_seller_col = (
        find_seller_column(
            observed
        )
    )

    observed = (
        observed
        .rename(
            columns={
                observed_seller_col:
                    "seller_username"
            }
        )
    )

    # Avoid duplicate seller rows.
    if observed[
        "seller_username"
    ].duplicated().any():
        raise ValueError(
            "sellers_observed.csv contains "
            "duplicate seller rows."
        )

    # Do not duplicate fields already produced by
    # classified inventory aggregation.
    keep_columns = [
        column
        for column in observed.columns
        if (
            column == "seller_username"
            or column not in sellers.columns
        )
    ]

    observed = observed[
        keep_columns
    ].copy()

    merged = sellers.merge(
        observed,
        on="seller_username",
        how="left",
        validate="one_to_one",
    )

    return merged


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default=str(
            DEFAULT_CLASSIFIED_INPUT
        ),
        help=(
            "Classified inventory CSV."
        ),
    )

    parser.add_argument(
        "--observed-input",
        default=str(
            DEFAULT_OBSERVED_INPUT
        ),
        help=(
            "Optional discovery-stage "
            "seller aggregation CSV."
        ),
    )

    parser.add_argument(
        "--output",
        default=str(
            DEFAULT_OUTPUT
        ),
        help=(
            "Seller-level feature output CSV."
        ),
    )

    args = parser.parse_args()

    input_file = resolve_path(
        args.input
    )

    observed_file = resolve_path(
        args.observed_input
    )

    output_file = resolve_path(
        args.output
    )

    # ----------------------------------------------
    # Load classified listings
    # ----------------------------------------------

    df = pd.read_csv(
        input_file
    )

    seller_col = find_seller_column(
        df
    )

    required = {
        seller_col,
        "item_id",
        "condition",
        "category_path",
        "rule_vintage_relevance",
        "rule_cohort_y2k",
        "rule_cohort_sports_streetwear",
        "rule_cohort_sneakers",
        "rule_classification_confidence",
        "needs_review",
    }

    missing = (
        required
        - set(df.columns)
    )

    if missing:
        raise ValueError(
            "Missing required columns: "
            f"{sorted(missing)}"
        )

    # ----------------------------------------------
    # Basic QA
    # ----------------------------------------------

    df = df[
        df[seller_col]
        .notna()
    ].copy()

    df[seller_col] = (
        df[seller_col]
        .astype(str)
        .str.strip()
    )

    df = df[
        df[seller_col] != ""
    ].copy()

    duplicate_pairs = int(
        df.duplicated(
            subset=[
                seller_col,
                "item_id",
            ]
        ).sum()
    )

    if duplicate_pairs:
        raise ValueError(
            "Duplicate seller-item pairs found: "
            f"{duplicate_pairs}"
        )

    print("\n------------------------------")
    print("Seller feature aggregation")
    print("------------------------------")

    print(
        f"Classified listings: {len(df)}"
    )

    print(
        f"Inventory sellers: "
        f"{df[seller_col].nunique()}"
    )

    print(
        f"Seller column: {seller_col}"
    )

    # ----------------------------------------------
    # Aggregate
    # ----------------------------------------------

    seller_features = (
        df
        .groupby(
            seller_col,
            dropna=False,
        )
        .apply(
            aggregate_seller,
            include_groups=False,
        )
        .reset_index()
        .rename(
            columns={
                seller_col:
                    "seller_username"
            }
        )
    )

    # ----------------------------------------------
    # Merge discovery evidence
    # ----------------------------------------------

    seller_features = (
        merge_observed_data(
            sellers=seller_features,
            observed_file=observed_file,
        )
    )

    # ----------------------------------------------
    # Sort only for readability.
    #
    # This is NOT a seller ranking.
    # ----------------------------------------------

    seller_features = (
        seller_features
        .sort_values(
            by=[
                "sampled_listing_count",
                "vintage_relevant_ratio",
            ],
            ascending=[
                False,
                False,
            ],
        )
        .reset_index(
            drop=True
        )
    )

    # ----------------------------------------------
    # Save
    # ----------------------------------------------

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    seller_features.to_csv(
        output_file,
        index=False,
    )

    # ----------------------------------------------
    # Summary
    # ----------------------------------------------

    print(
        f"\nAggregated sellers: "
        f"{len(seller_features)}"
    )

    print(
        "\nSampled listings per seller:"
    )

    print(
        seller_features[
            "sampled_listing_count"
        ]
        .describe()
        .round(2)
        .to_string()
    )

    print(
        "\nVintage relevant ratio:"
    )

    print(
        seller_features[
            "vintage_relevant_ratio"
        ]
        .describe()
        .round(3)
        .to_string()
    )

    print(
        "\nNeeds review ratio:"
    )

    print(
        seller_features[
            "needs_review_ratio"
        ]
        .describe()
        .round(3)
        .to_string()
    )

    print(
        "\nCohort ratio means:"
    )

    print(
        seller_features[
            [
                "y2k_ratio",
                "sports_streetwear_ratio",
                "sneaker_ratio",
            ]
        ]
        .mean()
        .round(3)
        .to_string()
    )

    print(
        "\nCategory breadth:"
    )

    print(
        seller_features[
            "ebay_category_breadth"
        ]
        .describe()
        .round(2)
        .to_string()
    )

    print(
        "\nTop 10 by vintage evidence "
        "(diagnostic only, NOT ranking):"
    )

    diagnostic = (
        seller_features[
            [
                "seller_username",
                "sampled_listing_count",
                "vintage_relevant_ratio",
                "needs_review_ratio",
                "y2k_ratio",
                "sports_streetwear_ratio",
                "sneaker_ratio",
                "ebay_category_breadth",
            ]
        ]
        .sort_values(
            by=[
                "vintage_relevant_ratio",
                "sampled_listing_count",
            ],
            ascending=[
                False,
                False,
            ],
        )
        .head(10)
    )

    print(
        diagnostic.to_string(
            index=False
        )
    )

    print(
        f"\n✅ Saved to:\n"
        f"{output_file}"
    )


if __name__ == "__main__":
    main()