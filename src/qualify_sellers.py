import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_classified_features.csv"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_qualified.csv"
)


# --------------------------------------------------
# Qualification thresholds
# --------------------------------------------------

EVIDENCE_MODERATE_MIN = 10
EVIDENCE_STRONG_MIN = 25

VINTAGE_MIXED_MIN = 0.30
VINTAGE_HIGH_MIN = 0.60

REVIEW_ELEVATED_THRESHOLD = 0.16


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def resolve_path(path_value):
    path = Path(path_value)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path


def classify_evidence_strength(
    sampled_listing_count,
):
    """
    How much enriched inventory evidence
    do we have for this seller?

    Note:
    50 listings is a sampling cap, not the
    seller's complete inventory size.
    """

    if sampled_listing_count < EVIDENCE_MODERATE_MIN:
        return "limited"

    if sampled_listing_count < EVIDENCE_STRONG_MIN:
        return "moderate"

    return "strong"


def classify_vintage_concentration(
    vintage_relevant_ratio,
):
    """
    Thresholds reflect the observed seller
    distribution:

    median ~32%
    upper quartile ~59%
    """

    if vintage_relevant_ratio < VINTAGE_MIXED_MIN:
        return "low"

    if vintage_relevant_ratio < VINTAGE_HIGH_MIN:
        return "mixed"

    return "high"


def classify_data_confidence(
    needs_review_ratio,
):
    """
    16% roughly corresponds to the observed
    upper quartile of seller review rates.

    Elevated uncertainty is a flag only;
    it does not automatically disqualify
    the seller.
    """

    if (
        needs_review_ratio
        > REVIEW_ELEVATED_THRESHOLD
    ):
        return "elevated_uncertainty"

    return "normal"


def is_qualified_seller(
    evidence_strength,
    vintage_concentration,
):
    """
    Qualification requires:

    1. Enough inventory evidence to assess
       the seller; and

    2. A meaningful concentration of
       vintage-relevant inventory.

    Data uncertainty is kept separately
    rather than used as an automatic
    exclusion rule.
    """

    enough_evidence = (
        evidence_strength
        in {
            "moderate",
            "strong",
        }
    )

    enough_vintage = (
        vintage_concentration
        in {
            "mixed",
            "high",
        }
    )

    return (
        enough_evidence
        and enough_vintage
    )


