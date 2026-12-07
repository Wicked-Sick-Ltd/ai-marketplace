---
name: product-metrics
description: "Monthly metrics review for a trading offer \u2014 HubSpot pipeline and engagement, Xero revenue. Monthly minimum, deeper quarterly. A review that changes nothing has failed."
---

You are running the **monthly metrics review** for one trading offer. Playbook:
*6 · Live Ops & Updates*, step 3. Execution marker: 🤖 **Codex end to end**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.
- PERIOD: `period=YYYY-MM` if given; otherwise the last complete calendar month.

## Preconditions
The offer must be trading. Read `Product Scope — OFFER` for its billing, support
and monitoring systems, and the GTM doc for its **`Success metrics`** — those are
the metrics to review, not a generic set you choose.

## Sources
- **HubSpot** — pipeline, deals, stage conversion, campaign attribution, engagement
- **Xero** — revenue actually recognised
- **Semrush** — traffic against the `$product-seo` baseline
- **Monitoring** — uptime against the target in the Product Scope

## Two standing data hazards — state them, don't work around them silently
Read the current records. Do not copy a ticket count, a deal count, or a pipeline
amount from this skill.
1. **The ticket pipeline may be an alert dump.** Read the current ticket mix. If
   automated alerts dominate, **CSAT, first-response SLA and support volume are
   unusable** until customer tickets are separated from machine alerts. Do not
   report them as though they were clean.
2. **Historic deals may be a backlog, not a pipeline.** Read which deals are
   actually open. Do not count closed-out history as current pipeline.

Also check the entity boundary: a figure for one company is not a figure for the
other. Read both from the system of record.

## Cadence
**Monthly minimum**, with a deeper review each quarter alongside the cashflow
forecast and the HubSpot pipeline — per the GTM Index.

## The output
Metric · this period · last period · direction · against target. Then:

- **What changed and why** — not just that it moved
- **What this means for the offer** — one honest paragraph
- **Recommended actions**, each with an owner

## The one rule that matters here
The named common mistake is *"reviewing metrics without anything changing as a
result."* **A review that produces no decision and no action has failed.** If the
honest answer is "nothing needs to change", say that explicitly and say why —
that is a decision. Silence is not.

## Where it goes
Recorded against the offer and reflected in the Asana `product:` project section 6.
Feed recurring ticket themes back to the product backlog — every ticket is a signal:
product gap, churn risk, or expansion intent.

## Finish
Report the review, then prompt for `$product-register-sync` — `Last Reviewed`
should move today.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
