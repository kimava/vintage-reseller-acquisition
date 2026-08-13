# Channel Decision

## Decision

Use **online marketplace sellers as the initial discovery universe**, with **eBay UK as the primary structured data source**.

Physical vintage shops will remain a secondary acquisition channel and may be explored later as a separate GTM motion.

Depop, Vinted, social platforms and independent stores may be used selectively as enrichment signals, but not as the primary automated discovery source.

---

## 1. Why a Channel Decision Was Necessary

Vintage fashion businesses operate across several different channels:

* online marketplaces,
* social commerce,
* independent ecommerce stores,
* physical shops,
* markets and pop-ups.

These businesses can look similar at a high level but expose very different signals.

A physical shop may be easy to locate and contact but reveal relatively little about:

* inventory depth,
* assortment structure,
* price distribution,
* category concentration,
* or selling behaviour.

An online marketplace seller, by contrast, leaves a richer behavioural footprint through their listings.

Because the purpose of this project is not simply to create a contact list, but to determine **which sellers appear commercially worth prioritising and why**, the starting channel needs to provide enough observable evidence to support qualification.

---

## 2. Channels Considered

### Option A: Online Marketplace Sellers

Potential observable signals include:

* listing volume,
* product assortment,
* category concentration,
* brand mix,
* price distribution,
* seller account type,
* reputation,
* and repeated appearance across relevant searches.

These signals can be transformed into structured seller-level features.

### Option B: Physical Vintage Shops

Potential observable signals include:

* location,
* store type,
* website,
* opening hours,
* reviews,
* social presence,
* and public contact details.

Physical shops may be easier to reach, but external data generally provides less visibility into actual inventory and selling behaviour.

---

## 3. Evaluation Criteria

The two channels were compared against the needs of the project.

| Criterion                      | Online Marketplace Sellers | Physical Vintage Shops |
| ------------------------------ | -------------------------- | ---------------------- |
| Observable product behaviour   | High                       | Low to medium          |
| Inventory signals              | High                       | Low                    |
| Assortment analysis            | High                       | Medium                 |
| Repeatable data collection     | High                       | Medium                 |
| Seller maturity signals        | Medium to high             | Medium                 |
| Contact availability           | Medium                     | High                   |
| Geographic clustering          | Medium                     | High                   |
| Live-commerce relevance        | High                       | Medium                 |
| Inventory-sourcing relevance   | High                       | High                   |
| Suitability for seller scoring | High                       | Medium                 |

---

## 4. Why Online Sellers Were Selected First

The primary reason is **signal quality**.

The project needs to distinguish a commercially meaningful resale business from a casual seller.

Marketplace listings provide behavioural evidence that can support this distinction.

For example, an online seller may show:

* repeated inventory across a defined category,
* meaningful SKU volume,
* consistent pricing,
* a broad but coherent assortment,
* strong marketplace reputation,
* and continued activity across multiple search clusters.

These signals make it possible to build an explainable qualification model.

The same level of product-level evidence is much harder to obtain consistently for physical shops.

---

## 5. Why Physical Shops Were Not Rejected

Physical shops remain commercially valuable prospects.

In some cases, they may show stronger inventory-sourcing needs because they must maintain stock across both physical and digital sales channels.

They are also often easier to identify through:

* local search,
* store directories,
* public business websites,
* and geographic clustering.

However, they represent a different acquisition motion.

A physical-shop playbook would likely prioritise:

* city-level density,
* store format,
* physical footfall,
* contactability,
* and local outreach.

The online-seller playbook instead prioritises:

* behavioural marketplace signals,
* assortment,
* inventory,
* commercial maturity,
* and product fit.

For this prototype, combining both approaches from the start would reduce analytical clarity.

Therefore, physical shops are treated as a **future acquisition channel**, not as part of the initial discovery universe.

---

## 6. Why eBay UK Was Selected as the Primary Source

Several resale platforms are highly relevant to vintage fashion, particularly Depop and Vinted.

However, platform relevance alone is not sufficient for this project.

The primary source also needs to support:

* structured discovery,
* repeatable queries,
* comparable seller-level analysis,
* and technically reproducible data collection.

eBay UK was selected because it provides a practical way to observe marketplace activity at scale while maintaining a consistent analytical structure.

The project can use eBay listings to identify sellers and calculate features such as:

* observed listing volume,
* median price,
* assortment concentration,
* seller type,
* reputation,
* and query-cluster coverage.

The objective is not to claim that eBay represents the entire vintage resale market.

Instead, eBay acts as a **structured discovery wedge into a fragmented seller ecosystem**.

---

## 7. Why Depop and Vinted Are Not the Primary Data Source

Depop and Vinted are highly relevant to the target seller population, particularly for trend-led segments such as Y2K and 2000s fashion.

However, they are less suitable as the primary automated data source for this prototype because structured public access is limited.

Using them as the core source would either:

* reduce the size and repeatability of the analysis,
* introduce excessive manual collection,
* or depend on restricted scraping approaches.

That would make it harder to demonstrate a reliable acquisition-intelligence workflow.

Instead, Depop and Vinted can be used selectively as **cross-platform maturity signals** where a seller's public business presence can be identified legitimately.

For example:

> Seller discovered on eBay
> → independent store identified
> → Depop presence identified
> → stronger evidence of multi-channel commercial activity

This preserves their commercial relevance without making them a fragile technical dependency.

---

## 8. Working Hypothesis

The initial hypothesis is:

> **Online marketplace activity provides enough observable product and seller signals to identify commercially meaningful vintage resellers before direct outreach or internal transaction data is available.**

The project will test this hypothesis rather than assume it is true.

Evidence against the hypothesis may include:

* insufficient seller-level data,
* inability to distinguish inventory from search sampling effects,
* excessive noise from casual sellers,
* or weak correlation between observable activity and manually assessed business maturity.

These limitations should be documented rather than hidden.

---

## 9. Role of Enrichment

Primary discovery and seller qualification should begin with structured marketplace data.

Selective enrichment may then add context such as:

* independent ecommerce presence,
* public business social accounts,
* physical retail locations,
* live-commerce activity,
* and cross-platform selling presence.

This creates a layered workflow:

**Marketplace behaviour
→ seller qualification
→ external enrichment
→ growth-opportunity assessment**

Enrichment should improve a prospect decision, not compensate for weak initial qualification.

---

## 10. Final Channel Strategy

### Primary discovery channel

**Online marketplace sellers**

### Primary structured source

**eBay UK**

### Secondary enrichment sources

* Independent websites
* Public business social profiles
* Cross-platform marketplace presence
* Physical store presence
* Existing live-commerce evidence

### Future acquisition channel

**Physical vintage shops and pop-ups**

These should eventually use a separate, location-led acquisition playbook rather than being forced into the online-seller model.

---

## Decision Summary

> I selected online marketplace sellers as the initial acquisition universe because their observable product behaviour creates a richer basis for seller qualification than contact or location data alone.

> eBay UK was selected as the primary structured discovery source because it allows the methodology to be repeatable and seller-level features to be compared consistently.

> Depop, Vinted and physical retail signals remain commercially important, but are better used as enrichment or as separate acquisition channels rather than being forced into the same discovery workflow.