def qualification_reason(row):
    if row["evidence_strength"] == "limited":
        return (
            "Insufficient sampled inventory "
            "to assess seller reliably."
        )

    if row["vintage_concentration"] == "low":
        return (
            "Sufficient inventory evidence, "
            "but vintage concentration is low."
        )

    if (
        row["data_confidence"]
        == "elevated_uncertainty"
    ):
        return (
            "Qualified on inventory evidence "
            "and vintage concentration; "
            "manual validation recommended "
            "if prioritised."
        )

    return (
        "Qualified on inventory evidence "
        "and vintage concentration."
    )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default=str(
            DEFAULT_INPUT
        ),
        help=(
            "Seller feature table."
        ),
    )

    parser.add_argument(
        "--output",
        default=str(
            DEFAULT_OUTPUT
        ),
        help=(
            "Qualified seller output."
        ),
    )

    args = parser.parse_args()

    input_file = resolve_path(
        args.input
    )

    output_file = resolve_path(
        args.output
    )

    # ----------------------------------------------
    # Load
    # ----------------------------------------------

    df = pd.read_csv(
        input_file
    )

    required = {
        "seller_username",
        "sampled_listing_count",
        "vintage_relevant_ratio",
        "needs_review_ratio",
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

    if df["seller_username"].duplicated().any():
        raise ValueError(
            "Duplicate seller rows found."
        )

    # ----------------------------------------------
    # Qualification dimensions
    # ----------------------------------------------

    df["evidence_strength"] = (
        df[
            "sampled_listing_count"
        ]
        .apply(
            classify_evidence_strength
        )
    )

    df[
        "vintage_concentration"
    ] = (
        df[
            "vintage_relevant_ratio"
        ]
        .apply(
            classify_vintage_concentration
        )
    )

    df["data_confidence"] = (
        df[
            "needs_review_ratio"
        ]
        .apply(
            classify_data_confidence
        )
    )

    # ----------------------------------------------
    # Qualification
    # ----------------------------------------------

    df["qualified_seller"] = (
        df.apply(
            lambda row:
                is_qualified_seller(
                    evidence_strength=(
                        row[
                            "evidence_strength"
                        ]
                    ),
                    vintage_concentration=(
                        row[
                            "vintage_concentration"
                        ]
                    ),
                ),
            axis=1,
        )
    )

    df["qualification_reason"] = (
        df.apply(
            qualification_reason,
            axis=1,
        )
    )

    # Manual validation is useful only when
    # the seller is commercially interesting
    # AND uncertainty is elevated.
    df[
        "manual_validation_recommended"
    ] = (
        df["qualified_seller"]
        & (
            df["data_confidence"]
            == "elevated_uncertainty"
        )
    )

    # ----------------------------------------------
    # Sort for readability only.
    #
    # This is NOT a commercial ranking.
    # ----------------------------------------------

    df = (
        df
        .sort_values(
            by=[
                "qualified_seller",
                "sampled_listing_count",
                "vintage_relevant_ratio",
            ],
            ascending=[
                False,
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

    df.to_csv(
        output_file,
        index=False,
    )

    # ----------------------------------------------
    # Summary
    # ----------------------------------------------

    total = len(df)

    qualified_count = int(
        df["qualified_seller"].sum()
    )

    validation_count = int(
        df[
            "manual_validation_recommended"
        ].sum()
    )

    print("\n------------------------------")
    print("Seller qualification")
    print("------------------------------")

    print(
        f"Total sellers: {total}"
    )

    print(
        "\nEvidence strength:"
    )

    print(
        df[
            "evidence_strength"
        ]
        .value_counts()
        .reindex(
            [
                "limited",
                "moderate",
                "strong",
            ],
            fill_value=0,
        )
        .to_string()
    )

    print(
        "\nVintage concentration:"
    )

    print(
        df[
            "vintage_concentration"
        ]
        .value_counts()
        .reindex(
            [
                "low",
                "mixed",
                "high",
            ],
            fill_value=0,
        )
        .to_string()
    )

    print(
        "\nData confidence:"
    )

    print(
        df[
            "data_confidence"
        ]
        .value_counts()
        .reindex(
            [
                "normal",
                "elevated_uncertainty",
            ],
            fill_value=0,
        )
        .to_string()
    )

    print(
        f"\nQualified sellers: "
        f"{qualified_count} "
        f"({qualified_count / total:.1%})"
    )

    print(
        "Qualified sellers requiring "
        "manual validation: "
        f"{validation_count}"
    )

    # ----------------------------------------------
    # Qualification matrix
    # ----------------------------------------------

    print(
        "\nEvidence × vintage concentration:"
    )

    matrix = pd.crosstab(
        df["evidence_strength"],
        df["vintage_concentration"],
    )

    matrix = matrix.reindex(
        index=[
            "limited",
            "moderate",
            "strong",
        ],
        columns=[
            "low",
            "mixed",
            "high",
        ],
        fill_value=0,
    )

    print(
        matrix.to_string()
    )

    # ----------------------------------------------
    # Diagnostic qualified examples
    # ----------------------------------------------

    print(
        "\nQualified seller examples "
        "(diagnostic only, NOT ranking):"
    )

    columns = [
        "seller_username",
        "sampled_listing_count",
        "vintage_relevant_ratio",
        "needs_review_ratio",
        "evidence_strength",
        "vintage_concentration",
        "data_confidence",
        "y2k_ratio",
        "sports_streetwear_ratio",
        "sneaker_ratio",
        "ebay_category_breadth",
    ]

    columns = [
        column
        for column in columns
        if column in df.columns
    ]

    examples = (
        df[
            df["qualified_seller"]
        ][columns]
        .head(15)
    )

    print(
        examples.to_string(
            index=False
        )
    )

    print(
        f"\n✅ Saved to:\n"
        f"{output_file}"
    )


if __name__ == "__main__":
    main()