# Methodology

## 1. Research Flow

This project uses observable marketplace behaviour to identify potentially high-value UK vintage sellers and assess which marketplace growth proposition may be most relevant to them.

The analysis follows this sequence:

**Discovery taxonomy → eBay listing collection → listing-level discovery audit → seller aggregation → seller inventory enrichment → seller qualification → feature engineering → seller maturity assessment → growth-opportunity scoring → human validation → cohort comparison → beachhead recommendation**

The primary unit of analysis is the **seller**, not the listing.

Listings are used as observable evidence to discover sellers and understand their selling behaviour.

A relevant listing does **not** automatically imply a qualified commercial seller.

---

## 2. Discovery Cohorts

Three discovery cohorts are used:

1. **Y2K / 2000s Womenswear**
2. **Vintage Sports & Streetwear**
3. **Sneakers**

These cohorts were selected because they represent distinct resale and merchandising behaviours while remaining observable through marketplace listing data.

The cohorts are discovery lenses rather than mutually exclusive product categories.

A listing or seller may therefore be relevant to more than one cohort.

---

## 3. Query Taxonomy

Search queries are organised in `config/queries.csv`.

Queries represent **discovery strategies**, not a complete product taxonomy.

Each query contains:

* query ID
* cohort
* query type
* search query
* expected signal
* anticipated noise
* candidate exclusion terms
* active status

Query types include:

* Brand
* Product
* Model
* Theme

Different query types are retained so that their effectiveness in discovering commercially relevant sellers can later be compared.

---

## 4. Initial Data Collection

The initial discovery dataset is collected from eBay UK.

For each search query, listing-level observations include available fields such as:

* Query ID
* Search query
* Search rank
* Listing ID
* Listing title
* Price
* Condition
* Category
* Seller username
* Seller account type
* Seller feedback score
* Seller feedback percentage
* Item location

The initial smoke test uses a deliberately small sample before scaling to the complete query set.

Raw search hits are preserved before deduplication so that query overlap can be analysed.

---

## 5. Listing-Level Discovery Audit

The first manual review assesses whether each listing is useful for discovering a potentially relevant vintage seller.

Listings are labelled:

* **RELEVANT**
* **BORDERLINE**
* **NOISE**

The purpose is not to determine whether each item belongs to a narrow apparel taxonomy.

For example, vintage bags, sunglasses, jewellery or footwear may remain relevant because they form part of a vintage fashion seller's assortment.

The central question is:

**Is this listing useful for discovering a potentially commercially relevant vintage/resale seller?**

Examples of likely noise include unrelated branded objects, incorrectly matched products or results that provide little evidence of the target seller universe.

A listing labelled as noise does not automatically disqualify its seller.

Where appropriate, the seller may still proceed to seller-level qualification.

---

## 6. Data Cleaning

Cleaning is performed separately from commercial qualification.

The process includes:

* standardising missing values
* normalising numeric fields
* preserving original listing IDs
* identifying duplicate search hits
* identifying listings surfaced by multiple queries
* identifying sellers surfaced by multiple queries

Raw search-hit data is retained so that discovery provenance is not lost.

A separate unique-listing dataset may later be created for listing-level analysis.

---

## 7. Listing Classification

After the discovery strategy is validated, listings may be classified using a multi-dimensional taxonomy.

Potential dimensions include:

* product family
* product type
* brand
* era
* aesthetic
* style
* model

Classification is multi-label where appropriate.

For example, an Adidas 2000s capri pant listing may simultaneously carry:

* Adidas
* Sportswear
* 2000s
* Y2K

Cohort relevance is therefore not forced into a single mutually exclusive label.

---

## 8. AI Usage Policy

AI may be used as a **text interpretation assistant**, not as the final commercial decision-maker.

Potential AI-assisted tasks include:

* interpreting ambiguous listing titles
* extracting brand, product, era and aesthetic signals
* assigning candidate multi-label taxonomy classifications
* summarising seller-level evidence
* generating concise explanations of potential GTM opportunities

AI will not independently determine:

* final seller qualification
* Seller Maturity Score
* Live Commerce Fit
* Inventory Sourcing Fit
* seller intent
* final beachhead cohort

AI must not infer facts that are not observable in the available evidence.

Python remains the source of truth for numerical calculations and deterministic scores.

Human judgement remains the source of truth for commercial interpretation.

---

## 9. AI Validation

AI-generated classifications will be validated against a manually reviewed sample.

Where dataset size allows, at least 50 AI-classified listings will be manually reviewed.

Validation will examine:

* classification accuracy
* common error types
* ambiguous cases
* false positives
* false negatives

Material weaknesses identified through validation will be documented before classifications are used downstream.

---

## 10. Seller Aggregation

Listing-level data is aggregated to the seller level.

Potential seller-level features include:

* number of observed listings
* number of discovery queries matched
* number of query types matched
* number of cohorts matched
* median observed price
* price range
* brand breadth
* product breadth
* cohort relevance
* repeated appearances across discovery queries

