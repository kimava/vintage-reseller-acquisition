from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "seller_inventory_enriched_20260813.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "manual_review"
    / "classification_pilot.csv"
)

RANDOM_SAMPLE_SIZE = 80
EDGE_SAMPLE_SIZE = 20
RANDOM_SEED = 42


EDGE_PATTERN = (
    r"\by2k\b|"
    r"\bretro\b|"
    r"\bvintage inspired\b|"
    r"\bvintage style\b|"
    r"\b90s\b|"
    r"\b00s\b|"
    r"\b2000s\b|"
    r"\barchive\b|"
    r"\bdeadstock\b|"
    r"\bnos\b"
)


def main():
    df = pd.read_csv(INPUT_FILE)

    required = {
        "item_id",
        "enrichment_seller_username",
        "title",
        "short_description",
        "category_path",
        "condition",
        "price",
        "currency",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    # ----------------------------------------------
    # Edge-case pool
    # ----------------------------------------------

    title = (
        df["title"]
        .fillna("")
        .astype(str)
    )

    condition = (
        df["condition"]
        .fillna("")
        .astype(str)
        .str.lower()
    )

    edge_mask = (
        title.str.contains(
            EDGE_PATTERN,
            case=False,
            regex=True,
        )
        |
        condition.str.contains(
            "new with tags",
            case=False,
            regex=False,
        )
    )

    edge_pool = df[
        edge_mask
    ].copy()

    edge_sample = edge_pool.sample(
        n=min(
            EDGE_SAMPLE_SIZE,
            len(edge_pool),
        ),
        random_state=RANDOM_SEED,
    )

    edge_sample["sample_type"] = "edge_case"

    # ----------------------------------------------
    # Random sample from remaining listings
    # ----------------------------------------------

    remaining = df[
        ~df["item_id"].isin(
            edge_sample["item_id"]
        )
    ].copy()

    random_sample = remaining.sample(
        n=min(
            RANDOM_SAMPLE_SIZE,
            len(remaining),
        ),
        random_state=RANDOM_SEED,
    )

    random_sample["sample_type"] = "random"

    # ----------------------------------------------
    # Combine
    # ----------------------------------------------

    pilot = pd.concat(
        [
            random_sample,
            edge_sample,
        ],
        ignore_index=True,
    )

    pilot = pilot.sample(
        frac=1,
        random_state=RANDOM_SEED,
    ).reset_index(drop=True)

    pilot.insert(
        0,
        "pilot_id",
        range(1, len(pilot) + 1),
    )

    # ----------------------------------------------
    # Human-review columns
    # ----------------------------------------------

    pilot["human_vintage_relevance"] = ""
    pilot["human_vintage_signal"] = ""
    pilot["human_era"] = ""
    pilot["human_product_type"] = ""
    pilot["human_brand"] = ""
    pilot["human_cohort_y2k"] = ""
    pilot["human_cohort_sports_streetwear"] = ""
    pilot["human_cohort_sneakers"] = ""
    pilot["human_review_note"] = ""

    # Keep only useful review columns.
    columns = [
        "pilot_id",
        "sample_type",
        "item_id",
        "enrichment_seller_username",
        "title",
        "short_description",
        "category_path",
        "condition",
        "price",
        "currency",
        "human_vintage_relevance",
        "human_vintage_signal",
        "human_era",
        "human_product_type",
        "human_brand",
        "human_cohort_y2k",
        "human_cohort_sports_streetwear",
        "human_cohort_sneakers",
        "human_review_note",
    ]

    pilot = pilot[columns]

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    pilot.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print("\n------------------------------")
    print("Classification pilot created")
    print("------------------------------")

    print(
        f"Total pilot listings: {len(pilot)}"
    )

    print(
        "\nSample types:"
    )

    print(
        pilot["sample_type"]
        .value_counts()
        .to_string()
    )

    print(
        f"\nUnique sellers: "
        f"{pilot['enrichment_seller_username'].nunique()}"
    )

    print(
        "\nCondition distribution:"
    )

    print(
        pilot["condition"]
        .value_counts()
        .head(10)
        .to_string()
    )

    print(
        f"\n✅ Saved to:\n{OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()