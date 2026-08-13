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

DEFAULT_QUALIFIED_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sellers_qualified.csv"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "seller_opportunity_profiles.csv"
)


# --------------------------------------------------
# Thresholds
# --------------------------------------------------

COHORT_LIGHT = 0.10
COHORT_MODERATE = 0.25
COHORT_STRONG = 0.50


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def resolve_path(path_value):
    path = Path(path_value)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path


def cohort_strength(value):
    if value >= COHORT_STRONG:
        return "strong"

    if value >= COHORT_MODERATE:
        return "moderate"

    if value >= COHORT_LIGHT:
        return "light"

    return "none"


def dominant_cohort(row):
    values = {
        "y2k": row["y2k_ratio"],
        "sports_streetwear":
            row["sports_streetwear_ratio"],
        "sneakers":
            row["sneaker_ratio"],
    }

    cohort = max(
        values,
        key=values.get,
    )

    value = values[cohort]

    if value < COHORT_LIGHT:
        return "general_vintage"

    return cohort


def dominant_cohort_ratio(row):
    return max(
        row["y2k_ratio"],
        row["sports_streetwear_ratio"],
        row["sneaker_ratio"],
    )


# --------------------------------------------------
# Assortment profile
# --------------------------------------------------

def classify_assortment(
    breadth,
    q25,
    q75,
):
    """
    Relative profile based on the qualified
    seller distribution.

    This avoids pretending there is a universal
    'correct' number of categories.
    """

    if breadth <= q25:
        return "focused"

    if breadth >= q75:
        return "broad"

    return "varied"


# --------------------------------------------------
# Live commerce fit
# --------------------------------------------------

def classify_live_commerce_fit(row):
    """
    Heuristic fit, NOT observed seller intent.

    Stronger fit when:
    - inventory evidence is strong
    - vintage relevance is meaningful
    - inventory has a coherent cohort/theme

    A coherent assortment can make a seller
    easier to merchandise in themed live drops.
    """

    cohort_ratio = (
        row["dominant_cohort_ratio"]
    )

    if (
        row["evidence_strength"] == "strong"
        and row["vintage_relevant_ratio"] >= 0.60
        and cohort_ratio >= 0.40
    ):
        return "high"

    if (
        row["evidence_strength"]
        in {
            "moderate",
            "strong",
        }
        and row["vintage_relevant_ratio"] >= 0.30
        and cohort_ratio >= 0.20
    ):
        return "medium"

    return "low"


# --------------------------------------------------
# Inventory sourcing fit
# --------------------------------------------------

def classify_inventory_sourcing_fit(row):
    """
    Indicates relevance of an inventory-sourcing
    proposition based on observable resale depth.

    It does NOT claim the seller currently needs
    more inventory.
    """

    if (
        row["evidence_strength"] == "strong"
        and row["vintage_concentration"] == "high"
    ):
        return "high"

    if (
        row["evidence_strength"]
        in {
            "moderate",
            "strong",
        }
        and row["vintage_concentration"]
        in {
            "mixed",
            "high",
        }
    ):
        return "medium"

    return "low"


# --------------------------------------------------
# Opportunity priority
# --------------------------------------------------

def classify_priority(row):
    """
    Simple qualitative priority tier.

    No numerical scoring is used.
    """

    high_opportunity = (
        row["live_commerce_fit"] == "high"
        or row["inventory_sourcing_fit"]
        == "high"
    )

    if (
        high_opportunity
        and row["data_confidence"] == "normal"
        and row["evidence_strength"] == "strong"
    ):
        return "A"

    if high_opportunity:
        return "B"

    if (
        row["live_commerce_fit"] == "medium"
        or row["inventory_sourcing_fit"]
        == "medium"
    ):
        return "B"

    return "C"


# --------------------------------------------------
# GTM angle
# --------------------------------------------------

def build_gtm_angle(row):
    cohort = row["dominant_cohort"]

    cohort_labels = {
        "y2k":
            "Y2K womenswear",
        "sports_streetwear":
            "vintage sports/streetwear",
        "sneakers":
            "sneakers",
        "general_vintage":
            "general vintage",
    }

    label = cohort_labels[
        cohort
    ]

    live = (
        row["live_commerce_fit"]
        == "high"
    )

    sourcing = (
        row["inventory_sourcing_fit"]
        == "high"
    )

    if live and sourcing:
        return (
            f"{label}: test a themed live/drop "
            f"proposition alongside inventory "
            f"sourcing support."
        )

    if live:
        return (
            f"{label}: lead with a themed "
            f"live/drop commerce proposition."
        )

    if sourcing:
        return (
            f"{label}: lead with inventory "
            f"sourcing and supply expansion."
        )

    return (
        f"{label}: general seller acquisition "
        f"and proposition discovery."
    )


# --------------------------------------------------
# Cohort funnel diagnostics
# --------------------------------------------------

def print_cohort_funnel(
    all_sellers,
    qualified,
):
    print(
        "\n------------------------------"
    )
    print("Cohort funnel diagnostic")
    print("------------------------------")

    cohorts = {
        "Y2K":
            "y2k_ratio",
        "Sports / Streetwear":
            "sports_streetwear_ratio",
        "Sneakers":
            "sneaker_ratio",
    }

    for label, column in cohorts.items():
        all_present = int(
            (
                all_sellers[column]
                > 0
            ).sum()
        )

        all_moderate = int(
            (
                all_sellers[column]
                >= COHORT_MODERATE
            ).sum()
        )

        qualified_present = int(
            (
                qualified[column]
                > 0
            ).sum()
        )

        qualified_moderate = int(
            (
                qualified[column]
                >= COHORT_MODERATE
            ).sum()
        )

        print(
            f"\n{label}"
        )

        print(
            f"  Any signal:"
            f" {all_present} / "
            f"{len(all_sellers)}"
            f" → {qualified_present} / "
            f"{len(qualified)} qualified"
        )

        print(
            f"  ≥25% inventory concentration:"
            f" {all_moderate} / "
            f"{len(all_sellers)}"
            f" → {qualified_moderate} / "
            f"{len(qualified)} qualified"
        )


