import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_SHORTLIST_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "seller_shortlist.csv"
)

DEFAULT_REVIEWED_INPUT = (
    PROJECT_ROOT
    / "data"
    / "manual_review"
    / "seller_shortlist_validation_reviewed.csv"
)

DEFAULT_FINAL_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "final_seller_recommendations.csv"
)

DEFAULT_SUMMARY_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "final_cohort_summary.csv"
)


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def resolve_path(path_value):
    path = Path(path_value)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path


def normalise_bool(value):
    if pd.isna(value):
        return False

    value = str(value).strip().lower()

    return value in {
        "true",
        "1",
        "yes",
        "y",
    }


def normalise_reachability(value):
    """
    Supports either:
    TRUE / FALSE

    or richer manual values such as:
    external
    platform_only
    not_found
    """

    if pd.isna(value):
        return "not_found"

    value = str(value).strip().lower()

    if value in {
        "true",
        "1",
        "yes",
        "y",
        "external",
        "externally_contactable",
    }:
        return "external"

    if value in {
        "false",
        "0",
        "no",
        "n",
        "platform_only",
        "ebay_only",
        "ebay",
    }:
        return "platform_only"

    if value in {
        "",
        "not_found",
        "unknown",
    }:
        return "not_found"

    # Preserve any custom value rather than
    # silently throwing it away.
    return value


# --------------------------------------------------
# Cohort summary
# --------------------------------------------------

def build_cohort_summary(
    shortlist,
    final_rows,
):
    cohorts = [
        "y2k",
        "sports_streetwear",
        "sneakers",
    ]

    results = []

    for cohort in cohorts:
        before = shortlist[
            shortlist["shortlist_cohort"]
            == cohort
        ].copy()

        after = final_rows[
            final_rows["shortlist_cohort"]
            == cohort
        ].copy()

        shortlisted_count = len(before)
        final_count = len(after)

        pass_rate = (
            final_count / shortlisted_count
            if shortlisted_count
            else 0
        )

        if final_count:
            median_cohort_ratio = (
                after["cohort_ratio"]
                .median()
            )

            median_vintage_ratio = (
                after[
                    "vintage_relevant_ratio"
                ]
                .median()
            )

            median_review_ratio = (
                after[
                    "needs_review_ratio"
                ]
                .median()
            )

            strong_evidence_count = int(
                (
                    after[
                        "evidence_strength"
                    ]
                    == "strong"
                ).sum()
            )

            normal_confidence_count = int(
                (
                    after[
                        "data_confidence"
                    ]
                    == "normal"
                ).sum()
            )

            external_count = int(
                (
                    after[
                        "final_reachability"
                    ]
                    == "external"
                ).sum()
            )

            platform_only_count = int(
                (
                    after[
                        "final_reachability"
                    ]
                    == "platform_only"
                ).sum()
            )

        else:
            median_cohort_ratio = 0
            median_vintage_ratio = 0
            median_review_ratio = 0
            strong_evidence_count = 0
            normal_confidence_count = 0
            external_count = 0
            platform_only_count = 0

        results.append({
            "cohort":
                cohort,

            "shortlisted_sellers":
                shortlisted_count,

            "final_validated_sellers":
                final_count,

            "validation_pass_rate":
                pass_rate,

            "median_cohort_ratio":
                median_cohort_ratio,

            "median_vintage_relevant_ratio":
                median_vintage_ratio,

            "median_needs_review_ratio":
                median_review_ratio,

            "strong_evidence_sellers":
                strong_evidence_count,

            "normal_confidence_sellers":
                normal_confidence_count,

            "external_contact_sellers":
                external_count,

            "platform_only_sellers":
                platform_only_count,
        })

    return pd.DataFrame(
        results
    )


# --------------------------------------------------
# Console output
# --------------------------------------------------