This stage describes the seller based on the listings observed during discovery.

It does not yet assume that the seller is a professional or commercially mature reseller.

---

## 11. Seller Inventory Enrichment

A relevant discovery listing is not sufficient evidence that a seller operates as a commercial vintage reseller.

Therefore, sellers passing initial discovery are subject to a second-stage inventory review.

Where technically and legally available, additional active listings from the same seller are collected to understand the seller's broader marketplace behaviour.

Seller-level enrichment focuses on signals such as:

* active inventory depth
* proportion of inventory relevant to vintage/resale fashion
* repeated brands, categories, eras or aesthetics
* breadth of assortment
* evidence of repeated stock-style selling behaviour
* generalist versus specialist selling pattern

External public enrichment may later include:

* independent website
* Instagram or TikTok presence
* other resale marketplace presence where legitimately identifiable
* physical shop evidence
* existing live-commerce activity
* publicly available business contact information

External enrichment is performed only for higher-priority sellers rather than for every discovered seller.

283 candidate sellers were selected for enrichment. Target-category inventory was successfully retrieved for 275 sellers, producing 11,492 listing observations; 197 sellers reached the 50-listing sample cap, while 8 returned no active listings within the target category.

---

## 12. Seller Qualification

Seller qualification is explicitly separated from listing relevance.

The qualification question is:

**Does this seller behave like a commercially meaningful vintage/resale seller rather than someone occasionally selling personal items?**

Primary qualification evidence includes:

### Inventory Depth

Does the seller appear to maintain meaningful active inventory rather than only a small number of isolated listings?

### Target Assortment Concentration

What proportion of the seller's observable assortment appears relevant to vintage, resale fashion or the selected discovery cohorts?

### Assortment Consistency

Are there repeated patterns in:

* brands
* eras
* product categories
* aesthetics
* models

that suggest deliberate sourcing or merchandising?

### Reseller Behaviour

Does the seller appear to replenish and merchandise stock in a repeatable way, rather than simply clearing personal possessions?

Seller qualification will initially remain rule-based and auditable.

Exact thresholds will be determined only after the distribution of seller-level inventory features has been reviewed.

---

## 13. Seller Maturity Score

Seller Maturity measures the observable sophistication and scale of a seller's marketplace operation.

The score will prioritise behavioural evidence rather than account metadata alone.

### Core signals

* active inventory depth
* vintage/resale assortment concentration
* assortment consistency
* repeat reseller behaviour

### Supporting signals

* seller account type
* feedback score
* feedback percentage

Seller account type and feedback metrics are treated as supporting context rather than primary evidence of commercial maturity.

For example:

A seller with thousands of feedback interactions but predominantly unrelated personal or household listings should not automatically receive a high maturity score.

Conversely, a seller registered as an individual may still demonstrate strong commercial reseller behaviour through a deep, coherent and repeatedly merchandised vintage assortment.

Exact scoring thresholds and weights are not fixed in advance.

They will be established after exploratory analysis of the seller population and documented before final scoring.

---

## 14. Live Commerce Fit

Live Commerce Fit estimates how suitable a seller appears for a live-commerce growth proposition.

Potential observable features may include:

* sufficient inventory depth
* visually distinctive assortment
* product storytelling potential
* repeated product drops
* category or aesthetic specialisation
* product variety suitable for a live session
* evidence of audience/community presence where available
* existing social or live-selling behaviour

The score represents **fit or readiness**, not actual seller intent.

---

## 15. Inventory Sourcing Fit

Inventory Sourcing Fit estimates whether a seller may benefit from access to additional wholesale or resale inventory.

Potential signals may include:

* evidence of active reseller behaviour
* relatively narrow observable inventory
* coherent category or aesthetic focus
* signs of repeat merchandising
* growth-stage seller characteristics
* existing sourcing or wholesale-related signals where observable

The score represents a potential commercial fit rather than evidence that the seller is actively seeking inventory.

---

## 16. Reachability

Where public data permits, seller reachability may be assessed separately.

Potential signals include:

* public business contact information
* independent website
* Instagram or TikTok presence
* marketplace business profile
* other publicly identifiable commercial channels

Reachability is treated separately from seller quality.

A commercially attractive seller should not receive a lower core qualification score solely because direct contact information is difficult to locate.

---

## 17. Data Confidence

Data Confidence captures how much observable evidence exists for each seller assessment.

Possible factors include:

* number of observed listings
* amount of seller inventory reviewed
* consistency of signals
* presence of external evidence
* completeness of seller metadata

Data Confidence is distinct from **Classification Confidence**.

Classification Confidence answers:

**How confident are we that the listing was classified correctly?**

Data Confidence answers:

**How much evidence do we have to make a seller-level assessment?**

---

## 18. Human Validation

Human review is applied at multiple stages.

### 1. Discovery Relevance Validation

The initial smoke-test listings are manually reviewed as:

* Relevant
* Borderline
* Noise

This establishes an initial ground-truth dataset for validating future automated or AI-assisted classification.

### 2. Seller Qualification Validation

