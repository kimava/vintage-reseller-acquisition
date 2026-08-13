import argparse
import re
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INPUT = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "seller_inventory_enriched_20260813.csv"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "inventory_classified_rules.csv"
)

RULE_VERSION = "rules_v1"


# --------------------------------------------------
# Patterns
# --------------------------------------------------

STYLE_PATTERN = re.compile(
    r"\b(?:y2k|90s|00s|retro|vintage|archive)"
    r"[\s-]*(?:style|inspired|look|aesthetic)\b",
    re.I,
)

ARCHIVE_PATTERN = re.compile(
    r"\b(?:deadstock|new old stock|nos|n\.o\.s\.|archive)\b",
    re.I,
)

VINTAGE_PATTERN = re.compile(
    r"\bvintage\b",
    re.I,
)

RETRO_PATTERN = re.compile(
    r"\bretro\b",
    re.I,
)

ERA_90S = re.compile(
    r"\b(?:90s|90's|1990s|1990's)\b",
    re.I,
)

ERA_2000S = re.compile(
    r"\b(?:00s|00's|2000s|2000's|noughties)\b",
    re.I,
)

ERA_Y2K = re.compile(
    r"\by2k\b",
    re.I,
)

ERA_2010S = re.compile(
    r"\b(?:2010s|2010's)\b",
    re.I,
)

ERA_PRE90 = re.compile(
    r"\b(?:50s|60s|70s|80s|"
    r"1950s|1960s|1970s|1980s)\b",
    re.I,
)


# --------------------------------------------------
# Brand dictionary
# --------------------------------------------------

BRANDS = {
    "Adidas": ["adidas"],
    "Nike": ["nike"],
    "Puma": ["puma"],
    "Reebok": ["reebok"],
    "ASICS": ["asics"],
    "New Balance": ["new balance"],
    "Fila": ["fila"],
    "Umbro": ["umbro"],
    "Kappa": ["kappa"],
    "Champion": ["champion"],
    "Miss Sixty": ["miss sixty"],
    "Juicy Couture": ["juicy couture"],
    "Levi's": ["levi's", "levis", "levi"],
    "Victoria's Secret": [
        "victoria's secret",
        "victorias secret",
        "victoria’s secret",
    ],
    "Diesel": ["diesel"],
    "Coach": ["coach"],
    "Harley-Davidson": [
        "harley davidson",
        "harley-davidson",
    ],
    "The North Face": ["the north face"],
    "Carhartt": ["carhartt"],
    "Tommy Hilfiger": ["tommy hilfiger"],
    "Ralph Lauren": ["ralph lauren"],
    "Lacoste": ["lacoste"],
    "Fred Perry": ["fred perry"],
    "Burberry": ["burberry"],
}


