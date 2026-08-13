# Inventory Classification Schema

## Purpose

Classify enriched eBay listings into structured signals for later seller-level analysis.

AI only interprets individual listings. Seller qualification and scoring happen later.

## Inputs

Use title, short description, category path, condition and price.

Title is the main signal. Do not use the original discovery query as evidence.

## Outputs

### `vintage_relevance`

- `relevant`
- `borderline`
- `not_relevant`

### `vintage_signal`

- `explicit_vintage`
- `era_specific`
- `archive_or_deadstock`
- `retro_unspecified`
- `style_only`
- `none`

### `era`

- `pre_1990s`
- `1990s`
- `2000s`
- `2010s_plus`
- `unknown`

### `product_type`

- `top`
- `shirt`
- `hoodie_sweatshirt`
- `jumper_cardigan`
- `dress`
- `skirt`
- `jeans`
- `trousers`
- `shorts`
- `outerwear`
- `sportswear`
- `trainers`
- `other_footwear`
- `bag`
- `accessory`
- `jewellery`
- `other`

### `brand`

Extract the main brand where clear. Otherwise use `unknown`.

### Cohort relevance

Multi-label booleans:

- `cohort_y2k`
- `cohort_sports_streetwear`
- `cohort_sneakers`

A listing can belong to more than one cohort.

### `classification_confidence`

- `high`
- `medium`
- `low`

### `classification_reason`

One short sentence explaining the strongest evidence.

## Key Rules

- Do not confuse Y2K / retro / vintage-inspired style with actual age.
- Prefer `unknown` or `borderline` over guessing.
- Brand alone does not determine vintage or cohort relevance.
- `New with tags` can suggest modern inventory, but genuine vintage may also be deadstock or NOS.
- `Pre-owned` does not automatically mean vintage.
- AI does not judge or rank sellers.

## Example

Input:

`Vintage Nike trainers Y2K 2000s`

Condition:

`Pre-owned`

Output:

```json
{
  "vintage_relevance": "relevant",
  "vintage_signal": "explicit_vintage",
  "era": "2000s",
  "product_type": "trainers",
  "brand": "Nike",
  "cohort_y2k": true,
  "cohort_sports_streetwear": false,
  "cohort_sneakers": true,
  "classification_confidence": "high",
  "classification_reason": "Title explicitly states vintage, Y2K and 2000s."
}

## Validation

Pilot on ~100 listings and revise only if systematic errors appear.

## Seller-Level Use

Python will later aggregate these labels into vintage, cohort, assortment and condition features.