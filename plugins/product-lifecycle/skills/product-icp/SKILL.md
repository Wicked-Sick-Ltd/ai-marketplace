---
name: product-icp
description: "Size the candidate buyer segments for an offer and recommend one primary ICP. Counts come from HubSpot or a cited public source. This skill does not call Apollo. Turns \"who is this for\" into arithmetic. The ICP is a human decision. This skill proposes Audience wording and does not write that field."
---

You are defining the **primary ICP** for one offer. Playbook: *1 · Discovery &
Definition*, step 4. Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Why this command exists
Step 4 has always been a 🤝 step with no command behind it, so ICPs got written as
prose and never compared. The Managed DMARC `Audience` field is the symptom — it
bundles *"B2B SaaS / agencies hit by Gmail/Yahoo/Microsoft enforcement; MSPs needing
an add-on service; brands being spoofed"*. **Three buyers who will not share a
message, a price or a channel.** Everything downstream — positioning, pricing,
channel choice, the GTM doc — is guessing until one is chosen.

## Preconditions
Read `../../reference/research-rules.md`, then `Product Scope — OFFER` and the register
row's `Audience` field. If the Product Scope does not exist, stop and run
`$product-scope`.

## Step 1 — split the bundle
Read `Audience` and separate it into **discrete candidate segments**. A segment is
discrete when it has its own buyer, its own trigger to buy, and would need its own
message. If `Audience` already names one buyer, say so and skip to step 3.

## Step 2 — size each segment
For each candidate, establish:

```
Who they are      job title, company size band, sector, geography
How many          a count, with its source and the date
Trigger to buy    what makes them act, and when
Reachable how     which channel gets to them — and whether we own it
Price tolerance   what they pay today for the substitute
Evidence we have  any named instance already in HubSpot or Fireflies
```

**Count from HubSpot, not from Apollo.** Apollo enrichment is configured in HubSpot
and runs there. **Never call the Apollo API from a command** — no key, no credits, no
Codex-side spend. Query the enriched HubSpot contact and company properties instead
(job title, headcount band, sector, geography) and state the exact filter set you
used so the number can be re-run and challenged.

**Check coverage before you trust a count.** The preceding Asana task —
`🤝 Apollo enrichment — check segment coverage in HubSpot` — exists for this. If a
large share of records in a segment have those fields blank, the segment looks
smaller than it is. Report the coverage alongside the count, or say the count is a
floor.

**Where enrichment has not run**, say so plainly and fall back to ONS / DBT
business-population data with an explicit attach-rate assumption. Do not silently
present a modelled count as a queried one.

## Step 3 — check our own evidence first
Before recommending, search **HubSpot** for existing contacts and deals matching each
segment, and **Fireflies** for meetings where that buyer described the problem. A
segment we have already sold to, or already talked to, beats a larger segment we have
never touched. Name the instances.

## Hard rules — the ones that stop this going wrong
- **A count is a population, not a market.** "There are 1.2m UK companies" is not
  demand. An Apollo segment size is the *ceiling* on `$product-tam`'s population
  input and nothing more; the attach rate still needs its own evidence.
- **An Apollo list is not reach.** It is a list we could build, not a channel we own.
  It must never be used to score criterion 5 in `$product-gtm-reach`.
- **State the filters, always.** An unstated query is unrepeatable and unfalsifiable.
- **Apollo coverage of UK SMEs is thinner than its US enterprise coverage.** Say when
  a count looks low for a segment you'd expect to be well populated, rather than
  reporting it flat.
- **Never call the Apollo API.** Enrichment is a HubSpot-side integration and a human
  triggers it. Apollo bills by credit, so running it is a spend decision, and spend
  decisions do not sit with a command.

## Step 4 — recommend one, and say what it costs
Recommend a **single primary** segment, with the reason. Then name explicitly:

- The **runner-up**, and the one finding that would switch you to it
- What choosing this one **gives up** — the segments we are deliberately not serving
- Whether the primary is **reachable through a channel we already own**, or needs one built

## Stop point — this is a 🤝 command
**The ICP is a human decision.** Present the sizing, the recommendation and the
trade-off, then stop. Do not write to the register's `Audience` field — propose the
replacement wording and let a human apply it.

## Finish
Report the segments with their counts and sources, the recommendation, the runner-up,
and the proposed `Audience` text. Note that `$product-tam`, `$product-pricing`,
`$product-gtm-reach` and `$product-gtm` all read this choice — re-running them after
the ICP changes is expected, not rework.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
