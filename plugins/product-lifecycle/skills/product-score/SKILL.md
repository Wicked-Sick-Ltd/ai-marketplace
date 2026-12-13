---
name: product-score
description: "Compute the Opportunity Score \u2014 eight criteria to 100, with evidence gates, penalties and a confidence floor. Returns `unscoreable` rather than guessing. Also the re-score path from section 7."
---

You are computing the **Opportunity Score v1**. Playbook: *1 · Discovery &
Definition* step 13, and *7 · Ongoing Build & Upgrades* step 4 (re-score).
Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.
- CHANGE_DETECTION: yes if the words `change-detection` appear. In that mode, read
  the previous score from the register first and report **what changed and why**
  alongside the new number.

## ⛔ Blocked until weights are signed off
Weights below are **v1, awaiting sign-off from the product owners**. If sign-off has
not happened, you may compute and present a **provisional** score — clearly labelled
as such — but **do not write it to the register**. Amending weights later creates
`v2`; historic numbers are never silently rewritten.

## Preconditions — the evidence gates
Read `Product Scope — OFFER` and every evidence artefact. **This command is designed
to fail rather than guess.** If a gate is missing, return `unscoreable` for that
criterion and apply the penalty. Do not estimate a band from context.

## Criteria and weights — v1, sum to 100

| # | Criterion | Wt | Evidence required |
|---|---|---|---|
| 1 | Unit economics & path to profit | 20 | Costed build (`$product-costs`) |
| 2 | Competitive position | 16 | **Documented search** (`$product-competitors`) |
| 3 | Demand evidence | 14 | Named instances (`$product-demand`) |
| 4 | TAM / SAM / SOM | 12 | Cited source or bottom-up model (`$product-tam`) |
| 5 | GTM reach | 12 | Named channel (`$product-gtm-reach`) |
| 6 | Pricing power & model fit | 11 | Competitor pricing **or** WTP evidence |
| 7 | Suite leverage | 10 | — |
| 8 | Execution capacity | 5 | — |

Each criterion scores band 0–5; **points = band ÷ 5 × weight**.

## Criterion 2 — bidirectional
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

## Penalties — apply mechanically, do not exercise mercy

| Condition | Effect |
|---|---|
| Competitor search not documented | Criterion 2 unscoreable, **−8** |
| Search documented, no direct competitor, **and** no substitute behaviour | Criterion 3 capped at band 1 |
| No costed build | Criterion 1 capped at band 2 |
| Owner unnamed | **−5** |
| Concept-only — no repo, no signed interest | **Total capped at 59** |

**No competitor pricing in a new category is explicitly NOT a penalty.** Score
criterion 6 on willingness-to-pay evidence instead.

## Bands
```
80–100   Priority          fund and staff now
60–79    Build the case    close the named gaps, re-score in 30 days
40–59    Hold              park with a named review date
 0–39    Kill
```

**Band-80 gate:** `minConfidence: high`, evidence present on every criterion
weighted ≥ 12 (criteria 1, 2, 3, 4, 5), and **zero penalties**. If any of those
fail, the score cannot exceed 79 regardless of the arithmetic.

## Confidence
`High` / `Medium` / `Low` by evidence coverage. **A Low-confidence score authorises
more research, never funding, regardless of the number.** A `modelled` TAM caps
criterion 4 confidence at Medium.

## Show your working
Present a table: criterion · band · why that band · the evidence artefact · points.
Then penalties, then total, then band, then confidence. The arithmetic must be
checkable by hand.

## Where it goes
Five properties on the offer's row in the Notion **Products & Services Inventory**:
`Opportunity Score` · `Score Band` · `Score Confidence` · `Score Version` ·
`Scored On`. Append to the Product Scope `Score history` — never overwrite it.

## Stop point — this is a 🤝 command
Present the score. **The gate decision — Priority / Build the case / Hold / Kill —
is a human approval and is not yours to record.** Recommend, then stop. Once I
decide, the decision is recorded and dated by me.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
