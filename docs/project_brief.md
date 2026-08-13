# Project Brief

## Project Title

**From Listings to Growth Opportunities**

### Subtitle

**Using marketplace signals to identify and prioritise high-potential UK vintage sellers**

---

## 1. Commercial Problem

Marketplace growth teams often have thousands of potential sellers they could acquire, but limited time and resources to decide who is worth pursuing.

External seller lists alone are not particularly useful. They mix casual individuals, established businesses, growing resellers and sellers with very different commercial needs.

The real question is:

> **Which sellers are commercially worth acquiring first, and what observable signals can help determine the most relevant growth proposition for each of them?**

This project explores whether fragmented public marketplace data can be transformed into actionable seller-level intelligence for marketplace acquisition and category growth.

---

## 2. Project Goal

Build a working prototype that uses observable marketplace and business signals to:

1. identify commercially meaningful UK vintage fashion sellers,
2. distinguish them from casual or low-potential sellers,
3. prioritise qualified sellers for acquisition,
4. estimate which growth opportunity appears most relevant to each seller,
5. and explain the evidence behind every recommendation.

The project is designed to demonstrate the intersection of:

* marketplace strategy,
* customer segmentation,
* taxonomy,
* data analysis,
* technical execution,
* and commercial judgement.

---

## 3. Core Decision Framework

The system should answer three questions.

### WHO

**Which sellers are worth acquiring?**

First determine whether a seller behaves like a genuine, repeat commercial resale business rather than an occasional individual seller.

### WHY

**What growth constraint or opportunity are they most likely to have?**

For qualified sellers, use observable signals to estimate potential fit with different marketplace growth propositions.

The initial opportunity models are:

* **Live Commerce Fit**
  How well the seller's inventory, selling model and digital presence appear suited to live commerce.

* **Inventory Sourcing Fit**
  How strongly the seller's scale and assortment suggest a recurring need for scalable inventory replenishment.

These scores indicate product fit, not confirmed seller intent.

### HOW

**Which proposition should an acquisition or category team lead with?**

The final output should recommend an initial GTM angle while showing the underlying evidence and confidence level.

---

## 4. Core Research Question

> **Can observable marketplace behaviour be used to identify high-potential vintage sellers and infer which marketplace growth proposition is most relevant to them?**

Supporting questions:

* Which product segments produce the highest concentration of commercially meaningful sellers?
* Which signals best distinguish a resale business from a casual seller?
* Which observable behaviours indicate stronger live-commerce readiness?
* Which signals suggest recurring inventory-sourcing requirements?
* How much confidence can reasonably be placed in these conclusions without internal sales or transaction data?

---

## 5. Market Universe

**UK-based online vintage fashion sellers**

The project focuses on sellers with an observable online marketplace presence and potential evidence of repeat commercial activity.

eBay UK will be used as the primary discovery source because it enables structured and repeatable marketplace analysis.

Other public business channels may be used selectively for seller enrichment, such as:

* independent websites,
* publicly listed business social profiles,
* physical store presence,
* and evidence of activity on other commerce platforms.

Restricted platforms will not be directly scraped.

---

## 6. Discovery Segments

Instead of assuming that one vintage category is the best acquisition opportunity, the project will compare three distinct discovery cohorts.

### Segment A: Y2K / 2000s Womenswear

A trend- and aesthetic-led segment including relevant brands, product types and style terminology.

### Segment B: Branded Vintage Sportswear

A brand-led segment where seller specialisation may be identified through established sportswear labels and recognisable product categories.

### Segment C: Heritage Denim & Workwear

A relatively evergreen, product-led segment centred around repeatable denim and workwear assortments.

These are **discovery segments**, not final customer personas.

They are intentionally different in order to test whether seller quality, commercial signals and acquisition opportunity vary across trend-led, brand-led and evergreen inventory models.

---

## 7. Why Segment the Market?

Analysing all vintage sellers as one group would hide important differences in:

* inventory model,
* assortment breadth,
* price distribution,
* sourcing behaviour,
* category specialisation,
* merchandising potential,
* and seller maturity.

Segmenting the discovery universe allows the project to compare prospect quality within meaningful commercial contexts.

All three segments will produce seller pools.

The project will then recommend **one initial beachhead segment** based on the evidence, while retaining qualified prospects from the remaining segments.

The commercial decision is therefore not:

> Which segment contains sellers?

It is:

> **If a marketplace growth team had limited acquisition resources, which segment should it prioritise first, and why?**

---

## 8. Taxonomy Strategy

Taxonomy will be used as discovery and feature infrastructure rather than as an end in itself.

Each discovery segment will be decomposed into structured query clusters such as:

* brands,
* product types,
* aesthetics,
* eras,
* and relevant attributes.

For example:

Y2K / 2000s Womenswear
→ Brand
→ Product Type
→ Aesthetic
→ Era

This structure serves four purposes.

### Better discovery

Identify relevant inventory even when sellers do not explicitly use broad terms such as "Y2K".

### Normalisation

Transform inconsistent marketplace listing titles into structured product signals.

### Seller-level assortment analysis

Measure how concentrated or diverse each seller's inventory is within a defined product segment.

### Query-performance analysis

Measure which search strategies generate the highest proportion of qualified commercial sellers.

The taxonomy therefore connects product structure directly to seller acquisition intelligence.

---

## 9. Seller Qualification

