import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    parser = argparse.ArgumentParser(
        description="Analyse manually audited query experiment results."
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Input audit CSV path relative to project root",
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Output performance CSV path relative to project root",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    input_file = PROJECT_ROOT / args.input
    output_file = PROJECT_ROOT / args.output

    df = pd.read_csv(input_file)

    required_columns = {
        "query_id",
        "cohort",
        "query_type",
        "search_query",
        "item_id",
        "seller_username",
        "discovery_relevance",
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    performance = (
        df.groupby(
            [
                "query_id",
                "cohort",
                "query_type",
                "search_query",
            ]
        )
        .agg(
            search_hits=("item_id", "size"),
            unique_listings=("item_id", "nunique"),
            unique_sellers=("seller_username", "nunique"),

            relevant=(
                "discovery_relevance",
                lambda x: (x == "RELEVANT").sum(),
            ),
            borderline=(
                "discovery_relevance",
                lambda x: (x == "BORDERLINE").sum(),
            ),
            noise=(
                "discovery_relevance",
                lambda x: (x == "NOISE").sum(),
            ),
        )
        .reset_index()
    )

    performance["relevant_rate"] = (
        performance["relevant"]
        / performance["search_hits"]
        * 100
    ).round(1)

    performance["usable_rate"] = (
        (
            performance["relevant"]
            + performance["borderline"]
        )
        / performance["search_hits"]
        * 100
    ).round(1)

    performance["seller_yield"] = (
        performance["unique_sellers"]
        / performance["search_hits"]
        * 100
    ).round(1)

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    performance.to_csv(
        output_file,
        index=False,
    )

    print("\nQUERY PERFORMANCE\n")

    print(
        performance[
            [
                "query_id",
                "search_query",
                "relevant",
                "borderline",
                "noise",
                "relevant_rate",
                "unique_sellers",
                "seller_yield",
            ]
        ].to_string(index=False)
    )

    print(f"\n✅ Saved to:\n{output_file}")


if __name__ == "__main__":
    main()