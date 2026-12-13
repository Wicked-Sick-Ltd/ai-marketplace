---
name: product-pricing
description: "Analyse the pricing model for an offer \u2014 perpetual licence vs SaaS monthly vs annual vs usage-based vs hybrid \u2014 and recommend one. In a new category, score on willingness to pay instead."
---

You are choosing a **pricing model** for one offer. Playbook: *1 · Discovery &
Definition*, step 8. Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Preconditions
Read `../../reference/research-rules.md` in this plugin.
Read `Product Scope — OFFER` and the `$product-competitors` artefact (for real
published prices). If the Product Scope says `Suite member`, the price must sit
coherently in the Suite ladder — flag it if the ladder is still undefined.

## The five models — assess each, then recommend one

| Model | Fits when |
|---|---|
| Perpetual licence | One-off value, low ongoing cost to serve, buyer prefers capex |
| SaaS monthly | Continuous value, low commitment barrier, churn is manageable |
| SaaS annual | Continuous value, high CAC to recover, predictable renewal |
| Usage-based | Cost to serve scales with volume and volume is measurable |
| Hybrid | A platform fee plus usage, or licence plus support subscription |

For each: what it would mean here, what it does to cash and to churn, and what it
demands of billing (which `$product-legal` and the Launch Planning playbook then
have to make real).

**Recommend exactly one**, with the reason, and name the runner-up and what would
switch you to it.

## No comparable pricing? Not a penalty.
If the category is new and no competitor price exists, **score on willingness to
pay instead** — what they pay today for the substitute `$product-demand` found.
This is explicitly *not* a penalty in the Opportunity Score. Say clearly that
criterion 6 is being scored on WTP evidence, and show that evidence.

## Hard rules
- Recommend a **price or a band**, not just a model. A model with no number cannot
  be costed against by `$product-costs`.
- Use real competitor prices only. Never approximate one to make a comparison work.
- Note VAT and that both master contracts are **B2B only, England and Wales**.

## Where it goes
Evidence artefact under the offer's row in the Notion Products & Services Inventory,
linked from the Product Scope `Evidence index`.

## Finish
Report the recommended model, the intended price, whether criterion 6 rests on
competitor pricing or WTP, and pass the intended price to `$product-costs` — which
needs it to produce a gross margin.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
