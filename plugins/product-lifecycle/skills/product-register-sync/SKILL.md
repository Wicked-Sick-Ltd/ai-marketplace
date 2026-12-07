---
name: product-register-sync
description: "Keep the Products & Services Inventory honest \u2014 `Status` and `Last Reviewed` current. Record completeness is the substitute metric for progress, so a stale row is a defect."
---

You are running **register sync**. Playbook: *6 · Live Ops & Updates*, step 5.
Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- SCOPE: an offer name from the user's arguments for this skill, or `all` for every row. Default: `all`.

## Why this is not housekeeping
**Progress reads `Unknown` for every offer by design** — no milestone weights are
approved and the governing spec forbids inferring a percentage. **Record
completeness is the substitute metric.** So whether these fields are current *is*
the health measure. A register nobody updates makes the dashboard **actively
misleading rather than merely incomplete**.

## What to sync
**`Status`** — `New idea` → `In development` → `Live`. When an offer moves,
**update the row the same day.** Check the claimed status against reality: a `Live`
offer should have terms, billing and a support route; an `In development` offer
should have a repo or a build in flight. Report contradictions — do not quietly
correct a status you have inferred.

**`Last Reviewed`** — the date a human last looked. Only move it when a review
actually happened (`$product-metrics`, a gate decision, a re-score). **Do not touch
it just because this command ran.** That would turn the health measure into noise.

Also verify, without changing them: `Asana Project` points at the offer's
`product:` project (**not** a `code:` project — that is the wrong layer, and four
rows had it wrong before), `GTM Status` matches whether the stub is actually
written, owner is named, and the five score properties are internally consistent.

## Report the gaps — the gap is the deliverable
Standing gaps to check for and re-report until closed:

- **Six director-signed services with no register row** — Speaking & Workshops,
  Fractional C-Suite, Community Advisory, Playtesting Solutions, PR & Marketing,
  KPI Dashboards. Named in MSA Clause 4; absent from the register that calls itself
  the single source of truth for everything sold.
- **Business Health Check** — the reverse: in the register, not named in the MSA,
  so it is being sold with no governing terms identified.
- **Wiz Media has no tracking section** — 94% of pipeline, zero lifecycle tracking.
- Offers with no named owner (costs 5 points on every score, deliberately).
- **Playwire concentration** — ~£300,000 across both entities, the group's most
  important commercial relationship, and nothing in the register reflects it.

## Hard rules
- **Never invent a `Status`.** If reality is unclear, report the contradiction and
  leave the field alone.
- Adding a **new offer row is not automatic** — an offer not named in Clause 4 of
  its master document has no governing terms, and adding one is a director
  sign-off. Propose; do not create.

## Finish — **done when: never. This section is continuous.**
**Treat an out-of-date `Last Reviewed` as a defect.** Report rows updated, rows
with contradictions, and the standing gaps still open.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