def print_final_cohort(
    df,
    cohort,
):
    cohort_df = df[
        df["shortlist_cohort"]
        == cohort
    ].copy()

    print(
        f"\nFinal {cohort}:"
    )

    if cohort_df.empty:
        print(
            "No validated sellers."
        )
        return

    columns = [
        "seller_username",
        "sampled_listing_count",
        "cohort_ratio",
        "vintage_relevant_ratio",
        "needs_review_ratio",
        "evidence_strength",
        "final_reachability",
        "manual_specialist_identity",
        "manual_notes",
    ]

    columns = [
        column
        for column in columns
        if column in cohort_df.columns
    ]

    cohort_df = (
        cohort_df
        .sort_values(
            by=[
                "cohort_ratio",
                "needs_review_ratio",
                "sampled_listing_count",
            ],
            ascending=[
                False,
                True,
                False,
            ],
        )
    )

    print(
        cohort_df[
            columns
        ]
        .to_string(
            index=False
        )
    )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--shortlist-input",
        default=str(
            DEFAULT_SHORTLIST_INPUT
        ),
    )

    parser.add_argument(
        "--reviewed-input",
        default=str(
            DEFAULT_REVIEWED_INPUT
        ),
    )

    parser.add_argument(
        "--final-output",
        default=str(
            DEFAULT_FINAL_OUTPUT
        ),
    )

    parser.add_argument(
        "--summary-output",
        default=str(
            DEFAULT_SUMMARY_OUTPUT
        ),
    )

    args = parser.parse_args()

    shortlist_file = resolve_path(
        args.shortlist_input
    )

    reviewed_file = resolve_path(
        args.reviewed_input
    )

    final_file = resolve_path(
        args.final_output
    )

    summary_file = resolve_path(
        args.summary_output
    )

    # ----------------------------------------------
    # Load
    # ----------------------------------------------

    shortlist = pd.read_csv(
        shortlist_file
    )

    reviewed = pd.read_csv(
        reviewed_file
    )

    required_review_columns = {
        "seller_username",
        "manual_final_include",
    }

    missing = (
        required_review_columns
        - set(reviewed.columns)
    )

    if missing:
        raise ValueError(
            "Reviewed validation file is "
            "missing required columns: "
            f"{sorted(missing)}"
        )

    if reviewed[
        "seller_username"
    ].duplicated().any():
        raise ValueError(
            "Reviewed validation file contains "
            "duplicate seller rows."
        )

    # ----------------------------------------------
    # Prepare human validation
    # ----------------------------------------------

    reviewed[
        "manual_final_include_normalised"
    ] = (
        reviewed[
            "manual_final_include"
        ]
        .apply(
            normalise_bool
        )
    )

    if (
        "manual_contactable"
        in reviewed.columns
    ):
        reviewed[
            "final_reachability"
        ] = (
            reviewed[
                "manual_contactable"
            ]
            .apply(
                normalise_reachability
            )
        )

    else:
        reviewed[
            "final_reachability"
        ] = "not_found"

    manual_columns = [
        "seller_username",
        "shortlisted_cohorts",
        "manual_real_reseller",
        "manual_cohort_match",
        "manual_inventory_active",
        "manual_specialist_identity",
        "manual_contactable",
        "manual_final_include",
        "manual_final_include_normalised",
        "manual_notes",
        "final_reachability",
    ]

    manual_columns = [
        column
        for column in manual_columns
        if column in reviewed.columns
    ]

    reviewed = reviewed[
        manual_columns
    ].copy()

    # ----------------------------------------------
    # Merge human validation back to cohort rows
    # ----------------------------------------------

    merged = shortlist.merge(
        reviewed,
        on="seller_username",
        how="left",
        validate="many_to_one",
    )

    missing_reviews = int(
        merged[
            "manual_final_include_normalised"
        ]
        .isna()
        .sum()
    )

    if missing_reviews:
        raise ValueError(
            f"{missing_reviews} shortlist rows "
            "do not have manual validation."
        )

    # ----------------------------------------------
    # Final seller recommendations
    # ----------------------------------------------

    final_rows = merged[
        merged[
            "manual_final_include_normalised"
        ]
    ].copy()

    # Sorting is descriptive, not an opaque score.
    final_rows = (
        final_rows
        .sort_values(
            by=[
                "shortlist_cohort",
                "cohort_ratio",
                "needs_review_ratio",
                "sampled_listing_count",
            ],
            ascending=[
                True,
                False,
                True,
                False,
            ],
        )
        .reset_index(
            drop=True
        )
    )

    # ----------------------------------------------
    # Cohort summary
    # ----------------------------------------------

    summary = (
        build_cohort_summary(
            shortlist=shortlist,
            final_rows=final_rows,
        )
    )

    # ----------------------------------------------
    # Save
    # ----------------------------------------------

    final_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    final_rows.to_csv(
        final_file,
        index=False,
    )

    summary.to_csv(
        summary_file,
        index=False,
    )

    # ----------------------------------------------
    # Diagnostics
    # ----------------------------------------------

    print("\n------------------------------")
    print("Final seller recommendations")
    print("------------------------------")

    print(
        f"Original shortlist rows: "
        f"{len(shortlist)}"
    )

    print(
        f"Original unique sellers: "
        f"{shortlist['seller_username'].nunique()}"
    )

    print(
        f"Final recommendation rows: "
        f"{len(final_rows)}"
    )

    print(
        f"Final unique sellers: "
        f"{final_rows['seller_username'].nunique()}"
    )

    print(
        "\nFinal reachability:"
    )

    print(
        final_rows[
            "final_reachability"
        ]
        .value_counts()
        .to_string()
    )

    print(
        "\nCohort summary:"
    )

    print(
        summary
        .round(3)
        .to_string(
            index=False
        )
    )

    print_final_cohort(
        final_rows,
        "y2k",
    )

    print_final_cohort(
        final_rows,
        "sports_streetwear",
    )

    print_final_cohort(
        final_rows,
        "sneakers",
    )

    print(
        f"\n✅ Final recommendations saved to:\n"
        f"{final_file}"
    )

    print(
        f"\n✅ Cohort summary saved to:\n"
        f"{summary_file}"
    )


if __name__ == "__main__":
    main()