SNEAKER_BRANDS = {
    "Nike",
    "Adidas",
    "ASICS",
    "New Balance",
    "Puma",
    "Reebok",
    "Fila",
}


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def text_value(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def combined_text(row):
    return " ".join([
        text_value(row.get("title")),
        text_value(row.get("short_description")),
        text_value(row.get("category_path")),
    ])


def extract_brand(text):
    lower = text.lower()

    for brand, aliases in BRANDS.items():
        for alias in aliases:
            if alias.lower() in lower:
                return brand

    return "unknown"


# --------------------------------------------------
# Vintage classification
# --------------------------------------------------

def classify_vintage(text, condition):
    style_match = bool(
        STYLE_PATTERN.search(text)
    )

    # Remove phrases such as "vintage inspired"
    # before checking genuine vintage evidence.
    semantic_text = STYLE_PATTERN.sub(
        " ",
        text,
    )

    archive = bool(
        ARCHIVE_PATTERN.search(
            semantic_text
        )
    )

    explicit_vintage = bool(
        VINTAGE_PATTERN.search(
            semantic_text
        )
    )

    has_numeric_era = any([
        ERA_PRE90.search(semantic_text),
        ERA_90S.search(semantic_text),
        ERA_2000S.search(semantic_text),
        ERA_2010S.search(semantic_text),
    ])

    has_y2k = bool(
        ERA_Y2K.search(
            semantic_text
        )
    )

    retro = bool(
        RETRO_PATTERN.search(
            semantic_text
        )
    )

    if archive:
        signal = "archive_or_deadstock"
        relevance = "relevant"

    elif explicit_vintage:
        signal = "explicit_vintage"
        relevance = "relevant"

    elif has_numeric_era:
        signal = "era_specific"
        relevance = "relevant"

    elif has_y2k:
        signal = "era_specific"
        relevance = "borderline"

    elif retro:
        signal = "retro_unspecified"
        relevance = "borderline"

    elif style_match:
        signal = "style_only"
        relevance = "borderline"

    else:
        signal = "none"
        relevance = "not_relevant"

    condition_lower = condition.lower()

    is_new = (
        "new with tags" in condition_lower
        or "new without tags" in condition_lower
        or "new with box" in condition_lower
        or "new without box" in condition_lower
    )

    condition_conflict = (
        is_new
        and relevance == "relevant"
        and not archive
    )

    return (
        relevance,
        signal,
        condition_conflict,
    )


# --------------------------------------------------
# Era
# --------------------------------------------------

def classify_era(text):
    clean = STYLE_PATTERN.sub(
        " ",
        text,
    )

    matches = []

    if ERA_PRE90.search(clean):
        matches.append("pre_1990s")

    if ERA_90S.search(clean):
        matches.append("1990s")

    if ERA_2000S.search(clean):
        matches.append("2000s")

    if ERA_2010S.search(clean):
        matches.append("2010s_plus")

    # Y2K alone can support 2000s,
    # unless it was only part of "Y2K style".
    if (
        ERA_Y2K.search(clean)
        and "2000s" not in matches
    ):
        matches.append("2000s")

    unique_matches = list(
        dict.fromkeys(matches)
    )

    if len(unique_matches) == 1:
        return unique_matches[0], False

    if len(unique_matches) > 1:
        return "unknown", True

    return "unknown", False


# --------------------------------------------------
# Product type
# --------------------------------------------------

def classify_product_type(
    title,
    category,
):
    text = (
        f"{title} {category}"
    ).lower()

    rules = [
        ("trainers",
         r"\b(?:trainers?|sneakers?)\b"),

        ("other_footwear",
         r"\b(?:boots?|sandals?|heels?|loafers?|shoes?)\b"),

        ("bag",
         r"\b(?:handbag|shoulder bag|tote|bag|purse)\b"),

        ("jewellery",
         r"\b(?:necklace|bracelet|earrings?|ring|jewellery)\b"),

        ("jeans",
         r"\bjeans?\b"),

        ("trousers",
         r"\b(?:trousers?|pants|track pants)\b"),

        ("shorts",
         r"\bshorts?\b"),

        ("skirt",
         r"\bskirts?\b"),

        ("dress",
         r"\bdresses?\b"),

        ("outerwear",
         r"\b(?:jacket|coat|windbreaker|blazer|waistcoat)\b"),

        ("hoodie_sweatshirt",
         r"\b(?:hoodie|sweatshirt)\b"),

        ("jumper_cardigan",
         r"\b(?:jumper|sweater|cardigan)\b"),

        ("shirt",
         r"\b(?:shirt|t-shirt|tshirt|tee|jersey)\b"),

        ("top",
         r"\b(?:top|cami|camisole|corset|tank)\b"),

        ("accessory",
         r"\b(?:belt|hat|cap|scarf|sunglasses|glasses)\b"),

        ("sportswear",
         r"\b(?:sportswear|activewear|tracksuit)\b"),
    ]

    for product_type, pattern in rules:
        if re.search(
            pattern,
            text,
            flags=re.I,
        ):
            return product_type

    return "other"


# --------------------------------------------------
# Cohorts
# --------------------------------------------------

def classify_cohorts(
    text,
    category,
    product_type,
    brand,
    vintage_relevance,
):
    lower = text.lower()
    category_lower = category.lower()

    y2k_signal = bool(
        re.search(
            r"\b(?:y2k|00s|2000s|2000's|"
            r"low[- ]rise|superlow|babydoll|"
            r"corset|cami|camisole|halter|"
            r"tube top)\b",
            lower,
            flags=re.I,
        )
    )

    womens = (
        "women" in category_lower
        or "womens" in lower
        or "women's" in lower
    )

    y2k_accessory = (
        product_type
        in {
            "bag",
            "accessory",
            "jewellery",
            "trainers",
            "other_footwear",
        }
    )

    cohort_y2k = (
        y2k_signal
        and (
            womens
            or y2k_accessory
        )
    )

    sports_signal = bool(
        re.search(
            r"\b(?:track jacket|tracksuit|"
            r"football shirt|football jersey|"
            r"sports jersey|windbreaker|"
            r"sportswear|streetwear)\b",
            lower,
            flags=re.I,
        )
    )

    vintage_sports_brand = (
        brand
        in {
            "Nike",
            "Adidas",
            "Puma",
            "Reebok",
            "Fila",
            "Umbro",
            "Kappa",
            "Champion",
        }
        and vintage_relevance != "not_relevant"
        and product_type
        in {
            "outerwear",
            "hoodie_sweatshirt",
            "shirt",
            "trousers",
            "sportswear",
        }
    )

    cohort_sports = (
        sports_signal
        or vintage_sports_brand
    )

    sneaker_model = bool(
        re.search(
            r"\b(?:air max|dunk|samba|"
            r"spezial|gazelle|air force|"
            r"new balance|asics)\b",
            lower,
            flags=re.I,
        )
    )

    cohort_sneakers = (
        product_type == "trainers"
        and (
            brand in SNEAKER_BRANDS
            or sneaker_model
            or vintage_relevance
            != "not_relevant"
        )
    )

    return (
        cohort_y2k,
        cohort_sports,
        cohort_sneakers,
    )


# --------------------------------------------------
# Confidence + review
# --------------------------------------------------

def classify_confidence(
    vintage_relevance,
    vintage_signal,
    product_type,
    condition_conflict,
    era_conflict,
):
    if era_conflict:
        return "low"

    if condition_conflict:
        return "medium"

    if vintage_signal in {
        "style_only",
        "retro_unspecified",
    }:
        return "medium"

    if (
        vintage_relevance
        == "borderline"
    ):
        return "medium"

    if product_type == "other":
        return "medium"

    return "high"


def build_reason(
    relevance,
    signal,
    era,
    condition_conflict,
):
    if condition_conflict:
        return (
            "Vintage evidence conflicts with "
            "a new-item condition; review recommended."
        )

    if signal == "archive_or_deadstock":
        return (
            "Listing contains archive, "
            "deadstock or NOS evidence."
        )

    if signal == "explicit_vintage":
        return (
            "Listing explicitly states vintage."
        )

    if signal == "era_specific":
        if era != "unknown":
            return (
                f"Listing contains explicit "
                f"{era} era evidence."
            )

        return (
            "Listing contains an era-related signal."
        )

    if signal == "retro_unspecified":
        return (
            "Retro is stated but actual age is unclear."
        )

    if signal == "style_only":
        return (
            "Vintage-related language appears "
            "to describe style rather than age."
        )

    return (
        "No clear vintage or era evidence found."
    )


# --------------------------------------------------
# Classify one listing
# --------------------------------------------------

def classify_row(row):
    title = text_value(
        row.get("title")
    )

    description = text_value(
        row.get("short_description")
    )

    category = text_value(
        row.get("category_path")
    )

    condition = text_value(
        row.get("condition")
    )

    text = " ".join([
        title,
        description,
        category,
    ])

    brand = extract_brand(text)

    product_type = (
        classify_product_type(
            title,
            category,
        )
    )

    (
        relevance,
        signal,
        condition_conflict,
    ) = classify_vintage(
        text,
        condition,
    )

    era, era_conflict = (
        classify_era(text)
    )

    (
        cohort_y2k,
        cohort_sports,
        cohort_sneakers,
    ) = classify_cohorts(
        text=text,
        category=category,
        product_type=product_type,
        brand=brand,
        vintage_relevance=relevance,
    )

    confidence = (
        classify_confidence(
            vintage_relevance=relevance,
            vintage_signal=signal,
            product_type=product_type,
            condition_conflict=condition_conflict,
            era_conflict=era_conflict,
        )
    )

    needs_review = (
        relevance == "borderline"
        or condition_conflict
        or era_conflict
        or confidence == "low"
    )

    reason = build_reason(
        relevance=relevance,
        signal=signal,
        era=era,
        condition_conflict=(
            condition_conflict
        ),
    )

    return pd.Series({
        "rule_version":
            RULE_VERSION,

        "rule_vintage_relevance":
            relevance,

        "rule_vintage_signal":
            signal,

        "rule_era":
            era,

        "rule_product_type":
            product_type,

        "rule_brand":
            brand,

        "rule_cohort_y2k":
            cohort_y2k,

        "rule_cohort_sports_streetwear":
            cohort_sports,

        "rule_cohort_sneakers":
            cohort_sneakers,

        "rule_classification_confidence":
            confidence,

        "rule_classification_reason":
            reason,

        "needs_review":
            needs_review,
    })


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
    )

    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
    )

    args = parser.parse_args()

    input_file = Path(args.input)
    output_file = Path(args.output)

    if not input_file.is_absolute():
        input_file = (
            PROJECT_ROOT
            / input_file
        )

    if not output_file.is_absolute():
        output_file = (
            PROJECT_ROOT
            / output_file
        )

    df = pd.read_csv(
        input_file
    )

    required = {
        "item_id",
        "title",
        "category_path",
        "condition",
    }

    missing = (
        required
        - set(df.columns)
    )

    if missing:
        raise ValueError(
            f"Missing required columns: "
            f"{sorted(missing)}"
        )

    print("\n------------------------------")
    print("Rule-based classification")
    print("------------------------------")

    print(
        f"Listings: {len(df)}"
    )

    results = df.apply(
        classify_row,
        axis=1,
    )

    classified = pd.concat(
        [
            df.reset_index(drop=True),
            results.reset_index(drop=True),
        ],
        axis=1,
    )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    classified.to_csv(
        output_file,
        index=False,
    )

    print(
        "\nVintage relevance:"
    )

    print(
        classified[
            "rule_vintage_relevance"
        ]
        .value_counts()
        .to_string()
    )

    print(
        "\nClassification confidence:"
    )

    print(
        classified[
            "rule_classification_confidence"
        ]
        .value_counts()
        .to_string()
    )

    review_count = int(
        classified[
            "needs_review"
        ].sum()
    )

    print(
        f"\nNeeds manual review: "
        f"{review_count} "
        f"({review_count / len(classified) * 100:.1f}%)"
    )

    # If this is the human-labelled pilot,
    # report how many gold labels are present.
    if (
        "human_vintage_relevance"
        in classified.columns
    ):
        human = (
            classified[
                "human_vintage_relevance"
            ]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        print(
            f"Human-labelled rows: "
            f"{(human != '').sum()}"
        )

    print(
        f"\n✅ Saved to:\n"
        f"{output_file}"
    )


if __name__ == "__main__":
    main()