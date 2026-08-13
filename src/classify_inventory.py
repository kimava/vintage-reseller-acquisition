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

RULE_VERSION = "rules_v3"


# --------------------------------------------------
# Patterns
# --------------------------------------------------

STYLE_PATTERN = re.compile(
    r"\b(?:y2k|90s|90's|00s|00's|retro|vintage|archive)\b"
    r"(?:\W+\w+){0,2}\W+"
    r"\b(?:style|styled|inspired|look|aesthetic)\b",
    re.I,
)

ARCHIVE_PATTERN = re.compile(
    r"\b(?:deadstock|new old stock|nos|n\.o\.s\.|archive)\b",
    re.I,
)

VINTAGE_PATTERN = re.compile(
    r"\b(?:vintage|vtg)\b",
    re.I,
)

RETRO_PATTERN = re.compile(
    r"\bretro\b",
    re.I,
)

Y2K_PATTERN = re.compile(
    r"\by2k\b",
    re.I,
)

ERA_PRE90 = re.compile(
    r"\b(?:"
    r"50s|60s|70s|80s|"
    r"1950s|1960s|1970s|1980s|"
    r"19[5-8]\d"
    r")\b",
    re.I,
)

ERA_90S = re.compile(
    r"\b(?:"
    r"90s|90's|1990s|1990's|"
    r"199\d(?:-\d{2})?"
    r")\b",
    re.I,
)

ERA_2000S = re.compile(
    r"\b(?:"
    r"00s|00's|2000s|2000's|noughties|"
    r"200\d(?:-\d{2})?"
    r")\b",
    re.I,
)

MODERN_YEAR = re.compile(
    r"\b(?:201\d|202\d)\b",
    re.I,
)


# --------------------------------------------------
# Brands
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


def is_new_condition(condition):
    condition = condition.lower()

    return any(
        phrase in condition
        for phrase in [
            "new with tags",
            "new without tags",
            "new with box",
            "new without box",
        ]
    )


def extract_brand(title):
    lower = title.lower()

    for brand, aliases in BRANDS.items():
        for alias in aliases:
            if alias.lower() in lower:
                return brand

    return "unknown"


# --------------------------------------------------
# Vintage classification
# --------------------------------------------------

def classify_vintage(
    title,
    condition,
):
    """
    Vintage semantics use TITLE ONLY.

    short_description is deliberately excluded
    because pilot validation showed that description
    text could introduce unrelated vintage signals.
    """

    style_match = bool(
        STYLE_PATTERN.search(title)
    )

    # Remove aesthetic-only phrases before
    # evaluating actual age evidence.
    semantic_title = STYLE_PATTERN.sub(
        " ",
        title,
    )

    archive = bool(
        ARCHIVE_PATTERN.search(
            semantic_title
        )
    )

    explicit_vintage = bool(
        VINTAGE_PATTERN.search(
            semantic_title
        )
    )

    pre90 = bool(
        ERA_PRE90.search(
            semantic_title
        )
    )

    era90 = bool(
        ERA_90S.search(
            semantic_title
        )
    )

    era2000 = bool(
        ERA_2000S.search(
            semantic_title
        )
    )

    y2k = bool(
        Y2K_PATTERN.search(
            semantic_title
        )
    )

    retro = bool(
        RETRO_PATTERN.search(
            semantic_title
        )
    )

    modern_year = bool(
        MODERN_YEAR.search(
            semantic_title
        )
    )

    old_era_evidence = (
        pre90
        or era90
        or era2000
    )

    is_new = is_new_condition(
        condition
    )

    # ----------------------------------------------
    # Strong modern / marketing conflicts
    # ----------------------------------------------

    # Example:
    # "VTG 2023 Nike..."
    #
    # Keep the vintage signal visible, but do not
    # classify the item itself as vintage.
    modern_year_conflict = (
        modern_year
        and explicit_vintage
        and not old_era_evidence
        and not archive
    )

    if modern_year_conflict:
        return (
            "not_relevant",
            "explicit_vintage",
            True,
            style_match,
            True,
        )

    # New products using Y2K / retro / vintage
    # marketing without actual old-era evidence.
    #
    # Examples:
    # Y2K Gothic Vintage ... + New with tags
    # Retro Lifestyle Trainers + New with box
    new_marketing_conflict = (
        is_new
        and not archive
        and not old_era_evidence
        and (
            style_match
            or y2k
            or retro
            or explicit_vintage
        )
    )

    if new_marketing_conflict:
        return (
            "not_relevant",
            "style_only",
            True,
            True,
            False,
        )

    # ----------------------------------------------
    # Normal classification
    # ----------------------------------------------

    if archive:
        relevance = "relevant"
        signal = "archive_or_deadstock"

    elif explicit_vintage:
        relevance = "relevant"
        signal = "explicit_vintage"

    elif old_era_evidence:
        relevance = "relevant"
        signal = "era_specific"

    elif style_match:
        relevance = "borderline"
        signal = "style_only"

    elif y2k:
        relevance = "borderline"
        signal = "era_specific"

    elif retro:
        relevance = "borderline"
        signal = "retro_unspecified"

    else:
        relevance = "not_relevant"
        signal = "none"

    condition_conflict = (
        is_new
        and relevance == "relevant"
        and signal != "archive_or_deadstock"
    )

    return (
        relevance,
        signal,
        condition_conflict,
        style_match,
        False,
    )


