---
name: register-hygiene
description: Check and repair the Products & Services Inventory — the register of everything Wicked Sick sells. Use when the user asks "is the register up to date", "what's missing from the register", "which offers have no owner", "what are we selling", "how many products do we have", "is this offer tracked", or when a register field looks wrong or contradictory. Knows the standing gaps, what each field is for, and why record completeness is the health measure. Reports contradictions rather than silently correcting them.
version: 0.1.0
---

# Register hygiene

The **Products & Services Inventory** (Notion) calls itself the single source of
truth for everything Wicked Sick sells. This skill checks whether that is true.

## Why this is not housekeeping

**Progress reads `Unknown` for every offer by design** — no milestone weights are
approved and the governing spec forbids inferring a percentage. So **record
completeness is the substitute metric**. Whether these fields are current *is* the
health measure.

A register nobody updates makes the dashboard **actively misleading rather than
merely incomplete**. That is the difference worth caring about: an empty field says
"unknown", a stale field says something false.

## The standing gaps — re-report until closed

These are known, and they are the ones that matter:

- **Six director-signed services have no register row** — Speaking & Workshops ·
  Fractional C-Suite · Community Advisory · Playtesting Solutions · PR & Marketing ·
  KPI Dashboards. All named in MSA Clause 4, all contractually live and
  revenue-generating, none in the register that claims to list everything sold.
- **Business Health Check is the reverse** — in the register but *not* named in the
  MSA, so it is being sold with no governing terms identified.
- **The register has no pricing field at all.** Not empty — absent from the schema.
  The source of truth for everything sold cannot store a price.
- **0 of 28 offers have a named owner** (costs 5 points on every score, deliberately).
- **Wiz Media has no tracking section** — 94% of group pipeline, 7 trading offers,
  zero lifecycle tracking.
- **Playwire concentration** — roughly £300,000 across both entities and the group's
  most important commercial relationship, reflected nowhere in the register.

## Adding an offer is a master-document change

Both contracts **enumerate what they cover** in Clause 4. An offer not named there
has **no governing terms**. So adding a row is not a product-team task — launching a
new offer requires **amending the master document, which is a director sign-off**.
Product Terms allow amendment on 30 days' notice.

**Propose a new row; never create one.**

## What to check per offer

**`Status`** — `New idea` → `In development` → `Live`. When an offer moves, the row
updates **the same day**. Check the claimed status against reality: a `Live` offer
should have terms, billing and a support route. Report contradictions; **do not
quietly correct a status you have inferred**.

**`Last Reviewed`** — the date a human last looked. Move it only when a review
actually happened (`$product-metrics`, a gate decision, a re-score). **Not because a
sync ran.** Otherwise the health measure becomes noise.

**`Asana Project`** — must point at the offer's `product:` project, **not** a `code:`
project. That is the wrong layer, and four rows had it wrong before it was caught.

**`GTM Status`** — `Placeholder` vs `Doc exists` must match whether the stub is
actually written. As of 2026-09-02, **0 of 28 were written** and 26 stubs exist.

**`Repos`** — relations rot. Check for duplicates and for links to deleted
Engineering Inventory rows; Managed DMARC had four entries for three repos, one of
them deleted. Also check the obvious asset isn't *missing* — `domain-scanner` was
unlinked from Managed DMARC despite being the most on-topic repo in the portfolio.

**The five score properties** — `Opportunity Score`, `Score Band`,
`Score Confidence`, `Score Version`, `Scored On` — must be internally consistent. A
band that doesn't match its number, or a score with no version, is a defect.

## Hard rules

- **Never invent a `Status`.** If reality is unclear, report the contradiction and
  leave the field alone.
- **The gap is the deliverable.** A hygiene run that finds problems and reports them
  clearly has succeeded. One that quietly tidies them has destroyed the evidence.
- Do not move `Last Reviewed` as a side effect of checking.

## Running it

`$product-register-sync` for a single offer, or `$product-register-sync all` for the
whole register. It is 🤖 and continuous — **"done when: never"**. Treat an
out-of-date `Last Reviewed` as a defect.

## Entity boundary

The group is two companies. **Wicked Sick Ltd is 5.7% of the pipeline; Wiz Media Ltd
is 94.3%.** A figure or an audience from one is not automatically the other's. Check
`Owning Entity` before aggregating anything.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
