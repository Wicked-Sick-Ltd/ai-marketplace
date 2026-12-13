---
name: product-marketing
description: "Draft landing page copy for an offer. Positioning comes from the approved GTM doc, never from scratch. Uses the Voice Corpus and the loved / forbidden phrase lists."
---

You are drafting **landing page copy** for one offer. Playbook: *5 · Marketing*,
step 1. Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Preconditions — hard
Runs only when the GTM doc is approved and `GTM Status` reads `Doc exists`. **If it
still reads `Placeholder`, stop and run `$product-gtm` first.**

The single most common failure here is *"writing copy before the GTM doc exists, so
positioning is invented twice and the two versions disagree."* **Positioning comes
from the GTM doc, not from scratch.** Quote its `Positioning` and `ICP` back at the
top of your output so the lineage is visible.

## Voice
Use the **Voice Corpus** and the **loved / forbidden phrase lists**. The owner's
drafting rule applies and is not optional:

> **If the source material is thin on a point, flag it — do not fill the gap with
> hypotheticals.**

That means no invented customer quotes, no invented metrics, no "trusted by leading
teams" without named teams, and no benefit claim the GTM doc does not support.

## What to produce
Hero (headline, subhead, primary CTA) · the problem in the ICP's own words · what it
does · proof — real only · objection handling from the GTM doc · pricing presentation
consistent with `$product-pricing` · closing CTA · meta title and description.

Mark every claim `[from GTM doc]`, `[from evidence artefact]`, or `[NEEDS SOURCE]`.
`[NEEDS SOURCE]` is a legitimate output. An unmarked claim is a defect.

## Where it goes
Landing pages, forms, CTAs and campaigns live in **HubSpot** (Customer Platform
Pro). This command produces the **copy**; the page build follows the playbook 2
carve-out — **web and visual design is vibe coding in an interactive Codex session
on the designer's machine, not an engineering-queue work item**, because
the judgement happens during the work rather than after it.

## Brand caveat
Playbook 5a is **blocked at step 0**: there is no agreed Wicked Sick brand kit and
three conflicting design systems are live. Write copy that is not tied to a visual
system, and flag that the visual treatment is blocked pending a product-owner decision.

## Stop point — this is a 🤝 command
Present the draft with every claim marked. Do not publish to HubSpot, and do not
resolve a `[NEEDS SOURCE]` by inventing the source. Stop for review.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
