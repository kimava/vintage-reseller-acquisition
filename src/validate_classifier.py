from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "classification_pilot_rules.csv"
)


FIELDS = [
    ("vintage_relevance", False),
    ("vintage_signal", False),
    ("era", False),
    ("product_type", False),
    ("brand", False),
    ("cohort_y2k", True),
    ("cohort_sports_streetwear", True),
    ("cohort_sneakers", True),
]


def normalise_text(value):
    if pd.isna(value):
        return ""

    return str(value).strip().lower()


def normalise_bool(value):
    value = normalise_text(value)

    if value in {
        "true",
        "1",
        "yes",
        "y",
    }:
        return "true"

    if value in {
        "false",
        "0",
        "no",
        "n",
    }:
        return "false"

    return value


def main():
    df = pd.read_csv(INPUT_FILE)

    # Only rows manually labelled by human.
    labelled = df[
        df["human_vintage_relevance"]
        .fillna("")
        .astype(str)
        .str.strip()
        != ""
    ].copy()

    print("\n------------------------------")
    print("Classifier validation")
    print("------------------------------")

    print(
        f"Human-labelled rows: {len(labelled)}"
    )

    results = []

    for field, is_boolean in FIELDS:
        human_col = f"human_{field}"
        rule_col = f"rule_{field}"

        if (
            human_col not in labelled.columns
            or rule_col not in labelled.columns
        ):
            continue

        normaliser = (
            normalise_bool
            if is_boolean
            else normalise_text
        )

        human = labelled[
            human_col
        ].apply(normaliser)

        rule = labelled[
            rule_col
        ].apply(normaliser)

        valid = human != ""

        matches = (
            human[valid]
            == rule[valid]
        )

        total = int(valid.sum())
        correct = int(matches.sum())

        accuracy = (
            correct / total * 100
            if total
            else 0
        )

        results.append({
            "field": field,
            "correct": correct,
            "total": total,
            "accuracy_pct": round(
                accuracy,
                1,
            ),
        })

    results_df = pd.DataFrame(
        results
    )

    print("\nField accuracy:\n")

    print(
        results_df.to_string(
            index=False
        )
    )

    # ----------------------------------------------
    # Vintage relevance disagreements
    # ----------------------------------------------

    human_relevance = labelled[
        "human_vintage_relevance"
    ].apply(normalise_text)

    rule_relevance = labelled[
        "rule_vintage_relevance"
    ].apply(normalise_text)

    disagreement = (
        human_relevance
        != rule_relevance
    )

    disagreement_count = int(
        disagreement.sum()
    )

    print(
        "\n------------------------------"
    )
    print("Vintage relevance disagreements")
    print("------------------------------")

    print(
        f"Disagreements: "
        f"{disagreement_count}"
    )

    if disagreement_count > 0:
        columns = [
            "pilot_id",
            "sample_type",
            "title",
            "condition",
            "human_vintage_relevance",
            "rule_vintage_relevance",
            "human_vintage_signal",
            "rule_vintage_signal",
            "human_era",
            "rule_era",
            "rule_classification_reason",
            "needs_review",
        ]

        columns = [
            column
            for column in columns
            if column in labelled.columns
        ]

        print(
            "\n"
            + labelled.loc[
                disagreement,
                columns,
            ]
            .to_string(
                index=False
            )
        )

    # ----------------------------------------------
    # Review flag performance
    # ----------------------------------------------

    if "needs_review" in labelled.columns:
        review = (
            labelled["needs_review"]
            .astype(str)
            .str.lower()
            .isin(["true", "1"])
        )

        disagreement_reviewed = (
            disagreement
            & review
        ).sum()

        print(
            "\n------------------------------"
        )
        print("Manual review flag")
        print("------------------------------")

        print(
            f"Gold-set rows flagged for review: "
            f"{int(review.sum())}"
        )

        if disagreement_count:
            coverage = (
                disagreement_reviewed
                / disagreement_count
                * 100
            )

            print(
                "Vintage relevance errors "
                "already flagged for review: "
                f"{int(disagreement_reviewed)} "
                f"of {disagreement_count} "
                f"({coverage:.1f}%)"
            )

    # ----------------------------------------------
    # Confusion matrix
    # ----------------------------------------------

    print(
        "\nVintage relevance confusion matrix:\n"
    )

    confusion = pd.crosstab(
        human_relevance,
        rule_relevance,
        rownames=["human"],
        colnames=["rule"],
    )

    print(
        confusion.to_string()
    )


if __name__ == "__main__":
    main()