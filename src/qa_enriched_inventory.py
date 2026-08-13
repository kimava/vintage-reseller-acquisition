import argparse
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INVENTORY_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "seller_inventory_enriched_20260813.csv"
)

DEFAULT_STATUS_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "seller_inventory_enrichment_status_20260813.csv"
)

DEFAULT_CANDIDATE_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "enrichment_candidates.csv"
)

DEFAULT_SELLER_SUMMARY_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "enriched_inventory_qa_seller_summary.csv"
)


# --------------------------------------------------
# Arguments
# --------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Run non-destructive QA checks on "
            "seller inventory enrichment data."
        )
    )

    parser.add_argument(
        "--input",
        default=str(
            DEFAULT_INVENTORY_FILE.relative_to(
                PROJECT_ROOT
            )
        ),
        help="Enriched inventory CSV path.",
    )

    parser.add_argument(
        "--status",
        default=str(
            DEFAULT_STATUS_FILE.relative_to(
                PROJECT_ROOT
            )
        ),
        help="Seller enrichment status CSV path.",
    )

    parser.add_argument(
        "--candidates",
        default=str(
            DEFAULT_CANDIDATE_FILE.relative_to(
                PROJECT_ROOT
            )
        ),
        help="Original enrichment candidate CSV path.",
    )

    parser.add_argument(
        "--output",
        default=str(
            DEFAULT_SELLER_SUMMARY_FILE.relative_to(
                PROJECT_ROOT
            )
        ),
        help=(
            "Seller-level QA summary output CSV."
        ),
    )

    parser.add_argument(
        "--sample-size",
        type=int,
        default=10,
        help=(
            "Number of random listings to print "
            "for manual inspection. Default: 10."
        ),
    )

    return parser.parse_args()


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def resolve_path(path_string):
    path = Path(path_string)

    if path.is_absolute():
        return path

    return PROJECT_ROOT / path


def print_section(title):
    print("\n------------------------------")
    print(title)
    print("------------------------------")


def require_file(path, label):
    if not path.exists():
        raise FileNotFoundError(
            f"{label} not found:\n{path}"
        )


def normalise_username(series):
    return (
        series
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )


def percent(
    numerator,
    denominator,
):
    if denominator == 0:
        return 0.0

    return (
        numerator
        / denominator
        * 100
    )


# --------------------------------------------------
# Load data
# --------------------------------------------------

def load_data(
    inventory_file,
    status_file,
    candidate_file,
):
    require_file(
        inventory_file,
        "Inventory file",
    )

    require_file(
        status_file,
        "Status file",
    )

    require_file(
        candidate_file,
        "Candidate file",
    )

    inventory = pd.read_csv(
        inventory_file
    )

    status = pd.read_csv(
        status_file
    )

    candidates = pd.read_csv(
        candidate_file
    )

    return (
        inventory,
        status,
        candidates,
    )


# --------------------------------------------------
# Validate expected columns
# --------------------------------------------------

def validate_columns(
    inventory,
    status,
    candidates,
):
    inventory_required = {
        "enrichment_seller_username",
        "returned_seller_username",
        "inventory_rank",
        "item_id",
        "title",
        "price",
        "category_path",
        "inventory_sample_capped",
    }

    status_required = {
        "seller_username",
        "status",
        "listings_collected",
        "sample_capped",
    }

    candidate_required = {
        "seller_username",
    }

    inventory_missing = (
        inventory_required
        - set(inventory.columns)
    )

    status_missing = (
        status_required
        - set(status.columns)
    )

    candidate_missing = (
        candidate_required
        - set(candidates.columns)
    )

    if inventory_missing:
        raise ValueError(
            "Inventory file missing columns: "
            f"{sorted(inventory_missing)}"
        )

    if status_missing:
        raise ValueError(
            "Status file missing columns: "
            f"{sorted(status_missing)}"
        )

    if candidate_missing:
        raise ValueError(
            "Candidate file missing columns: "
            f"{sorted(candidate_missing)}"
        )


# --------------------------------------------------
# Dataset-level QA
# --------------------------------------------------

