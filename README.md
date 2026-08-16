# Marketplace GTM: Building a Repeatable Seller Acquisition Engine

### A reusable seller discovery and qualification pipeline using eBay UK marketplace signals.

**Marketplace GTM · Seller Acquisition · Python · eBay APIs**

---

## TL;DR

I simulated an early-stage secondhand marketplace that needed to grow its reseller base without a large GTM team.

Instead of manually prospecting seller by seller, I built a Python pipeline using eBay marketplace data to discover and qualify emerging vintage resellers at scale.

The framework filtered out low-signal and casual sellers, then compared specialist reseller cohorts based on seller fit and reachability.

Manual validation showed that the approach could surface credible acquisition prospects across multiple categories, with **Y2K sellers emerging as the strongest first outbound segment.**

---

## The GTM challenge

For an early-stage resale marketplace, established professional sellers are already relatively visible.

The harder acquisition opportunity is the layer below them:

> **Emerging and scaling resellers with genuine commercial activity, but who are not yet obvious acquisition targets.**

A GTM team can find these sellers manually across eBay, Instagram, Depop, Vinted and independent stores.

But that becomes difficult to scale:

* the same sellers can be rediscovered repeatedly
* casual sellers create significant noise
* qualification becomes subjective
* human research starts before seller fit is known

The goal of this project was therefore to build a repeatable way to **surface and qualify promising sellers before spending limited GTM time on manual research and outreach.**

---

## The approach

```text
Marketplace listings
        ↓
Seller discovery
        ↓
Inventory enrichment
        ↓
Listing classification
        ↓
Seller-level signals
        ↓
Cohort qualification
        ↓
Human validation
        ↓
GTM recommendation
```

The pipeline:

* discovered **2,119 unique sellers**
* selected **283** for deeper analysis
* successfully enriched **275 seller profiles**
* analysed **11,492 listings**
* produced **130 candidates through the initial qualification stage**
* manually validated **30 high-signal sellers**

Rather than qualifying a seller from one matching listing, the pipeline analysed a sample of their broader inventory.

> **Listings were discovery signals. The seller was the unit of decision.**

---

## Why vintage first?

The commercial opportunity is broader secondhand resale, but I started with **vintage** because it provided a cleaner observable marketplace signal.

“Secondhand” is rarely used consistently in listing titles or descriptions, while pre-owned inventory contains significant noise from people simply selling personal belongings.

Vintage terminology made it easier to test whether specialist reseller behaviour could be identified systematically.

---

## Seller signals

Seller-level profiles included signals such as:

* inventory depth
* vintage concentration
* cohort concentration
* assortment breadth
* classification confidence
* reachability

I deliberately avoided creating an opaque 0–100 lead score.

The qualification logic remained interpretable so it was possible to understand **why a seller had been surfaced or filtered out.**

---

## Classification validation

Before running the framework across the full seller set, I tested the listing classification against a manually labelled sample.

| Signal              | Agreement |
| ------------------- | --------: |
| Vintage relevance   |   **98%** |
| Y2K                 |   **82%** |
| Sports / Streetwear |   **96%** |
| Sneakers            |  **100%** |

These metrics validate the classification layer rather than seller acquisition outcomes.

---

## Testing three seller cohorts

I tested the framework across three seller types with different resale behaviours:

**Y2K Womenswear** — style-led specialist sellers
**Vintage Sports & Streetwear** — broader brand- and category-led sellers
**Sneakers** — specialist sellers where resale behaviour does not necessarily depend on vintage positioning

The goal was to test whether the same qualification logic could work across meaningfully different seller segments.

---

## What I found

It worked for Y2K and Sports / Streetwear, but not for Sneakers.

The original vintage-led model filtered out strong sneaker specialists simply because their inventory was not vintage-heavy.

Before qualification:

* **100 / 275 sellers** showed sneaker signals
* **50 / 275** had sneakers representing at least 25% of sampled inventory

Only **11** remained after applying the original vintage-led framework.

The problem was not discovery. It was the qualification logic.

So I changed the framework:

**Y2K + Sports / Streetwear**
→ vintage-led qualification

**Sneakers**
→ specialist qualification based on sneaker concentration and inventory behaviour

> **Different seller segments need qualification logic that reflects how that market actually behaves.**

---

## Manual validation & GTM recommendation

I manually reviewed **10 high-signal sellers from each cohort** to check whether the automated framework was surfacing credible reseller prospects and whether those sellers could realistically be reached outside eBay.

| Cohort                          | Manual validation                                | External route found |
| ------------------------------- | ------------------------------------------------ | -------------------: |
| **Y2K Womenswear**              | Strong specialist reseller fit                   |           **7 / 10** |
| **Vintage Sports & Streetwear** | Viable reseller fit, with broader assortments    |           **6 / 10** |
| **Sneakers**                    | Strong specialist fit with cohort-specific logic |           **3 / 10** |

The manual review confirmed that the framework could surface credible acquisition prospects across all three cohorts.

The main difference was **reachability**.

Within this sample, Y2K sellers were more likely to have identifiable external channels such as social profiles or independent stores.

### Recommendation

> **Start outbound testing with Y2K sellers, validate the acquisition motion, then expand into other cohorts using segment-specific discovery and qualification logic.**

---

## Fit ≠ reachability

Across the 30 manually validated sellers:

* **16** had an identifiable external contact route
* **14** appeared platform-only

A strong seller is therefore not automatically an actionable lead.

The GTM problem has at least two separate layers:

```text
Seller fit
    ↓
Reachability
    ↓
Acquisition channel
```

This is why contact enrichment belongs after seller qualification rather than being used as the primary discovery method.

---

## Why automate discovery first?

Manual research still matters.

The difference is **where human time is used**.

```text
Broad marketplace signals
        ↓
Consistent qualification
        ↓
Prioritised seller pool
        ↓
Targeted human validation
```

The pipeline moves manual judgement towards the highest-signal part of the funnel rather than using it to browse thousands of potential sellers.

---

## What I would test next

The next iteration would improve both **discovery quality** and **commercial conversion**.

### Discovery

Test different:

* search terms
* category combinations
* query structures
* cohort-specific discovery rules

to understand which queries surface the strongest seller pools with the least noise.

### GTM outcomes

Connect seller signals to real acquisition behaviour:

```text
Search query
    ↓
Qualified seller
    ↓
Outreach
    ↓
Activation
    ↓
First transaction
    ↓
Repeat behaviour
```

This would help answer:

* Which search queries consistently surface strong sellers?
* Which queries create unnecessary noise or duplication?
* Do cohorts require different discovery logic as well as different qualification logic?
* Which seller signals actually predict response and activation?
* Which acquisition propositions work best for each seller segment?

---

## Reusability

The project is structured as a reusable analytical pipeline rather than a one-off notebook.

Discovery queries and qualification rules can be adapted for other resale segments such as:

* luxury
* menswear
* football shirts
* designer accessories
* other specialist resale categories

The current version is an **analytical GTM pipeline**, not a production application.

---

## Tech

**Python · Pandas · eBay Browse API · eBay Taxonomy API · rule-based classification · human-in-the-loop validation**

---

## Repository structure

```text
config/
    queries.csv

docs/
    methodology.md
    classification_schema.md

src/
    collect_queries.py
    aggregate_sellers.py
    enrich_sellers.py
    classify_inventory.py
    aggregate_classified_sellers.py
    qualify_sellers.py
    profile_seller_opportunities.py
    shortlist_sellers.py
    finalise_recommendations.py
```

Raw marketplace data and manual-review files are excluded from version control.
