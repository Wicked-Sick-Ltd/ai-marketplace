---
name: product-tam
description: "Size the market for an offer \u2014 TAM / SAM / SOM. Cite a source where one exists; in a new category build bottom-up (population \u00d7 frequency \u00d7 price) and tag it `modelled`."
---

You are sizing the market for one offer. Playbook: *1 · Discovery & Definition*,
step 7. Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Preconditions
Read `../../reference/research-rules.md` in this plugin — geography (UK, B2B, England &
Wales), UK sources, currency, and the **A–D source tiers** all live there. State the
tier of every figure you cite.

Read `Product Scope — OFFER` (for the ICP and entity) and the
`$product-competitors` artefact.

## Two modes — pick one and label it

**Sourced.** A published figure from a named analyst, trade body or regulator.
Record the source, its date, its methodology if stated, and how well its definition
matches our offer. A number for an adjacent market is not our TAM — say so.

**Modelled.** No comparable source exists. Build bottom-up. **Pick the formula that
matches how the offer is sold:**

```
One-off / project:   population × frequency × price
Subscription:        population × attach rate × ARPU        (frequency is
                     structurally 1 and tells you nothing — do not pad with it)
```

**Where the population comes from.** If `$product-icp` has run, take the population
from its segment count — read out of Apollo-enriched **HubSpot** properties, never
from the Apollo API — and carry the filter set and the coverage figure with it. A
stated query beats a modelled figure. Otherwise fall back to ONS / DBT
business-population data with an explicit attach rate. **A segment count sizes the
population only.** It is not demand, and the attach rate still needs its own evidence.

For a subscription also state **churn** and therefore expected customer lifetime.
Show every input, where it came from, its source tier, and the arithmetic. **Tag the
artefact `modelled`.** A modelled TAM caps criterion 4's confidence at **Medium** —
that is by design, not a defect.

## Definitions — keep them separate
- **TAM** — everyone who could ever buy this
- **SAM** — the slice we can serve given entity, geography, language, licensing
- **SOM** — the slice we can realistically win in the planning horizon, given the
  channels `$product-gtm-reach` finds we already own

Most numbers go wrong at SAM→SOM. Be conservative there and say what you assumed.

**SOM has a fixed unit and horizon so runs are comparable:** report **revenue in
GBP, at year 1 and year 3**, splitting recurring from one-off. Also report the
**client count** behind each.

**For a service, SOM is capacity-bound, not demand-bound.** Model the ceiling:
delivery hours per client per month, onboarding hours per new client, and the
billable hours we actually have. Onboarding is usually the real bottleneck. A SOM
that ignores capacity is a wish.

## Cost and margin — the number that decides it
A market size cannot answer "should we invest". **Always include:**

- **What it costs us to deliver** — for a resold platform, the **vendor's partner /
  MSP rate card**. That is almost never published: if it isn't, say so and name
  getting it as the next action, because it is more decision-relevant than the
  whole TAM.
- **Gross margin at the intended price**, or an explicit statement that margin is
  unknowable from public sources and why.

Hand this to `$product-costs` rather than duplicating its work — but never return a
TAM with no cost line at all.

## Hard rules
- **Never present a modelled figure as sourced.** The tag is load-bearing.
- Show the arithmetic inline so it can be checked and re-run when an input changes.
- If the honest answer is "cannot be sized with available data", say that and name
  what would settle it. An unscoreable criterion beats a fabricated one.

## Where it goes
Evidence artefact under the offer's row in the Notion Products & Services Inventory,
linked from the Product Scope `Evidence index`.

## Finish
Report TAM / SAM / SOM, the mode (`sourced` or `modelled`), the single assumption
the number is most sensitive to, and your confidence.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