def dataset_summary(
    inventory,
    status,
    candidates,
):
    print_section(
        "1. Dataset reconciliation"
    )

    total_candidates = (
        candidates[
            "seller_username"
        ].nunique()
    )

    status_unique_sellers = (
        status[
            "seller_username"
        ].nunique()
    )

    inventory_unique_sellers = (
        inventory[
            "enrichment_seller_username"
        ].nunique()
    )

    print(
        f"Candidate sellers: "
        f"{total_candidates}"
    )

    print(
        f"Status sellers: "
        f"{status_unique_sellers}"
    )

    print(
        f"Inventory sellers: "
        f"{inventory_unique_sellers}"
    )

    print(
        f"Inventory rows: "
        f"{len(inventory)}"
    )

    print(
        "\nStatus distribution:"
    )

    print(
        status[
            "status"
        ]
        .value_counts(
            dropna=False
        )
        .to_string()
    )

    duplicate_status_sellers = (
        status.duplicated(
            subset=[
                "seller_username"
            ],
            keep=False,
        )
    )

    duplicate_status_count = (
        status.loc[
            duplicate_status_sellers,
            "seller_username",
        ]
        .nunique()
    )

    print(
        f"\nSellers with duplicate "
        f"status rows: "
        f"{duplicate_status_count}"
    )

    candidate_set = set(
        normalise_username(
            candidates[
                "seller_username"
            ]
        )
    )

    status_set = set(
        normalise_username(
            status[
                "seller_username"
            ]
        )
    )

    missing_status = (
        candidate_set
        - status_set
    )

    unexpected_status = (
        status_set
        - candidate_set
    )

    print(
        f"Candidates missing status: "
        f"{len(missing_status)}"
    )

    print(
        f"Unexpected sellers in status: "
        f"{len(unexpected_status)}"
    )


# --------------------------------------------------
# Seller identity QA
# --------------------------------------------------

def seller_identity_checks(
    inventory,
):
    print_section(
        "2. Seller identity checks"
    )

    requested = normalise_username(
        inventory[
            "enrichment_seller_username"
        ]
    )

    returned = normalise_username(
        inventory[
            "returned_seller_username"
        ]
    )

    returned_missing = (
        returned == ""
    )

    mismatch = (
        (requested != returned)
        & ~returned_missing
    )

    missing_count = int(
        returned_missing.sum()
    )

    mismatch_count = int(
        mismatch.sum()
    )

    print(
        f"Rows with missing returned "
        f"seller username: "
        f"{missing_count}"
    )

    print(
        f"Rows where requested seller "
        f"!= returned seller: "
        f"{mismatch_count}"
    )

    if mismatch_count > 0:
        print(
            "\n⚠️ Seller mismatches:"
        )

        columns = [
            "enrichment_seller_username",
            "returned_seller_username",
            "item_id",
            "title",
        ]

        print(
            inventory.loc[
                mismatch,
                columns,
            ]
            .head(20)
            .to_string(
                index=False
            )
        )


# --------------------------------------------------
# Duplicate listing QA
# --------------------------------------------------

def duplicate_checks(
    inventory,
):
    print_section(
        "3. Duplicate listing checks"
    )

    duplicate_item_rows = (
        inventory.duplicated(
            subset=[
                "item_id"
            ],
            keep=False,
        )
    )

    duplicate_seller_item_rows = (
        inventory.duplicated(
            subset=[
                "enrichment_seller_username",
                "item_id",
            ],
            keep=False,
        )
    )

    duplicate_item_ids = (
        inventory.loc[
            duplicate_item_rows,
            "item_id",
        ]
        .nunique()
    )

    duplicate_seller_items = (
        inventory.loc[
            duplicate_seller_item_rows,
            [
                "enrichment_seller_username",
                "item_id",
            ],
        ]
        .drop_duplicates()
        .shape[0]
    )

    print(
        f"Unique item IDs: "
        f"{inventory['item_id'].nunique()}"
    )

    print(
        f"Item IDs appearing more than once: "
        f"{duplicate_item_ids}"
    )

    print(
        f"Seller-item pairs appearing "
        f"more than once: "
        f"{duplicate_seller_items}"
    )

    if duplicate_seller_items > 0:
        print(
            "\n⚠️ Duplicate seller-item "
            "examples:"
        )

        columns = [
            "enrichment_seller_username",
            "item_id",
            "inventory_rank",
            "title",
        ]

        print(
            inventory.loc[
                duplicate_seller_item_rows,
                columns,
            ]
            .sort_values(
                [
                    "enrichment_seller_username",
                    "item_id",
                ]
            )
            .head(20)
            .to_string(
                index=False
            )
        )


