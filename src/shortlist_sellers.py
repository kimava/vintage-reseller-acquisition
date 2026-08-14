import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_ALL_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_classified_features.csv"
)

DEFAULT_PROFILE_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "seller_opportunity_profiles.csv"
)

DEFAULT_SHORTLIST_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "seller_shortlist.csv"
)

DEFAULT_MANUAL_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "manual_review"
    / "seller_shortlist_validation.csv"
)


TOP_N_PER_COHORT = 10

MIN_SAMPLE = 10
STRONG_SAMPLE = 25

COHORT_MIN_RATIO = 0.25
ELEVATED_REVIEW_RATIO = 0.16


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def resolve_path(path_value):
    path = Path(path_value)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path


def evidence_strength(sampled_count):
    if sampled_count >= STRONG_SAMPLE:
        return "strong"

    if sampled_count >= MIN_SAMPLE:
        return "moderate"

    return "limited"


def data_confidence(review_ratio):
    if review_ratio > ELEVATED_REVIEW_RATIO:
        return "elevated_uncertainty"

    return "normal"


def evidence_sort_value(value):
    order = {
        "strong": 2,
        "moderate": 1,
        "limited": 0,
    }

    return order.get(value, 0)


# --------------------------------------------------
# Qualified vintage cohorts
# --------------------------------------------------

def shortlist_qualified_cohort(
    df,
    cohort_name,
    ratio_column,
):
    """
    Y2K and Sports / Streetwear use the
    general vintage-qualified seller pool.
    """

    candidates = df[
        df[ratio_column] >= COHORT_MIN_RATIO
    ].copy()

    candidates[
        "_evidence_sort"
    ] = (
        candidates[
            "evidence_strength"
        ]
        .apply(
            evidence_sort_value
        )
    )

    candidates = (
        candidates
        .sort_values(
            by=[
                "_evidence_sort",
                ratio_column,
                "vintage_relevant_ratio",
                "needs_review_ratio",
                "sampled_listing_count",
            ],
            ascending=[
                False,
                False,
                False,
                True,
                False,
            ],
        )
        .head(
            TOP_N_PER_COHORT
        )
        .copy()
    )

    candidates[
        "shortlist_cohort"
    ] = cohort_name

    candidates[
        "cohort_ratio"
    ] = candidates[
        ratio_column
    ]

    candidates[
        "qualification_route"
    ] = (
        "general_vintage_qualification"
    )

    candidates[
        "shortlist_rank"
    ] = range(
        1,
        len(candidates) + 1,
    )

    return candidates


# --------------------------------------------------
# Sneaker-specific route
# --------------------------------------------------

def shortlist_sneakers(
    all_sellers,
):
    """
    Sneakers are evaluated separately because
    the general vintage qualification framework
    disproportionately filters modern or mixed-era
    sneaker specialists.

    Requirements:
    - at least 10 sampled listings
    - at least 25% observed sneaker concentration

    Vintage concentration is descriptive here,
    not a qualification requirement.
    """

    candidates = all_sellers[
        (
            all_sellers[
                "sampled_listing_count"
            ]
            >= MIN_SAMPLE
        )
        & (
            all_sellers[
                "sneaker_ratio"
            ]
            >= COHORT_MIN_RATIO
        )
    ].copy()

    candidates[
        "evidence_strength"
    ] = (
        candidates[
            "sampled_listing_count"
        ]
        .apply(
            evidence_strength
        )
    )

    candidates[
        "data_confidence"
    ] = (
        candidates[
            "needs_review_ratio"
        ]
        .apply(
            data_confidence
        )
    )

    candidates[
        "_evidence_sort"
    ] = (
        candidates[
            "evidence_strength"
        ]
        .apply(
            evidence_sort_value
        )
    )

    candidates = (
        candidates
        .sort_values(
            by=[
                "_evidence_sort",
                "sneaker_ratio",
                "needs_review_ratio",
                "sampled_listing_count",
            ],
            ascending=[
                False,
                False,
                True,
                False,
            ],
        )
        .head(
            TOP_N_PER_COHORT
        )
        .copy()
    )

    candidates[
        "shortlist_cohort"
    ] = "sneakers"

    candidates[
        "cohort_ratio"
    ] = candidates[
        "sneaker_ratio"
    ]

    candidates[
        "qualification_route"
    ] = (
        "sneaker_specific"
    )

    candidates[
        "shortlist_rank"
    ] = range(
        1,
        len(candidates) + 1,
    )

    return candidates


# --------------------------------------------------
# Manual validation table
# --------------------------------------------------

