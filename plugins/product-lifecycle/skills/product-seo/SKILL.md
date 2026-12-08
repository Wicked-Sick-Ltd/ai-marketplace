---
name: product-seo
description: "Establish the SEO baseline for an offer \u2014 Semrush Project, Site Audit, Errors triaged before Warnings. Uses the existing `code: semrush-dashboard` integration; never builds a parallel one."
---

You are establishing the **SEO baseline** for one offer. Playbook: *5 · Marketing*,
step 4. Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.
- DOMAIN: `domain=` if given; otherwise take the site from `Product Scope — OFFER`.
  If neither names a site, stop — there is nothing to audit.

## Use what exists
The Semrush partnership is signed and **`code: semrush-dashboard` already exists**
as the integration. Use it. **Do not build a parallel one** — *"Building a Semrush
integration when one is already in flight"* is the named common mistake for this
step. Check its current state before doing anything else.

## The procedure — Semrush Playbook, First-Hour Workflow
1. **Create a Semrush Project** for the site (or confirm one exists — do not
   duplicate).
2. **Run Site Audit.**
3. **Triage Errors before Warnings.** That order is the technical baseline. Do not
   flatten them into one list sorted by count.
4. **Capture the baseline metrics** so later work has something to compare against:
   Site Health score, error and warning counts by category, indexed pages, crawl
   depth issues, Core Web Vitals where available, and the date measured.

## Routing findings
Technical and crawlability issues from the Site Audit crawler are auto-filed to
`Wicked-Sick-Ltd/semrush-dashboard-audit`. **Content and on-page issues go to the
"Semrush SEO Audit Issues" Asana project**, not to the repo. Keep the two separate —
mixing them is how the audit backlog becomes unworkable.

Any fix requiring a code change is dispatched to **the engineering work queue** as a work item, not
done here.

## Hard rules
- **Every metric carries the date it was measured.** A baseline without a date
  cannot be a baseline.
- Report what the audit actually found. Do not summarise a red Site Health score
  into "some issues to address".
- If the site does not exist yet, say so and record the baseline as pending — a
  pre-launch offer legitimately has no SEO baseline.

## Where it goes
Baseline metrics recorded against the offer, linked from the Product Scope.

## Finish — **done when SEO baseline metrics are captured for later comparison.**
Report the Site Health score, error/warning counts, the top errors in triage order,
where each finding was routed, and the measurement date.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