# --------------------------------------------------
# Missing-data QA
# --------------------------------------------------

def missing_data_checks(
    inventory,
):
    print_section(
        "4. Missing data"
    )

    fields = [
        "item_id",
        "title",
        "short_description",
        "price",
        "currency",
        "condition",
        "category_path",
        "item_url",
        "returned_seller_username",
    ]

    rows = []

    for column in fields:
        if column not in inventory.columns:
            continue

        missing = (
            inventory[column].isna()
            |
            (
                inventory[column]
                .astype(str)
                .str.strip()
                == ""
            )
        )

        missing_count = int(
            missing.sum()
        )

        rows.append({
            "field":
                column,

            "missing_rows":
                missing_count,

            "missing_pct":
                round(
                    percent(
                        missing_count,
                        len(inventory),
                    ),
                    2,
                ),
        })

    missing_summary = pd.DataFrame(
        rows
    )

    print(
        missing_summary.to_string(
            index=False
        )
    )


# --------------------------------------------------
# Seller inventory distribution
# --------------------------------------------------

def seller_inventory_summary(
    inventory,
):
    print_section(
        "5. Seller inventory distribution"
    )

    seller_counts = (
        inventory
        .groupby(
            "enrichment_seller_username"
        )
        .agg(
            sampled_listing_count=(
                "item_id",
                "nunique",
            ),

            raw_row_count=(
                "item_id",
                "size",
            ),

            sample_capped=(
                "inventory_sample_capped",
                "max",
            ),
        )
        .reset_index()
    )

    print(
        seller_counts[
            "sampled_listing_count"
        ]
        .describe()
        .round(2)
        .to_string()
    )

    print(
        "\nSeller sample-size distribution:"
    )

    bins = pd.cut(
        seller_counts[
            "sampled_listing_count"
        ],
        bins=[
            0,
            1,
            4,
            9,
            24,
            49,
            float("inf"),
        ],
        labels=[
            "1",
            "2-4",
            "5-9",
            "10-24",
            "25-49",
            "50+",
        ],
        include_lowest=True,
    )

    print(
        bins
        .value_counts()
        .sort_index()
        .to_string()
    )

    capped_count = int(
        seller_counts[
            "sample_capped"
        ].astype(bool).sum()
    )

    print(
        f"\nSellers marked sample capped: "
        f"{capped_count}"
    )

    return seller_counts


# --------------------------------------------------
# Status vs inventory reconciliation
# --------------------------------------------------

def status_inventory_checks(
    inventory,
    status,
):
    print_section(
        "6. Status vs inventory reconciliation"
    )

    actual_counts = (
        inventory
        .groupby(
            "enrichment_seller_username"
        )
        .size()
        .rename(
            "actual_inventory_rows"
        )
        .reset_index()
    )

    actual_counts[
        "_seller_key"
    ] = normalise_username(
        actual_counts[
            "enrichment_seller_username"
        ]
    )

    status_check = status.copy()

    status_check[
        "_seller_key"
    ] = normalise_username(
        status_check[
            "seller_username"
        ]
    )

    status_check = status_check.merge(
        actual_counts[
            [
                "_seller_key",
                "actual_inventory_rows",
            ]
        ],
        on="_seller_key",
        how="left",
    )

    status_check[
        "actual_inventory_rows"
    ] = (
        status_check[
            "actual_inventory_rows"
        ]
        .fillna(0)
        .astype(int)
    )

    status_check[
        "listings_collected"
    ] = pd.to_numeric(
        status_check[
            "listings_collected"
        ],
        errors="coerce",
    ).fillna(0)

    count_mismatch = (
        status_check[
            "listings_collected"
        ]
        !=
        status_check[
            "actual_inventory_rows"
        ]
    )

    success_no_rows = (
        (
            status_check["status"]
            == "SUCCESS"
        )
        &
        (
            status_check[
                "actual_inventory_rows"
            ]
            == 0
        )
    )

    no_results_with_rows = (
        (
            status_check["status"]
            == "NO_RESULTS"
        )
        &
        (
            status_check[
                "actual_inventory_rows"
            ]
            > 0
        )
    )

    print(
        "Status/listing-count mismatches: "
        f"{int(count_mismatch.sum())}"
    )

    print(
        "SUCCESS sellers with zero rows: "
        f"{int(success_no_rows.sum())}"
    )

    print(
        "NO_RESULTS sellers with rows: "
        f"{int(no_results_with_rows.sum())}"
    )

    if count_mismatch.any():
        print(
            "\n⚠️ Count mismatch examples:"
        )

        columns = [
            "seller_username",
            "status",
            "listings_collected",
            "actual_inventory_rows",
        ]

        print(
            status_check.loc[
                count_mismatch,
                columns,
            ]
            .head(20)
            .to_string(
                index=False
            )
        )