def create_manual_validation(
    shortlist,
):
    """
    One row per unique seller.

    A seller can appear in multiple cohort
    shortlists, but only needs one profile-level
    manual review.
    """

    cohort_summary = (
        shortlist
        .groupby(
            "seller_username"
        )[
            "shortlist_cohort"
        ]
        .apply(
            lambda values:
                ", ".join(
                    sorted(
                        set(values)
                    )
                )
        )
        .reset_index(
            name="shortlisted_cohorts"
        )
    )

    base_columns = [
        "seller_username",
        "sampled_listing_count",
        "vintage_relevant_ratio",
        "needs_review_ratio",
        "y2k_ratio",
        "sports_streetwear_ratio",
        "sneaker_ratio",
        "ebay_category_breadth",
    ]

    available_columns = [
        column
        for column in base_columns
        if column
        in shortlist.columns
    ]

    seller_base = (
        shortlist[
            available_columns
        ]
        .drop_duplicates(
            subset=[
                "seller_username",
            ]
        )
    )

    manual = (
        cohort_summary
        .merge(
            seller_base,
            on="seller_username",
            how="left",
            validate="one_to_one",
        )
    )

    # ----------------------------------------------
    # Human review fields
    # ----------------------------------------------

    manual[
        "manual_real_reseller"
    ] = ""

    manual[
        "manual_cohort_match"
    ] = ""

    manual[
        "manual_inventory_active"
    ] = ""

    manual[
        "manual_specialist_identity"
    ] = ""

    manual[
        "manual_contactable"
    ] = ""

    manual[
        "manual_final_include"
    ] = ""

    manual[
        "manual_notes"
    ] = ""

    return manual


# --------------------------------------------------
# Diagnostics
# --------------------------------------------------

def print_cohort_shortlist(
    shortlist,
    cohort,
):
    cohort_df = shortlist[
        shortlist[
            "shortlist_cohort"
        ]
        == cohort
    ]

    columns = [
        "shortlist_rank",
        "seller_username",
        "sampled_listing_count",
        "cohort_ratio",
        "vintage_relevant_ratio",
        "needs_review_ratio",
        "ebay_category_breadth",
        "qualification_route",
    ]

    columns = [
        column
        for column in columns
        if column
        in cohort_df.columns
    ]

    print(
        f"\nTop {cohort}:"
    )

    print(
        cohort_df[
            columns
        ].to_string(
            index=False
        )
    )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--all-input",
        default=str(
            DEFAULT_ALL_INPUT
        ),
    )

    parser.add_argument(
        "--profile-input",
        default=str(
            DEFAULT_PROFILE_INPUT
        ),
    )

    parser.add_argument(
        "--shortlist-output",
        default=str(
            DEFAULT_SHORTLIST_OUTPUT
        ),
    )

    parser.add_argument(
        "--manual-output",
        default=str(
            DEFAULT_MANUAL_OUTPUT
        ),
    )

    args = parser.parse_args()

    all_file = resolve_path(
        args.all_input
    )

    profile_file = resolve_path(
        args.profile_input
    )

    shortlist_file = resolve_path(
        args.shortlist_output
    )

    manual_file = resolve_path(
        args.manual_output
    )

    all_sellers = pd.read_csv(
        all_file
    )

    qualified = pd.read_csv(
        profile_file
    )

    # ----------------------------------------------
    # Build cohort shortlists
    # ----------------------------------------------

    y2k = shortlist_qualified_cohort(
        df=qualified,
        cohort_name="y2k",
        ratio_column="y2k_ratio",
    )

    sports = shortlist_qualified_cohort(
        df=qualified,
        cohort_name=(
            "sports_streetwear"
        ),
        ratio_column=(
            "sports_streetwear_ratio"
        ),
    )

    sneakers = shortlist_sneakers(
        all_sellers=all_sellers,
    )

    shortlist = pd.concat(
        [
            y2k,
            sports,
            sneakers,
        ],
        ignore_index=True,
        sort=False,
    )

    shortlist[
        "manual_validation_required"
    ] = True

    shortlist = shortlist.drop(
        columns=[
            "_evidence_sort",
        ],
        errors="ignore",
    )

    # ----------------------------------------------
    # Manual-validation table
    # ----------------------------------------------

    manual = (
        create_manual_validation(
            shortlist
        )
    )

    # ----------------------------------------------
    # Save
    # ----------------------------------------------

    shortlist_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    manual_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shortlist.to_csv(
        shortlist_file,
        index=False,
    )

    manual.to_csv(
        manual_file,
        index=False,
    )

    # ----------------------------------------------
    # Summary
    # ----------------------------------------------

    print("\n------------------------------")
    print("Seller shortlist")
    print("------------------------------")

    print(
        f"Cohort shortlist rows: "
        f"{len(shortlist)}"
    )

    print(
        f"Unique sellers to validate: "
        f"{shortlist['seller_username'].nunique()}"
    )

    print_cohort_shortlist(
        shortlist,
        "y2k",
    )

    print_cohort_shortlist(
        shortlist,
        "sports_streetwear",
    )

    print_cohort_shortlist(
        shortlist,
        "sneakers",
    )

    # ----------------------------------------------
    # Overlap
    # ----------------------------------------------

    overlap = (
        shortlist
        .groupby(
            "seller_username"
        )[
            "shortlist_cohort"
        ]
        .nunique()
    )

    multi_cohort_count = int(
        (overlap > 1).sum()
    )

    print(
        f"\nSellers shortlisted in "
        f">1 cohort: "
        f"{multi_cohort_count}"
    )

    print(
        "\nManual validation questions:"
    )

    print(
        "- real reseller?"
    )

    print(
        "- assortment matches cohort?"
    )

    print(
        "- inventory appears active?"
    )

    print(
        "- clear specialist identity?"
    )

    print(
        "- contactable / identifiable?"
    )

    print(
        f"\n✅ Shortlist saved to:\n"
        f"{shortlist_file}"
    )

    print(
        f"\n✅ Manual validation sheet "
        f"saved to:\n"
        f"{manual_file}"
    )


if __name__ == "__main__":
    main()