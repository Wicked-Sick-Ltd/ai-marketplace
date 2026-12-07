---
name: opportunity-scoring
description: Decide whether an offer deserves investment, using the Wicked Sick Opportunity Score. Use when the user asks "should we build this", "is this worth investing in", "score this offer", "what's the opportunity score for X", "is there a market for this", "should we kill this product", or brings a new product idea for a go/no-go. Eight weighted criteria to 100, with evidence gates that make an unevidenced score impossible rather than optimistic. Explains the rubric, routes to the right /product-* commands, and refuses to produce a number the evidence does not support.
version: 0.1.0
---

# Opportunity scoring

The question this answers is **"should we build it at all"** — which is why the
scoring sits in section 1 of the lifecycle, before Build, not alongside the GTM
plan. Scoring after you have built something is an audit, not a decision.

## ⛔ Check this first
**The v1 weights are not signed off** (the product owners). You may compute and present
a **provisional** score, clearly labelled. **Do not write it to the register** until
sign-off. Amending weights later creates `v2` — historic numbers are never silently
rewritten.

## The score is designed to fail rather than guess

This is the part people find surprising, so lead with it. Each criterion has an
**evidence gate**. Missing evidence returns `unscoreable` **and a penalty** — it does
not fall back to a middling band. A number produced without evidence is worse than no
number, because it will be treated as real.

| # | Criterion | Wt | Evidence required | Produced by |
|---|---|---|---|---|
| 1 | Unit economics & path to profit | 20 | Costed build | `$product-costs` |
| 2 | Competitive position | 16 | **Documented search** | `$product-competitors` |
| 3 | Demand evidence | 14 | Named instances | `$product-demand` |
| 4 | TAM / SAM / SOM | 12 | Cited source or bottom-up model | `$product-tam` |
| 5 | GTM reach | 12 | Named channel | `$product-gtm-reach` |
| 6 | Pricing power & model fit | 11 | Competitor pricing **or** WTP evidence | `$product-pricing` |
| 7 | Suite leverage | 10 | — | judgement |
| 8 | Execution capacity | 5 | — | judgement |

Points = band ÷ 5 × weight.

## Criterion 2 is bidirectional — the counterintuitive one

**Finding no competitor scores the top band, not the bottom** — provided the search
is documented *and* criterion 3 evidences substitute behaviour. Absence of
competitors is ambiguous: either the search was inadequate, or the category doesn't
exist yet. The discriminator is whether the search is documented, not what it found.

```
5  New category, evidenced — documented search finds no direct competitor,
   AND documented substitute behaviour exists
4  Adjacent competitors only; nobody doing this specific thing
3  Fragmented; no dominant incumbent; room to differentiate
2  Crowded but differentiable on a named axis
1  Crowded; strong incumbent; differentiation thin
0  Dominant incumbent with lock-in; no credible wedge
–  Unscoreable — search not documented
```

Without a documented search, band 5 is unavailable. That is precisely what stops
internal enthusiasm claiming blue ocean.

## Why demand evidence exists as its own criterion

In an established category, competitor data proves demand. In a new category there
is no competitor data. **An empty field and an empty market look identical until you
ask what people do today instead.**

- *"They hack it with a spreadsheet and three tools"* → latent demand proven by
  behaviour. Strongest signal in the model.
- *"Nothing — they live with the problem"* → there is no market, however empty the
  field looks.

## Penalties — apply mechanically

| Condition | Effect |
|---|---|
| Competitor search not documented | Criterion 2 unscoreable, **−8** |
| Search documented, no competitor, **and** no substitute behaviour | Criterion 3 capped at band 1 |
| No costed build | Criterion 1 capped at band 2 |
| Owner unnamed | **−5** |
| Concept-only — no repo, no signed interest | **Total capped at 59** |

**No competitor pricing in a new category is explicitly not a penalty.** Score
criterion 6 on willingness-to-pay evidence instead.

## Bands and the confidence floor

```
80–100   Priority          fund and staff now
60–79    Build the case    close the named gaps, re-score in 30 days
40–59    Hold              park with a named review date
 0–39    Kill
```

**Band-80 gate:** confidence `High`, evidence present on every criterion weighted
≥ 12 (criteria 1–5), and zero penalties. Fail any of those and the score cannot
exceed 79 whatever the arithmetic says.

**A Low-confidence score authorises more research, never funding, regardless of the
number.** A `modelled` TAM caps criterion 4 confidence at Medium.

## How to run it

Evidence first, score last:

```
$product-scope <Offer>          the parameter file everything reads
$product-competitors <Offer>    ┐
$product-demand <Offer>         │
$product-tam <Offer>            ├ the evidence gates
$product-pricing <Offer>        │
$product-costs <Offer>          │
$product-gtm-reach <Offer>      ┘
$product-reuse <Offer>          before any build is scoped
$product-score <Offer>          computes; stops before the gate decision
```

Re-scoring from section 7 uses `$product-score <Offer> change-detection`, which reads
the previous score and reports what moved and why.

## Where it stops

`$product-score` is 🤝 — Codex computes and presents; **the gate decision
(Priority / Build the case / Hold / Kill) is a human approval** and is recorded and
dated by a person. The agent never records it.

## Two things that bite in practice

**Scoring before the evidence gates are done.** The number then means nothing, and
it is the single most common failure. If someone asks for a score on an offer with
no artefacts, produce the list of missing gates instead of a number.

**Trusting a two-year-old score.** The score is versioned and dated precisely so a
stale one is visible as stale. Re-score annually, or immediately on material market
change — a competitor launching, a pricing shift, a platform policy change.

## Where it is recorded

Five properties on the offer's row in the Notion **Products & Services Inventory**:
`Opportunity Score` · `Score Band` · `Score Confidence` · `Score Version` ·
`Scored On`. Appended to the Product Scope `Score history`, never overwritten.

Full rubric: the external team `Product Lifecycle Framework` (locate through connected Notion search) and the `⚖️ Opportunity Score`
task of every `product:` Asana project.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