Before estimating any growth opportunity, each seller must first pass a commercial qualification layer.

### Seller Maturity Signals

Potential signals include:

* observed relevant listing volume,
* assortment consistency,
* seller account type,
* seller reputation,
* median listing price,
* observed inventory-value proxy,
* breadth of relevant product types,
* number of query clusters in which the seller appears,
* cross-platform business presence,
* independent store presence,
* physical retail presence,
* and public business contact availability.

The purpose of this layer is to answer:

> **Does this seller appear to operate as a genuine and potentially scalable resale business?**

---

## 10. Growth Opportunity Models

Only qualified sellers will receive growth-opportunity scores.

### Live Commerce Fit

Potential signals include:

* observed SKU volume,
* merchandising variety,
* visually distinctive inventory,
* product and brand diversity,
* appropriate price distribution,
* social or video presence,
* online selling maturity,
* and existing evidence of live-selling behaviour.

Existing live-commerce usage will be treated as adoption evidence, not proof that the seller is willing to switch platforms.

Where possible, sellers may be classified as:

* **New adoption prospect**
* **Existing live-commerce seller**
* **No observable live-commerce evidence**

---

### Inventory Sourcing Fit

Potential signals include:

* inventory scale,
* assortment repeatability,
* category concentration,
* product and size breadth,
* multi-channel selling presence,
* physical-store presence,
* commercial maturity,
* and observable evidence of recurring stock requirements.

The score should estimate whether the seller appears to operate at a scale where sourcing individual items could become a constraint.

It must **not** be presented as evidence that the seller is currently short of inventory.

---

## 11. Scoring Architecture

The prototype should keep different concepts separate rather than combining everything into one opaque score.

Each seller may therefore receive:

### Seller Maturity

Is this a commercially meaningful resale business?

### Segment Fit

How strongly does the observed assortment match the relevant discovery segment?

### Growth Potential

How much evidence suggests the business has scale and room to grow?

### Live Commerce Fit

How well does the seller appear suited to live selling?

### Inventory Sourcing Fit

How likely is the operating model to benefit from scalable inventory sourcing?

### Reachability

Is there a legitimate public business channel through which this seller could be approached?

### Data Confidence

How complete and reliable is the evidence supporting the assessment?

All scores must be explainable at signal level.

---

## 12. What the Prototype Should Produce

### Seller-Level Output

For each qualified seller:

* seller identity,
* discovery segment,
* observed marketplace activity,
* relevant assortment signals,
* commercial maturity,
* growth-opportunity scores,
* supporting evidence,
* data confidence,
* primary recommended growth motion,
* and reasons for the recommendation.

Example output:

**Seller:** XYZ Vintage
**Seller Maturity:** 84 / 100
**Segment:** Y2K Womenswear
**Live Commerce Fit:** 88 / 100
**Inventory Sourcing Fit:** 64 / 100
**Primary Opportunity:** Live Commerce
**Confidence:** Medium-high

Supporting signals:

* high observed SKU volume,
* strong Y2K assortment concentration,
* broad merchandising variety,
* active social presence,
* multi-platform selling activity.

---

### Segment-Level Output

For each discovery segment:

* sellers discovered,
* qualified sellers,
* qualification yield,
* seller-maturity distribution,
* reachability,
* query effectiveness,
* and growth-opportunity distribution.

The project should ultimately recommend one acquisition beachhead while preserving usable prospect lists across all three segments.

---

## 13. Important Analytical Principle

This project does not attempt to infer seller intent as fact.

Public signals cannot confirm:

* whether a seller wants to join another marketplace,
* whether they are dissatisfied with their current platform,
* their actual sourcing spend,
* their inventory turnover,
* their GMV,
* or whether they currently perceive inventory as a constraint.

The prototype therefore estimates **fit and likelihood based on observable proxies**, with explicit confidence levels and documented missing evidence.

The objective is useful commercial prioritisation, not false precision.

---

## 14. In Scope

* Three structured vintage discovery segments
* Search-query taxonomy
* eBay UK listing discovery
* Seller-level aggregation
* Feature engineering
* Commercial seller qualification
* Segment comparison
* Transparent rule-based scoring
* Live-commerce fit model
* Inventory-sourcing fit model
* Manual validation of top prospects
* Beachhead segment recommendation
* Interactive prototype
* Recruiter-friendly case study and presentation

---

## 15. Out of Scope

* Automated cold outreach
* Scraping restricted marketplaces
* Predicting actual seller revenue
* Claiming actual sourcing spend
* Claiming seller intent
* Building production-grade lead infrastructure
* Building separate systems for individual companies
* Predicting conversion without campaign data
* Complex machine-learning models without labelled training data

---

## 16. Success Criteria

The project is successful if it produces:

* a defensible segmentation approach,
* a structured taxonomy,
* qualified seller pools across three segments,
* at least one evidence-based beachhead recommendation,
* transparent seller-level qualification,
* interpretable growth-opportunity scoring,
* documented manual validation,
* a working interactive prototype,
* and a clear GTM recommendation.

More importantly, a hiring manager should be able to understand:

> **who I would target, why I would target them, what proposition I would lead with, and what evidence supports that decision.**

---

## 17. Portfolio Thesis

> **I can turn fragmented marketplace data into structured customer intelligence, identify commercially meaningful sellers, and use observable signals to make actionable marketplace growth decisions.**
