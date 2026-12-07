# Shared research rules

Every evidence-gathering command in this plugin follows these. They exist because a
dry run of `$product-competitors` and `$product-tam` against **Managed DMARC** on
2026-09-02 produced good output only because a human supplied context the commands
did not ask for. These rules put that context in the commands.

Read this file before running any of: `$product-competitors` · `$product-demand` ·
`$product-tam` · `$product-pricing` · `$product-gtm-reach` · `$product-costs`.

---

## 1. Determine the competitive layer first

**The single most important rule.** Wicked Sick both **resells vendor platforms** and
**sells managed services on top of them**. These are different markets with different
competitors, buyers and prices.

Read the register row's **`Type`** field:

| `Type` | You compete in | Example: Managed DMARC |
|---|---|---|
| `Service` | The **MSP / agency / consultancy layer** — firms selling the same outcome to the same buyer | UK MSPs reselling Sendmarc or EasyDMARC |
| `SaaS` / `Product` | The **vendor platform layer** | EasyDMARC, Valimail, Red Sift |
| Both | Both, **reported separately and labelled** | — |

Getting this wrong is not a small error. Run without it, `$product-competitors` on
Managed DMARC returns thirteen SaaS platforms Wicked Sick does not compete with and
misses the one UK MSP selling the identical service at a published price.

**Where we resell a vendor, that vendor is a supplier, not a competitor.** Say so
explicitly, and record its partner/MSP rate card as a **cost input**, not a rival price.

## 2. Geography — the same constraint for every command

**Primary market: the United Kingdom.** Both master contracts are **England & Wales**
and **B2B only**. Model the UK; note international only where it changes the picture.

## 3. UK sources are not optional

Do not improvise around it — work these deliberately:

- **G-Cloud / Crown Commercial Digital Marketplace** — the one place in the UK where
  suppliers **must publish prices**. Always check it. It is often the only hard GBP
  figure available.
- **Vendor partner directories** — the reliable way to find the UK MSP layer, which
  US-biased search will not surface.
- **Companies House** — for who a UK competitor actually is.
- **UK trade press and the vendor's own UK pages.**

If UK discovery was thin, **say so and say why**. A thin search honestly reported is
usable; a thin search presented as complete is not.

## 4. Every price carries an observation date

Format: `£55/month (observed 2026-09-02, birminghamtelecom.co.uk)`. Prices move.
An undated table rots invisibly and is quietly wrong within a quarter.

## 5. Third-party price claims are labelled, never promoted

A competitor's published claim about a *rival's* price (Red Sift stating Sendmarc is
"from $39/month") is **not a published price**. Report it, attribute it, and mark it
`third-party claim`. It may never be used as the sourced figure for criterion 6.

## 6. Source quality — state the tier

| Tier | What | Treat as |
|---|---|---|
| **A** | Government statistics, regulators, the vendor's own published price | Sourced. Cite it. |
| **B** | Named industry research **with a stated methodology** | Sourced, with the methodology named |
| **C** | Syndicated market-research reports with **no stated methodology** | Cite if nothing better exists, and **say the methodology is absent** |
| **D** | Comparison sites, affiliate pages, undated aggregators | Not a source. Use only to locate a canonical URL. |

Most "market size" figures are tier C. Naming the tier is what stops a research-mill
number sitting next to an ONS number as though they were equivalent.

## 6b. Apollo enrichment — read it from HubSpot, never call it

Apollo is a B2B contact and company index used to enrich the CRM. **The integration
lives in HubSpot and runs there.** Commands read the enriched HubSpot properties;
**no command ever calls the Apollo API.**

That is a deliberate boundary, not a limitation. Apollo bills by credit — 1–9 per
person, 10 records per bulk call, so the 19,548 HubSpot contacts are roughly 1,955
calls and 19k–175k credits. **Running enrichment is a spend decision and belongs with
a person**, via the Asana task `🤝 Apollo enrichment — check segment coverage in
HubSpot`. Codex reports coverage; a human decides whether to spend.

**Use the enriched fields for** segment sizing in `$product-icp`, the population
input in `$product-tam`, and enumerating a named group (a trade body's members, a
named partner's customers).

**Never use them for** criterion 5 in `$product-gtm-reach`. Enriched contacts are a
list we could work, not a channel we own, and letting them count as reach inflates
that criterion on every offer at once.

Four rules whenever an enriched figure appears:

1. **State the filter set** — titles, headcount band, sector, geography — so the
   number can be re-run and argued with. An unstated query is unfalsifiable.
2. **Report coverage alongside the count.** If a large share of records have the
   enriched fields blank, the segment looks smaller than it is. An uncovered count
   is a floor, and must be labelled one.
3. **A count is a population, not a market.** It caps the population input. The
   attach rate still needs its own evidence.
4. **Say when coverage looks thin.** Apollo's UK SME data is weaker than its US
   enterprise data. A suspiciously low count for a segment you'd expect to be well
   populated is a data-quality finding, not a market finding.

If enrichment has not run, say so and fall back to ONS / DBT business-population data
with an explicit attach-rate assumption. Never present a modelled count as a queried
one.

## 7. Currency

Quote every figure **in the currency its source published**. Do not convert. Where you
model, **model in GBP from GBP-denominated inputs only**. If you must mix, state the
rate and its date.

## 8. Output destination

Unless the command says otherwise: an evidence artefact **under the offer's row** in
the Notion **Products & Services Inventory**, linked from the Product Scope
`Evidence index`. **Never overwrite an existing artefact** — append and date.

## 9. Report what the register cannot hold

If research produces a fact the register has no field for, **say so in the finding**.
The Managed DMARC dry run found a £55/month UK comparable and discovered the
Inventory has **no pricing field at all** — that gap is more useful than the price.
