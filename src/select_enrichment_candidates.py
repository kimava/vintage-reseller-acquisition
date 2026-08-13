from pathlib import Path

import pandas as pd


# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_observed.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "enrichment_candidates.csv"
)


# --------------------------------------------------
# Candidate thresholds
# --------------------------------------------------
#
# These are NOT seller qualification thresholds.
#
# They only determine whether a seller has enough
# discovery evidence to justify further inventory
# enrichment.
#
# Thresholds can be revised after reviewing the
# resulting candidate population.
# --------------------------------------------------

MIN_OBSERVED_LISTINGS = 3

MIN_MULTIQUERY_LISTINGS = 2
MIN_UNIQUE_QUERIES = 2


# --------------------------------------------------
# Load seller data
# --------------------------------------------------

def load_sellers():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found:\n{INPUT_FILE}"
        )

    return pd.read_csv(INPUT_FILE)


# --------------------------------------------------
# Validate
# --------------------------------------------------

def validate_columns(df):
    required_columns = {
        "seller_username",
        "observed_listing_count",
        "search_hit_count",
        "unique_query_count",
        "unique_cohort_count",
        "seller_account_type",
        "seller_feedback_score",
        "seller_feedback_pct",
        "median_observed_price",
        "y2k_observed_listing_count",
        "sports_observed_listing_count",
        "sneaker_observed_listing_count",
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            "Missing required columns: "
            f"{sorted(missing)}"
        )


# --------------------------------------------------
# Candidate selection
# --------------------------------------------------

def select_candidates(df):
    df = df.copy()

    # ----------------------------------------------
    # Rule A:
    # At least 3 distinct observed listings
    # ----------------------------------------------

    rule_inventory_depth = (
        df["observed_listing_count"]
        >= MIN_OBSERVED_LISTINGS
    )

    # ----------------------------------------------
    # Rule B:
    # At least 2 distinct observed listings
    # AND discovered through at least 2 queries
    #
    # This avoids selecting a seller purely because
    # one listing appeared in multiple queries.
    # ----------------------------------------------

    rule_multiquery = (
        (
            df["observed_listing_count"]
            >= MIN_MULTIQUERY_LISTINGS
        )
        &
        (
            df["unique_query_count"]
            >= MIN_UNIQUE_QUERIES
        )
    )

    df["passes_inventory_depth_rule"] = (
        rule_inventory_depth
    )

    df["passes_multiquery_rule"] = (
        rule_multiquery
    )

    df["enrichment_candidate"] = (
        rule_inventory_depth
        | rule_multiquery
    )

    candidates = df[
        df["enrichment_candidate"]
    ].copy()

    # ----------------------------------------------
    # Explain why each seller was selected
    # ----------------------------------------------

    def get_selection_reason(row):
        inventory = row[
            "passes_inventory_depth_rule"
        ]

        multiquery = row[
            "passes_multiquery_rule"
        ]

        if inventory and multiquery:
            return (
                "inventory_depth + multiquery_signal"
            )

        if inventory:
            return "inventory_depth"

        if multiquery:
            return "multiquery_signal"

        return None

    candidates["selection_reason"] = (
        candidates.apply(
            get_selection_reason,
            axis=1,
        )
    )

    # ----------------------------------------------
    # Sort for operational convenience only.
    #
    # IMPORTANT:
    # This is not a commercial seller ranking.
    # ----------------------------------------------

    candidates = candidates.sort_values(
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

    return candidates


# --------------------------------------------------
# Summary
# --------------------------------------------------

def print_summary(
    all_sellers,
    candidates,
):
    total = len(all_sellers)
    selected = len(candidates)

    selection_rate = (
        selected / total * 100
        if total
        else 0
    )

    print("\n------------------------------")
    print("Enrichment candidate selection")
    print("------------------------------")

    print(
        f"Total discovered sellers: {total}"
    )

    print(
        f"Selected candidates: {selected}"
    )

    print(
        f"Selection rate: "
        f"{selection_rate:.1f}%"
    )

    print(
        "\nSelection reasons:"
    )

    print(
        candidates[
            "selection_reason"
        ]
        .value_counts()
        .to_string()
    )

    print(
        "\nObserved listing distribution "
        "among candidates:"
    )

    print(
        candidates[
            "observed_listing_count"
        ]
        .describe()
        .round(2)
        .to_string()
    )

    print(
        "\nCandidates by discovery cohort:"
    )

    cohort_summary = pd.DataFrame({
        "cohort": [
            "Y2K womenswear",
            "Sports & streetwear",
            "Sneakers",
        ],

        "candidate_sellers_with_signal": [
            (
                candidates[
                    "y2k_observed_listing_count"
                ] > 0
            ).sum(),

            (
                candidates[
                    "sports_observed_listing_count"
                ] > 0
            ).sum(),

            (
                candidates[
                    "sneaker_observed_listing_count"
                ] > 0
            ).sum(),
        ],
    })

    print(
        cohort_summary.to_string(
            index=False
        )
    )

    print(
        "\nTop 15 candidates by "
        "observed discovery evidence:\n"
    )

    preview_columns = [
        "seller_username",
        "observed_listing_count",
        "unique_query_count",
        "unique_cohort_count",
        "selection_reason",
        "seller_account_type",
        "median_observed_price",
    ]

    print(
        candidates[
            preview_columns
        ]
        .head(15)
        .to_string(
            index=False
        )
    )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    sellers = load_sellers()

    validate_columns(sellers)

    candidates = select_candidates(
        sellers
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    candidates.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print_summary(
        all_sellers=sellers,
        candidates=candidates,
    )

    print(
        f"\n✅ Saved to:\n{OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()