# --------------------------------------------------
# Category QA
# --------------------------------------------------

def category_checks(
    inventory,
):
    print_section(
        "7. Category checks"
    )

    if (
        "enrichment_category_name"
        in inventory.columns
    ):
        print(
            "Enrichment categories:"
        )

        print(
            inventory[
                "enrichment_category_name"
            ]
            .value_counts(
                dropna=False
            )
            .to_string()
        )

    category_missing = (
        inventory[
            "category_path"
        ].isna()
        |
        (
            inventory[
                "category_path"
            ]
            .astype(str)
            .str.strip()
            == ""
        )
    )

    print(
        f"\nRows with missing category path: "
        f"{int(category_missing.sum())}"
    )

    if (
        "taxonomy_tree_version"
        in inventory.columns
    ):
        print(
            "\nTaxonomy versions:"
        )

        print(
            inventory[
                "taxonomy_tree_version"
            ]
            .value_counts(
                dropna=False
            )
            .to_string()
        )


# --------------------------------------------------
# Rank QA
# --------------------------------------------------

def rank_checks(
    inventory,
):
    print_section(
        "8. Inventory rank checks"
    )

    rank_numeric = pd.to_numeric(
        inventory[
            "inventory_rank"
        ],
        errors="coerce",
    )

    invalid_rank = (
        rank_numeric.isna()
        |
        (rank_numeric < 1)
    )

    print(
        f"Rows with invalid inventory rank: "
        f"{int(invalid_rank.sum())}"
    )

    duplicate_rank = (
        inventory.duplicated(
            subset=[
                "enrichment_seller_username",
                "inventory_rank",
            ],
            keep=False,
        )
    )

    print(
        "Duplicate seller-rank pairs: "
        f"{int(duplicate_rank.sum())}"
    )

    seller_max_rank = (
        inventory
        .assign(
            _rank=rank_numeric
        )
        .groupby(
            "enrichment_seller_username"
        )["_rank"]
        .max()
    )

    print(
        f"Maximum observed inventory rank: "
        f"{seller_max_rank.max():.0f}"
    )


# --------------------------------------------------
# Manual sample
# --------------------------------------------------

def print_manual_sample(
    inventory,
    sample_size,
):
    print_section(
        "9. Random manual inspection sample"
    )

    if len(inventory) == 0:
        print(
            "No inventory rows available."
        )
        return

    sample_size = min(
        sample_size,
        len(inventory),
    )

    sample = inventory.sample(
        n=sample_size,
        random_state=42,
    )

    columns = [
        "enrichment_seller_username",
        "inventory_rank",
        "title",
        "price",
        "category_path",
    ]

    existing_columns = [
        column
        for column in columns
        if column in sample.columns
    ]

    print(
        sample[
            existing_columns
        ]
        .to_string(
            index=False
        )
    )


# --------------------------------------------------
# Seller-level QA output
# --------------------------------------------------

