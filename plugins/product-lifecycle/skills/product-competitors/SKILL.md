---
name: product-competitors
description: "Document the competitor search for an offer \u2014 terms, categories checked, what was ruled out, and each named competitor's actual pricing. Evidence gate for criterion 2 of the Opportunity Score."
---

You are running the **competitor search** for one offer. Playbook: *1 · Discovery &
Definition*, step 5. Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Preconditions
Read `../../reference/research-rules.md` in this plugin — geography, UK sources, price
dating, third-party claims, source tiers and currency all live there.

Read `Product Scope — OFFER` first. If it does not exist, stop and tell me to run
`$product-scope` — nothing starts before the scope exists.

## Step 0 — which layer do we compete in? Get this wrong and the rest is wasted.
Read the register row's **`Type`**. `Service` means we compete with the **MSP /
agency layer**, not the vendor platforms — and where we resell a vendor, **that
vendor is a supplier, not a competitor**; capture its partner rate card as a cost
input for `$product-costs`. `SaaS`/`Product` means the vendor layer. Both means
both, reported separately and labelled.

State the layer you searched before you list anything. A dry run against Managed
DMARC (a `Service`) without this step returned thirteen SaaS platforms we do not
compete with, and missed the one UK MSP selling the identical service.

## The deliverable is the *search*, not the *list*
Criterion 2 of the Opportunity Score is **bidirectional**: finding no competitor
scores the **top band**, but only if the search is documented *and*
`$product-demand` evidences substitute behaviour. Without a documented search,
criterion 2 is **unscoreable and costs a −8 penalty**. So the artefact must record:

```
Search terms used         every term, verbatim
Adjacent categories       what you checked next to the obvious one
Substitute categories     what people might use instead
Where you looked          named sources, not "the web"
What you ruled out        and why — the discriminating reason
Named competitors         for each: what they do, who they sell to, and
                          their ACTUAL published pricing, each price carrying
                          an observation date and source
```

**Adjacent vs substitute, so runs are comparable across the 28 offers.**
*Adjacent* = solves a neighbouring problem for the same buyer (an email gateway
where we sell DMARC). *Substitute* = solves **this** problem another way,
including for £0 (Cloudflare's free DMARC management, doing it in-house).
Check **at least three** of each and name them even when you rule them out.
**Free tiers and platform-bundled tooling are always substitutes** — they are
what caps the addressable share in `$product-tam`.

**Stop when** three further searches add no new named competitor. Say that you
reached that point, or say you stopped early and why.

## Hard rules — read twice
- **Never invent or approximate competitor data.** If a price is not published,
  write `not published` and say where you looked for it. A plausible-looking
  invented number is worse than a gap, because it will be scored.
- **An empty result is a real result.** Say "no direct competitor found" plainly
  and show the search that establishes it. Do not pad the list with adjacent
  players to look thorough.
- If the search was thin — time-boxed, paywalled sources, a language barrier —
  say so. The confidence rating downstream depends on you being honest here.

## Where it goes
An evidence artefact under the offer's row in the Notion **Products & Services
Inventory**, linked from the `Evidence index` of the Product Scope.

## Finish
Report: number of named competitors, whether pricing was found for each, your
honest read on search completeness, and the band you think criterion 2 lands in —
**with the caveat that band 5 requires `$product-demand` to pass**. Do not score.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
