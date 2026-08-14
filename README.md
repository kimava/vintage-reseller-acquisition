# From Listings to Growth Opportunities

### A data-driven seller acquisition framework for UK resale marketplaces

Marketplace growth teams can find thousands of potential sellers.

The harder question is:

> **Which sellers should we acquire first — and should different seller segments require different acquisition strategies?**

I built a reusable Python pipeline using eBay UK marketplace signals to identify, qualify and prioritise sellers across three resale cohorts:

- Y2K womenswear
- Vintage sports & streetwear
- Sneakers

The goal was not to create a static lead list, but a repeatable framework for seller acquisition.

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
Qualification & segmentation
        ↓
Human validation
        ↓
GTM recommendation
```

The pipeline started with:

- **2,119 unique sellers discovered**
- **283 selected for deeper analysis**
- **275 sellers successfully enriched**
- **11,492 listings analysed**
- **130 qualified vintage seller candidates**

Instead of judging sellers from a single search result, I analysed samples of their broader eBay inventory to understand seller specialisation, inventory depth and category fit.

---

## What I measured

Seller-level signals included:

- inventory depth
- vintage concentration
- Y2K concentration
- sports / streetwear concentration
- sneaker concentration
- assortment breadth
- classification confidence
- reachability

A manually labelled validation sample was used to test the listing classification before applying it to the full dataset.

| Signal | Accuracy |
|---|---:|
| Vintage relevance | 98% |
| Y2K | 82% |
| Sports / Streetwear | 96% |
| Sneakers | 100% |

---

## Key finding

### One qualification framework did not work equally well across seller segments.

I initially applied the same vintage-led qualification logic to all three cohorts.

The analysis showed that this disproportionately filtered sneaker specialists.

Before qualification:

- **100 / 275 sellers** showed sneaker signals
- **50 / 275** had sneakers representing at least 25% of sampled inventory

After vintage-led qualification, only **11** high-concentration sneaker sellers remained.

The issue was not discovery — it was the qualification framework.

I therefore separated sneakers into a cohort-specific acquisition route rather than forcing all sellers through the same vintage criteria.

> **Marketplace seller segments should not automatically share the same acquisition logic.**

---

## GTM recommendation

### 1. Y2K womenswear — strongest initial beachhead

Among manually validated candidates:

- median Y2K concentration: **98%**
- median vintage relevance: **92%**
- all had strong inventory evidence
- **7 / 10** had external contact routes

Y2K offered the strongest combination of seller specialisation, inventory coherence and reachability.

### 2. Vintage sports & streetwear — second opportunity

- median cohort concentration: **50%**
- **6 / 10** validated sellers had external contact routes

A smaller but identifiable specialist seller pool.

### 3. Sneakers — separate acquisition motion

- median sneaker concentration: **95%**
- median vintage relevance: only **9%**
- only **3 / 10** had external contact routes

Sneaker specialists clearly existed, but behaved differently from vintage apparel sellers and were harder to reach off-platform.

---

## Another GTM insight: fit ≠ reachability

Across 30 manually validated high-signal sellers:

- **16** had an external contact route
- **14** were platform-only

Identifying a strong seller therefore solves only one part of acquisition.

A scalable GTM workflow needs to consider:

```text
Seller fit × Reachability × Acquisition channel
```

This surfaced contact enrichment as a logical next step rather than treating unreachable sellers as low-quality prospects.

---

## Why this is better than manual prospecting

Manual research is still useful for final validation.

The difference is **where human time is spent**.

Instead of manually browsing thousands of sellers:

```text
broad marketplace signals
→ consistent qualification
→ prioritised seller pool
→ targeted human validation
```

This makes seller acquisition more:

- repeatable
- explainable
- scalable
- segment-aware
- less dependent on subjective prospecting

---

## Reusability

The project is structured as a reusable analytical pipeline rather than a one-off notebook.

Discovery queries, seller enrichment and qualification can be rerun for other marketplace segments such as luxury resale, menswear or football shirts.

The current version is an **analytical GTM pipeline**, not a production application.

A next iteration would add:

- contact enrichment
- configurable cohort rules
- one-command pipeline execution
- outreach and conversion feedback loops

---

## Tech

Python · Pandas · eBay Browse API · eBay Taxonomy API · rule-based classification · human-in-the-loop validation

---

## Repository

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