# --------------------------------------------------
# Era
# --------------------------------------------------

def classify_era(title):
    """
    Era also uses title only.

    Style phrases such as "Y2K style" are removed
    before era detection.
    """

    clean = STYLE_PATTERN.sub(
        " ",
        title,
    )

    matches = []

    if ERA_PRE90.search(clean):
        matches.append(
            "pre_1990s"
        )

    if ERA_90S.search(clean):
        matches.append(
            "1990s"
        )

    if ERA_2000S.search(clean):
        matches.append(
            "2000s"
        )

    if MODERN_YEAR.search(clean):
        matches.append(
            "2010s_plus"
        )

    # Y2K alone can support a 2000s signal,
    # but not if it was removed as "Y2K style".
    if (
        Y2K_PATTERN.search(clean)
        and "2000s" not in matches
    ):
        matches.append(
            "2000s"
        )

    matches = list(
        dict.fromkeys(matches)
    )

    if len(matches) == 1:
        return (
            matches[0],
            False,
        )

    if len(matches) > 1:
        return (
            "unknown",
            True,
        )

    return (
        "unknown",
        False,
    )


# --------------------------------------------------
# Product type
# --------------------------------------------------

def classify_product_type(
    title,
    category,
):
    """
    Product type is descriptive only.

    Prefer the eBay leaf category.
    Fall back to title keywords where needed.
    """

    category_lower = (
        category.lower()
    )

    title_lower = (
        title.lower()
    )

    # eBay category_path is leaf-first.
    leaf_category = (
        category_lower
        .split(">")[0]
        .strip()
    )

    # ----------------------------------------------
    # Leaf category mapping
    # ----------------------------------------------

    category_rules = [
        (
            "trainers",
            [
                "trainers",
                "sneakers",
            ],
        ),
        (
            "other_footwear",
            [
                "boots",
                "sandals",
                "heels",
                "loafers",
                "shoes",
            ],
        ),
        (
            "jeans",
            ["jeans"],
        ),
        (
            "trousers",
            [
                "trousers",
                "activewear trousers",
            ],
        ),
        (
            "shorts",
            ["shorts"],
        ),
        (
            "skirt",
            ["skirts"],
        ),
        (
            "dress",
            ["dresses"],
        ),
        (
            "outerwear",
            [
                "coats",
                "jackets",
                "waistcoats",
                "blazers",
            ],
        ),
        (
            "hoodie_sweatshirt",
            [
                "hoodies",
                "sweatshirts",
            ],
        ),
        (
            "jumper_cardigan",
            [
                "jumpers",
                "cardigans",
                "sweaters",
            ],
        ),
        (
            "shirt",
            [
                "shirts",
                "t-shirts",
                "jerseys",
            ],
        ),
        (
            "top",
            [
                "tops",
                "blouses",
            ],
        ),
        (
            "bag",
            [
                "bags",
                "handbags",
                "purses",
            ],
        ),
        (
            "jewellery",
            [
                "jewellery",
                "necklaces",
                "bracelets",
                "earrings",
                "rings",
            ],
        ),
        (
            "accessory",
            [
                "accessories",
                "belts",
                "scarves",
                "sunglasses",
                "hats",
                "caps",
            ],
        ),
        (
            "sportswear",
            [
                "activewear",
                "sportswear",
            ],
        ),
    ]

    for product_type, terms in category_rules:
        if any(
            term in leaf_category
            for term in terms
        ):
            return product_type

    # ----------------------------------------------
    # Title fallback
    # ----------------------------------------------

    title_rules = [
        (
            "trainers",
            r"\b(?:trainers?|sneakers?)\b",
        ),
        (
            "other_footwear",
            r"\b(?:boots?|sandals?|heels?|"
            r"loafers?|shoes?)\b",
        ),
        (
            "bag",
            r"\b(?:handbag|shoulder bag|"
            r"tote|bag|purse)\b",
        ),
        (
            "jewellery",
            r"\b(?:necklace|bracelet|"
            r"earrings?|ring|jewellery)\b",
        ),
        (
            "jeans",
            r"\bjeans?\b",
        ),
        (
            "trousers",
            r"\b(?:trousers?|pants|"
            r"track pants)\b",
        ),
        (
            "shorts",
            r"\bshorts?\b",
        ),
        (
            "skirt",
            r"\bskirts?\b",
        ),
        (
            "dress",
            r"\bdresses?\b",
        ),
        (
            "outerwear",
            r"\b(?:jacket|coat|windbreaker|"
            r"blazer|waistcoat|bomber)\b",
        ),
        (
            "hoodie_sweatshirt",
            r"\b(?:hoodie|sweatshirt)\b",
        ),
        (
            "jumper_cardigan",
            r"\b(?:jumper|sweater|cardigan)\b",
        ),
        (
            "shirt",
            r"\b(?:shirt|t-shirt|tshirt|"
            r"tee|jersey|polo)\b",
        ),
        (
            "top",
            r"\b(?:top|cami|camisole|"
            r"corset|tank|blouse)\b",
        ),
        (
            "accessory",
            r"\b(?:belt|hat|cap|scarf|"
            r"sunglasses|glasses)\b",
        ),
        (
            "sportswear",
            r"\b(?:sportswear|activewear|"
            r"tracksuit)\b",
        ),
    ]

    for product_type, pattern in title_rules:
        if re.search(
            pattern,
            title_lower,
            flags=re.I,
        ):
            return product_type

    return "other"


