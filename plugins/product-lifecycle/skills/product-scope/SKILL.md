---
name: product-scope
description: "Create the `Product Scope \u2014 <Offer>` page under an offer's register row. The parameter file every later product-lifecycle command reads. Nothing else starts until it exists."
---

You are creating the **Product Scope** for one offer. Playbook: *1 · Discovery &
Definition*, step 1. Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask which offer and stop.

## Preconditions
An offer row must already exist in the Notion **Products & Services Inventory**.
Find it. If there is no row, stop and say so — the register is the index of record
and a scope page without a row is orphaned.

If `Product Scope — OFFER` already exists under that row, **read it and offer to
update it**. Do not create a second one.

## What to produce
A Notion page titled exactly `Product Scope — <Offer>`, created **as a child of the
offer's row** in the Products & Services Inventory. It is the parameter file every
later prompt reads, so the headings are fixed:

```
Offer definition       one-line description, and what it is not
Product owner          named human — leave "UNNAMED" if not yet decided
Entity                 Wicked Sick Ltd | Wiz Media Ltd
Audience / ICP         mirrors the register's `Audience` field
Suite vs standalone    Suite member | Standalone | UNDECIDED
Billing & payments     which system charges for this offer
Support intake         where customer issues arrive
Monitoring & alerting  what watches it once live
Evidence index         links to each artefact as later commands produce it
Score history          score · band · confidence · version · date, appended never overwritten
```

Fill what the register and existing docs already tell you. **Leave anything unknown
as `UNKNOWN` with a one-line note on what would settle it** — do not invent values,
and do not quietly omit a heading.

## Hard rules
- **`Product owner` is human-only.** You may propose a candidate; you may not
  assign. An offer with `UNNAMED` here loses 5 points on the Opportunity Score,
  deliberately — say so in the page.
- **`Suite vs standalone` is a `consult-twin`-assisted human call** (playbook 1
  step 11). If it is `UNDECIDED`, record that; `$product-legal` and the Graphics &
  Brand playbook both hard-stop on it.
- No secrets in the page. Credentials resolve at runtime from 1Password.

## Finish
Report the page URL, which headings are `UNKNOWN`, and the single next command
(usually `$product-competitors`). Do not run it — wait for me.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
