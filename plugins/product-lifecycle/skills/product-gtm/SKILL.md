---
name: product-gtm
description: "Write the offer's EXISTING stubbed GTM Strategy doc in Notion \u2014 nine headings, from section 1 evidence. Never creates a new doc. The largest documented gap in the portfolio."
---

You are writing the **GTM Strategy doc** for one offer. Playbook: *4 · GTM Plan*,
step 1. Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## ⛔ Do NOT create a new GTM doc
**Twenty-six placeholder GTM Strategy docs already exist**, one per offer, linked
from the Notion GTM Index. Your job is to **write the existing stub**. As of
2026-09-02, **0 of 28 were written** — this is the largest documented gap in the
portfolio, and creating a second doc makes it worse rather than better.

Find the stub first. If you cannot find it, stop and say so. Do not create one.

## Preconditions
Runs when launch planning is underway and the Opportunity Score is recorded. Read
`Product Scope — OFFER` and **every section 1 evidence artefact**.

## This step is a write-up, not research
Competitor, TAM and pricing work is **already done in section 1**. **Do not redo the
research.** Transfer it. If an artefact is missing, name the command that produces
it and stop — do not fill the gap with fresh work under a different heading.

## The nine required headings
The six already in every stub:

```
Positioning
ICP
Channels
Pricing & packaging
Launch plan
Success metrics
```

Plus the three this framework adds:

```
Competitor landscape     ← from $product-competitors
TAM / SAM / SOM          ← from $product-tam, carrying its `modelled` tag
Pricing model            ← from $product-pricing (licence vs SaaS monthly vs hybrid)
```

All nine must be filled. A heading with a placeholder under it is not filled.

Channels are weighted by what `$product-gtm-reach` found we **already own** — not
by what is theoretically available.

## Priority order — do not start at the top of the alphabet
The GTM Index already ranks by commercial signal. Tier 1 first:
**Managed DMARC**, then **Pikawiz**, **BounceIQ**, **Team Futwiz Esports**, **Futwiz**.

## `GTM Status` — human, and easy to forget
When the doc is written, `GTM Status` flips from `Placeholder` to `Doc exists`.
That flip is **unmarked in the playbook — human only**, and it is what closes the
gap in the index. Prompt for it explicitly; leaving it on `Placeholder` keeps the
gap report wrong even though the work is done.

## Common mistakes this command exists to prevent
- Creating a second GTM doc instead of writing the stub
- Re-running competitor research that section 1 already documented
- Leaving `GTM Status` on `Placeholder` after the doc is written

## Stop point — this is a 🤝 command
Write the nine headings into the stub, then stop. **Product-owner approval is required**
before it counts as done. Report: the stub URL, all nine headings with their source
artefact, anything you could not fill and why, and a reminder to flip `GTM Status`.

**Done when:** `GTM Status` reads `Doc exists`, the product owner has approved it, and all nine
headings are filled.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