# --------------------------------------------------
# Cohort classification
# --------------------------------------------------

def classify_cohorts(
    title,
    category,
    product_type,
    brand,
    vintage_relevance,
):
    lower = title.lower()
    category_lower = (
        category.lower()
    )

    # ----------------------------------------------
    # Y2K
    # ----------------------------------------------

    y2k_signal = bool(
        re.search(
            r"\b(?:"
            r"y2k|00s|2000s|2000's|"
            r"low[- ]rise|superlow|"
            r"babydoll|corset|cami|"
            r"camisole|halter|tube top"
            r")\b",
            lower,
            flags=re.I,
        )
    )

    womens = (
        "women" in category_lower
        or "womens" in lower
        or "women's" in lower
        or "women’s" in lower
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

    # ----------------------------------------------
    # Sports / streetwear
    # ----------------------------------------------

    sports_signal = bool(
        re.search(
            r"\b(?:"
            r"track jacket|tracksuit|"
            r"football shirt|football jersey|"
            r"sports jersey|windbreaker|"
            r"sportswear|streetwear"
            r")\b",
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
        and vintage_relevance
        != "not_relevant"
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

    # ----------------------------------------------
    # Sneakers
    # ----------------------------------------------

    sneaker_model = bool(
        re.search(
            r"\b(?:"
            r"air max|dunk|samba|"
            r"spezial|gazelle|air force|"
            r"gel-kayano|new balance|asics"
            r")\b",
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
# Confidence
# --------------------------------------------------

def classify_confidence(
    relevance,
    signal,
    condition_conflict,
    era_conflict,
    style_match,
    modern_year_conflict,
):
    if era_conflict:
        return "low"

    if modern_year_conflict:
        return "medium"

    if condition_conflict:
        return "medium"

    if style_match:
        return "medium"

    if relevance == "borderline":
        return "medium"

    if signal == "retro_unspecified":
        return "medium"

    return "high"


# --------------------------------------------------
# Reason
# --------------------------------------------------

def build_reason(
    relevance,
    signal,
    era,
    condition_conflict,
    modern_year_conflict,
):
    if modern_year_conflict:
        return (
            "Vintage wording conflicts with "
            "an explicitly modern year."
        )

    if condition_conflict:
        return (
            "Vintage-style evidence conflicts "
            "with a new-item condition."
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
            "Retro is stated but actual age "
            "is unclear."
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

    category = text_value(
        row.get("category_path")
    )

    condition = text_value(
        row.get("condition")
    )

    brand = extract_brand(
        title
    )

    product_type = (
        classify_product_type(
            title=title,
            category=category,
        )
    )

    (
        relevance,
        signal,
        condition_conflict,
        style_match,
        modern_year_conflict,
    ) = classify_vintage(
        title=title,
        condition=condition,
    )

    (
        era,
        era_conflict,
    ) = classify_era(
        title
    )

    (
        cohort_y2k,
        cohort_sports,
        cohort_sneakers,
    ) = classify_cohorts(
        title=title,
        category=category,
        product_type=product_type,
        brand=brand,
        vintage_relevance=relevance,
    )

    confidence = (
        classify_confidence(
            relevance=relevance,
            signal=signal,
            condition_conflict=(
                condition_conflict
            ),
            era_conflict=(
                era_conflict
            ),
            style_match=(
                style_match
            ),
            modern_year_conflict=(
                modern_year_conflict
            ),
        )
    )

    needs_review = any([
        relevance == "borderline",
        condition_conflict,
        era_conflict,
        style_match,
        modern_year_conflict,
        confidence == "low",
    ])

    reason = build_reason(
        relevance=relevance,
        signal=signal,
        era=era,
        condition_conflict=(
            condition_conflict
        ),
        modern_year_conflict=(
            modern_year_conflict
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
        default=str(
            DEFAULT_INPUT
        ),
    )

    parser.add_argument(
        "--output",
        default=str(
            DEFAULT_OUTPUT
        ),
    )

    args = parser.parse_args()

    input_file = Path(
        args.input
    )

    output_file = Path(
        args.output
    )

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
            "Missing required columns: "
            f"{sorted(missing)}"
        )

    print("\n------------------------------")
    print("Rule-based classification")
    print("------------------------------")

    print(
        f"Rule version: {RULE_VERSION}"
    )

    print(
        f"Listings: {len(df)}"
    )

    results = df.apply(
        classify_row,
        axis=1,
    )

    classified = pd.concat(
        [
            df.reset_index(
                drop=True
            ),
            results.reset_index(
                drop=True
            ),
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

    review_rate = (
        review_count
        / len(classified)
        * 100
        if len(classified)
        else 0
    )

    print(
        f"\nNeeds manual review: "
        f"{review_count} "
        f"({review_rate:.1f}%)"
    )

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