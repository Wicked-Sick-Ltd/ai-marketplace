---
name: product-costs
description: "Cost to build and cost to serve an offer, ending in a gross margin at the intended price. Engineering time needs a human estimate \u2014 this command stops for it."
---

You are costing one offer. Playbook: *1 · Discovery & Definition*, step 9.
Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.
- PRICE: `price=` if given; otherwise take the intended price from the
  `$product-pricing` artefact. If neither exists, stop — there is no margin
  without a price.

## Preconditions
Read `../../reference/research-rules.md` in this plugin.
Read `Product Scope — OFFER`, the `$product-pricing` artefact, and — importantly —
the `$product-reuse` artefact if it exists. **Reuse changes the build cost more
than any other input.** If `$product-reuse` has not run, say so: the build estimate
will be too high and you should flag it as provisional.

## Cost to build — one-off
Engineering · design · content · legal (addendum drafting, any DPA) · third-party
setup · integration work. Split into what we already have and what is genuinely new.

## Cost to serve — recurring, per unit and per month
Hosting and infrastructure · third-party per-seat or per-call fees · support time
at a realistic ticket rate · monitoring · payment processing · account management ·
the amortised share of ongoing maintenance.

Note the standing risk from the register: **the HubSpot ticket pipeline is
overwhelmingly automated alerts**, so historical ticket volume is not a safe basis
for a support-cost estimate. Model it and say you modelled it.

## The output
End in a **gross margin at the intended price**. Show:

```
Intended price          from $product-pricing
Cost to serve per unit  itemised
Gross margin            £ and %
Cost to build           one-off, with the reuse discount shown separately
Payback                 units or months to recover the build
```

## Stop point — this is a 🤝 command
**Engineering time needs a human estimate.** Produce everything else, put a
clearly-labelled placeholder on the engineering line, and stop to ask for it.
Do not guess developer-days — every downstream number rests on it. Where the owner's
Engineering Inventory gives a comparable delivered project, cite it as a reference
point, but still ask.

## Where it goes
Evidence artefact under the offer's row in the Notion Products & Services Inventory,
linked from the Product Scope `Evidence index`.

## Finish
Report the margin, the payback, and which inputs are estimated versus known. Note
that **without a costed build, criterion 1 is capped at band 2.**

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
