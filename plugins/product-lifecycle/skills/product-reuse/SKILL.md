---
name: product-reuse
description: "Query the Engineering Inventory Reusable Components view, product-lifecycle docs, earlier specs and GitHub for modules or flows that can be reused. Must run BEFORE any build is scoped, and before designing any new pipeline, flow, process or tool."
---

You are running the **module reuse check** for one offer, or the **prior-work check** for a new process. Playbook: *1 · Discovery &
Definition*, step 12. Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- OFFER: the offer name, or the pipeline, flow or tool being designed, from the user's arguments for this skill. If empty, ask and stop.

## Why this runs before Build
The most-cited failure mode in the playbooks is *"Skipping step 12 and rebuilding
something the product owner already has."* This is the spec §9 module reuse gate. It must
complete **before any build is scoped** — running it after is an audit, not a gate.

## Processes count too, not just code
Run this before designing any new pipeline, intake flow, routine-driven process, dashboard or bot workflow, not only before writing code. Earlier misses: an ideas pipeline was designed alongside an existing product-lifecycle flow, and a connector was nearly rebuilt when one was already live. Before proposing a design:
1. Search the owner's **product-lifecycle / playbook pages in Notion** (stages, gates, decision points) and any pages written by product owners about the same flow.
2. Search the **Engineering Inventory** for live connectors, dashboards and tools (e.g. an existing Slack connector).
3. Search earlier **specs, ADRs, Asana projects and transcripts** for the same idea under other names (prior-work archaeology).
4. If something exists, extend or align with it; say what you found and how the new design fits into it. Only design fresh when all three searches come back empty, and say which phrasings you used.

## Preconditions
Read `Product Scope — OFFER` (for offers). You need a concrete sense of what the offer must do
before you can tell what already does part of it.

## Where to look, in order
1. **Notion Engineering Inventory → Reusable Components view.** This is the
   canonical list and the source of truth for what each repo is, its `Status`,
   `Risk Tier` and `Semgrep Mode`. Start here, not with a GitHub search.
2. **`Wicked-Sick-Ltd/wicked-repo-inventory`** — the owner's inventory tooling; it
   already *is* the reuse gate's data layer. Do not build a second index.
3. **GitHub** — `Wicked-Sick-Ltd` and `wizmediagg`, ~141 repos. Search for the
   capability, not the product name.

## A schema is not data
the owner's ten `code:` Asana projects carry `Github Repo`, `Notion Backlink` and
`Notion DB link` fields that are **empty on all ten**. Verify field-by-field before
you conclude something is or is not linked. An empty field means unknown, not absent.

## For each candidate record
Repo · what it does · what fraction of our need it covers · its `Status` and
`Risk Tier` from the Inventory · last commit · what adopting it would cost versus
building fresh · whether it is a library to import or a pattern to copy.

## Hard rules
- **Never conclude "nothing exists" from a single search.** Search the capability
  under at least three phrasings, and say which you used.
- A **Critical**-tier dependency pulls this offer's own risk up — flag it, because
  it changes the review path in CONVENTIONS.md.
- Anything requiring a code change is dispatched to **the engineering work queue** as a work item,
  not done in a chat session. This command produces the finding, not the change.

## Where it goes
Evidence artefact under the offer's row in the Notion Products & Services Inventory,
linked from the Product Scope `Evidence index`. For a process, note the findings in the design doc or proposal.

## Finish
- **Offer check:** report the reusable modules found and the estimated build reduction, and hand that
  figure to `$product-costs`, since it materially changes the cost to build.
- **Process-only check** (pipeline, flow, routine or tool with no offer): there is no Product Scope or price, so do not hand off to `$product-costs`. Finish with the existing flows found, the phrasings searched, and an extend, align or build-fresh recommendation recorded in the design doc or proposal.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