A sample of sellers will be manually reviewed to determine whether the qualification logic correctly distinguishes:

* casual/private sellers
* generalist second-hand sellers
* emerging resellers
* commercially meaningful vintage sellers

Particular attention will be paid to false positives where a highly relevant listing belongs to an otherwise non-commercial seller.

### 3. Top-Ranked Prospect Validation

Approximately the top 20 seller prospects will be manually labelled:

* Qualified
* Borderline
* Not qualified

Top-rank precision will then be assessed.

### 4. Growth-Opportunity Validation

High Live Commerce Fit and Inventory Sourcing Fit sellers will be manually reviewed to identify obvious false positives or misleading signals.

---

## 19. Cohort Comparison

The three discovery cohorts will be compared using seller-level outcomes rather than listing volume alone.

Potential comparison measures include:

* unique sellers discovered
* qualified seller yield
* proportion of commercially mature sellers
* median seller maturity
* Live Commerce Fit distribution
* Inventory Sourcing Fit distribution
* reachability
* data confidence
* query efficiency
* query overlap

A cohort generating many listings but few qualified sellers may therefore be less attractive than a smaller cohort with a higher qualified-seller yield.

---

## 20. Beachhead Recommendation

The final beachhead cohort will be selected based on evidence from the seller-level analysis.

The recommendation will consider:

* qualified seller density
* observable commercial maturity
* growth-opportunity fit
* acquisition practicality
* reachability
* confidence in the available data

The initial hypothesis is that Y2K / 2000s Womenswear may emerge as the strongest beachhead.

This remains explicitly falsifiable.

The final recommendation may favour another cohort if the observed seller data supports it.

---

## 21. Limitations

Key limitations include:

* marketplace listings provide only a partial view of seller activity
* active inventory does not equal sales volume
* seller feedback is not a direct measure of current commercial scale
* private account status does not necessarily indicate casual selling
* public marketplace data cannot reliably reveal seller intent
* sellers may operate across multiple platforms under different identities
* query results reflect marketplace search ranking as well as underlying supply
* vintage terminology is inconsistently applied by sellers
* seller activity observed at one point in time may not represent long-term behaviour

For these reasons, outputs are framed as evidence-based qualification and fit estimates rather than claims about seller intent or business performance.

---

## 22. Methodology Changes

Material changes to the methodology are documented rather than silently incorporated after observing the data.

For each change, the following are recorded:

* original assumption
* observed issue
* revised decision
* reason

### Change 001 — Seller Qualification

**Original assumption**

Seller account type, feedback score and listing-level relevance could provide useful early indicators of seller maturity.

**Observed issue**

Initial smoke-test review showed that a highly relevant vintage listing may belong to a casual individual seller. High feedback scores also do not necessarily indicate that the seller operates a specialised or commercially meaningful vintage resale business.

**Revised decision**

Listing relevance and seller qualification are treated as separate analytical stages.

Seller qualification will prioritise the seller's broader observable assortment, including inventory depth, target assortment concentration, assortment consistency and evidence of repeat reseller behaviour.

Seller account type and feedback metrics remain supporting signals only.

**Reason**

The revised approach better reflects the actual commercial question: identifying sellers worth prioritising for marketplace acquisition, rather than simply identifying relevant vintage listings.

### Change 002 — Y2K Product Query Refinement

**Original assumption**

`Y2K corset` was expected to provide a useful product-led discovery query for Y2K womenswear sellers.

**Observed issue**

The initial smoke test returned only 50% relevant listings. A large share of noise came from modern products using "Y2K" as an aesthetic or marketing keyword rather than representing genuine vintage inventory.

**Experiment**

Two alternative queries were tested using 20 results each:

- `vintage Y2K corset`: 85% relevant rate, 85% seller yield
- `2000s vintage corset`: 100% relevant rate, 75% seller yield

The original `Y2K corset` query produced a 50% relevant rate and 90% seller yield.

**Revised decision**

`vintage Y2K corset` was selected as the active query.

**Reason**

It provided the strongest balance between discovery precision and seller breadth, improving relevance substantially while retaining most of the original seller yield.

### Change 003 — Seller Inventory Enrichment Scope

**Original assumption**

Broader active inventory could be retrieved for each candidate seller and used to estimate the proportion of the seller's total assortment relevant to vintage/resale fashion.

**Observed issue**

The eBay Browse API supports seller filtering, but its search endpoint requires an independent search anchor such as a keyword or category. A seller filter alone cannot be used to retrieve a seller's complete marketplace inventory.

**Revised decision**

Seller enrichment will use broad target-relevant eBay category branches combined with the seller filter. Up to 50 recent listings per candidate seller will be sampled.

The resulting features will measure target-category inventory depth and assortment consistency rather than claiming to represent the seller's complete eBay inventory.

Top-ranked sellers will subsequently receive manual profile validation to distinguish specialist resellers from broader generalist sellers.

**Reason**

This preserves a repeatable API-based enrichment process without introducing keyword bias or overstating the completeness of the available seller inventory data.