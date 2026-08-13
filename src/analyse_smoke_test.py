from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "manual_review"
    / "smoke_test_audit.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "smoke_test_query_performance.csv"
)


def main():
    df = pd.read_csv(INPUT_FILE)

    # -------------------------------
    # Query-level counts
    # -------------------------------

    counts = (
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

    # -------------------------------
    # Performance metrics
    # -------------------------------

    counts["relevant_rate"] = (
        counts["relevant"]
        / counts["search_hits"]
    )

    counts["usable_rate"] = (
        (
            counts["relevant"]
            + counts["borderline"]
        )
        / counts["search_hits"]
    )

    counts["seller_yield"] = (
        counts["unique_sellers"]
        / counts["search_hits"]
    )

    # Convert to %
    counts["relevant_rate"] = (
        counts["relevant_rate"] * 100
    ).round(1)

    counts["usable_rate"] = (
        counts["usable_rate"] * 100
    ).round(1)

    counts["seller_yield"] = (
        counts["seller_yield"] * 100
    ).round(1)

    # -------------------------------
    # Save
    # -------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    counts.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print("\nQUERY PERFORMANCE\n")

    print(
        counts[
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

    print(
        f"\n✅ Saved to:\n{OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()