def build_seller_summary(
    inventory,
    status,
    candidates,
):
    inventory_summary = (
        inventory
        .groupby(
            "enrichment_seller_username"
        )
        .agg(
            sampled_listing_count=(
                "item_id",
                "nunique",
            ),

            raw_inventory_rows=(
                "item_id",
                "size",
            ),

            sample_capped=(
                "inventory_sample_capped",
                "max",
            ),

            median_sample_price=(
                "price",
                lambda x: pd.to_numeric(
                    x,
                    errors="coerce",
                ).median(),
            ),

            unique_category_paths=(
                "category_path",
                "nunique",
            ),
        )
        .reset_index()
        .rename(
            columns={
                "enrichment_seller_username":
                    "seller_username"
            }
        )
    )

    summary = (
        candidates
        .merge(
            status[
                [
                    "seller_username",
                    "status",
                    "listings_collected",
                    "sample_capped",
                ]
            ],
            on="seller_username",
            how="left",
            suffixes=(
                "",
                "_status",
            ),
        )
        .merge(
            inventory_summary,
            on="seller_username",
            how="left",
        )
    )

    numeric_fill_columns = [
        "sampled_listing_count",
        "raw_inventory_rows",
        "unique_category_paths",
    ]

    for column in numeric_fill_columns:
        if column in summary.columns:
            summary[column] = (
                summary[column]
                .fillna(0)
                .astype(int)
            )

    return summary


# --------------------------------------------------
# Final QA verdict
# --------------------------------------------------

def print_final_verdict(
    inventory,
    status,
    candidates,
):
    print_section(
        "10. QA summary"
    )

    requested = normalise_username(
        inventory[
            "enrichment_seller_username"
        ]
    )

    returned = normalise_username(
        inventory[
            "returned_seller_username"
        ]
    )

    seller_mismatches = int(
        (
            (requested != returned)
            & (returned != "")
        ).sum()
    )

    duplicate_seller_items = int(
        inventory.duplicated(
            subset=[
                "enrichment_seller_username",
                "item_id",
            ],
            keep=False,
        ).sum()
    )

    candidate_set = set(
        normalise_username(
            candidates[
                "seller_username"
            ]
        )
    )

    status_set = set(
        normalise_username(
            status[
                "seller_username"
            ]
        )
    )

    missing_status = len(
        candidate_set - status_set
    )

    major_issues = []

    if seller_mismatches > 0:
        major_issues.append(
            "seller identity mismatch"
        )

    if duplicate_seller_items > 0:
        major_issues.append(
            "duplicate seller-item rows"
        )

    if missing_status > 0:
        major_issues.append(
            "candidate sellers missing status"
        )

    if major_issues:
        print(
            "⚠️ QA found issues requiring review:"
        )

        for issue in major_issues:
            print(
                f"  - {issue}"
            )

    else:
        print(
            "✅ No major structural issues found."
        )

        print(
            "Dataset is ready for the next "
            "classification stage, subject to "
            "manual review of the printed sample."
        )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    args = parse_args()

    inventory_file = resolve_path(
        args.input
    )

    status_file = resolve_path(
        args.status
    )

    candidate_file = resolve_path(
        args.candidates
    )

    output_file = resolve_path(
        args.output
    )

    (
        inventory,
        status,
        candidates,
    ) = load_data(
        inventory_file=inventory_file,
        status_file=status_file,
        candidate_file=candidate_file,
    )

    validate_columns(
        inventory=inventory,
        status=status,
        candidates=candidates,
    )

    print_section(
        "Enriched inventory QA"
    )

    print(
        f"Inventory file:\n"
        f"{inventory_file}"
    )

    print(
        f"\nStatus file:\n"
        f"{status_file}"
    )

    print(
        f"\nCandidate file:\n"
        f"{candidate_file}"
    )

    dataset_summary(
        inventory=inventory,
        status=status,
        candidates=candidates,
    )

    seller_identity_checks(
        inventory
    )

    duplicate_checks(
        inventory
    )

    missing_data_checks(
        inventory
    )

    seller_inventory_summary(
        inventory
    )

    status_inventory_checks(
        inventory=inventory,
        status=status,
    )

    category_checks(
        inventory
    )

    rank_checks(
        inventory
    )

    print_manual_sample(
        inventory=inventory,
        sample_size=args.sample_size,
    )

    seller_summary = (
        build_seller_summary(
            inventory=inventory,
            status=status,
            candidates=candidates,
        )
    )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    seller_summary.to_csv(
        output_file,
        index=False,
    )

    print(
        f"\n✅ Seller QA summary saved to:\n"
        f"{output_file}"
    )

    print_final_verdict(
        inventory=inventory,
        status=status,
        candidates=candidates,
    )


if __name__ == "__main__":
    main()