# --------------------------------------------------
# Top cohort sellers
# --------------------------------------------------

def print_top_cohort_sellers(
    df,
    column,
    label,
):
    columns = [
        "seller_username",
        "sampled_listing_count",
        "vintage_relevant_ratio",
        column,
        "needs_review_ratio",
        "ebay_category_breadth",
    ]

    print(
        f"\nTop {label} sellers "
        f"(diagnostic, not final ranking):"
    )

    top = (
        df[
            columns
        ]
        .sort_values(
            by=[
                column,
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
        top.to_string(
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
        "--qualified-input",
        default=str(
            DEFAULT_QUALIFIED_INPUT
        ),
    )

    parser.add_argument(
        "--output",
        default=str(
            DEFAULT_OUTPUT
        ),
    )

    args = parser.parse_args()

    all_file = resolve_path(
        args.all_input
    )

    qualified_file = resolve_path(
        args.qualified_input
    )

    output_file = resolve_path(
        args.output
    )

    all_sellers = pd.read_csv(
        all_file
    )

    df = pd.read_csv(
        qualified_file
    )

    # ----------------------------------------------
    # Qualified sellers only
    # ----------------------------------------------

    df = df[
        df["qualified_seller"]
        .astype(str)
        .str.lower()
        .isin(
            [
                "true",
                "1",
            ]
        )
    ].copy()

    print("\n------------------------------")
    print("Seller opportunity profiling")
    print("------------------------------")

    print(
        f"All enriched sellers: "
        f"{len(all_sellers)}"
    )

    print(
        f"Qualified sellers: "
        f"{len(df)}"
    )

    # ----------------------------------------------
    # Cohort profile
    # ----------------------------------------------

    df["y2k_strength"] = (
        df["y2k_ratio"]
        .apply(
            cohort_strength
        )
    )

    df[
        "sports_streetwear_strength"
    ] = (
        df[
            "sports_streetwear_ratio"
        ]
        .apply(
            cohort_strength
        )
    )

    df["sneaker_strength"] = (
        df["sneaker_ratio"]
        .apply(
            cohort_strength
        )
    )

    df["dominant_cohort"] = (
        df.apply(
            dominant_cohort,
            axis=1,
        )
    )

    df[
        "dominant_cohort_ratio"
    ] = (
        df.apply(
            dominant_cohort_ratio,
            axis=1,
        )
    )

    # ----------------------------------------------
    # Assortment profile
    # ----------------------------------------------

    q25 = (
        df[
            "ebay_category_breadth"
        ]
        .quantile(0.25)
    )

    q75 = (
        df[
            "ebay_category_breadth"
        ]
        .quantile(0.75)
    )

    df["assortment_profile"] = (
        df[
            "ebay_category_breadth"
        ]
        .apply(
            lambda value:
                classify_assortment(
                    breadth=value,
                    q25=q25,
                    q75=q75,
                )
        )
    )

    # ----------------------------------------------
    # Opportunity fits
    # ----------------------------------------------

    df["live_commerce_fit"] = (
        df.apply(
            classify_live_commerce_fit,
            axis=1,
        )
    )

    df[
        "inventory_sourcing_fit"
    ] = (
        df.apply(
            classify_inventory_sourcing_fit,
            axis=1,
        )
    )

    df["opportunity_priority"] = (
        df.apply(
            classify_priority,
            axis=1,
        )
    )

    df["recommended_gtm_angle"] = (
        df.apply(
            build_gtm_angle,
            axis=1,
        )
    )

    # ----------------------------------------------
    # Sort
    # ----------------------------------------------

    priority_order = {
        "A": 1,
        "B": 2,
        "C": 3,
    }

    df["_priority_order"] = (
        df[
            "opportunity_priority"
        ]
        .map(
            priority_order
        )
    )

    df = (
        df
        .sort_values(
            by=[
                "_priority_order",
                "dominant_cohort_ratio",
                "vintage_relevant_ratio",
                "sampled_listing_count",
            ],
            ascending=[
                True,
                False,
                False,
                False,
            ],
        )
        .drop(
            columns=[
                "_priority_order",
            ]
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
    # Diagnostics
    # ----------------------------------------------

    print_cohort_funnel(
        all_sellers=all_sellers,
        qualified=df,
    )

    print(
        "\nDominant cohort:"
    )

    print(
        df[
            "dominant_cohort"
        ]
        .value_counts()
        .to_string()
    )

    print(
        "\nLive commerce fit:"
    )

    print(
        df[
            "live_commerce_fit"
        ]
        .value_counts()
        .to_string()
    )

    print(
        "\nInventory sourcing fit:"
    )

    print(
        df[
            "inventory_sourcing_fit"
        ]
        .value_counts()
        .to_string()
    )

    print(
        "\nOpportunity priority:"
    )

    print(
        df[
            "opportunity_priority"
        ]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print_top_cohort_sellers(
        df=df,
        column="y2k_ratio",
        label="Y2K",
    )

    print_top_cohort_sellers(
        df=df,
        column=(
            "sports_streetwear_ratio"
        ),
        label="Sports / Streetwear",
    )

    print_top_cohort_sellers(
        df=df,
        column="sneaker_ratio",
        label="Sneaker",
    )

    print(
        f"\n✅ Saved to:\n"
        f"{output_file}"
    )


if __name__ == "__main__":
    main()