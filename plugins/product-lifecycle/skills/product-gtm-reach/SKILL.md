---
name: product-gtm-reach
description: "Inventory the channels, partners and audiences we already own that could carry an offer. Sourced from HubSpot, not invented. Evidence gate for criterion 5."
---

You are assessing **GTM reach** for one offer. Playbook: *1 · Discovery &
Definition*, step 10. Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Preconditions
Read `../../reference/research-rules.md` in this plugin.
Read `Product Scope — OFFER` (ICP, entity). The question is narrow and it matters
that you keep it narrow:

> **Which channels, partners and audiences do we already own?**

Not which channels exist. Not which we could build. Which we have today.

## Where to look — owned first
- **HubSpot** — marketing contacts by segment, existing campaigns, forms and
  landing pages, lifecycle stage distribution. Note that **we pay per marketing
  contact**, so an audience is only reach if it is correctly tagged as marketing.
- **Existing customer base** — who already buys from us and would plausibly buy
  this. Cross-sell is the cheapest reach we have.
- **Partners** — named partner relationships and what they actually deliver
  (Playtesting Solutions runs via Openfront.io, EnclaveLAN and partner networks;
  the Semrush partnership is signed; Playwire is the group's largest counterparty).
- **Owned properties and lists** — sites, communities, social followings, the
  Mailchimp lists (69% of DMARC-reported traffic is Mailchimp — that is the volume).
- **Entity boundary** — a Wiz Media audience is not automatically Wicked Sick reach.
  Say which entity owns each channel.
- **Our own tooling as a distribution channel.** Check the Engineering Inventory for
  a repo that could *generate* leads rather than serve them — a scanner, an auditor,
  anything that produces a finding we can lead with. Arriving with the customer's
  problem already diagnosed beats every competitor gating behind "book a
  consultation". The Managed DMARC dry run found exactly this in `domain-scanner`
  (bulk scanning, risk-scored PDF reports) and no other command would have surfaced
  it. Name any such asset here.

## For each channel record
Name · what it is · size, with the date measured · how well it matches this offer's
ICP · what it would cost to use · who owns the relationship.

## Hard rules
- **Size every channel with a real number and a date**, or mark it `unmeasured`.
- Distinguish **owned** (ours to use tomorrow) from **accessible** (needs a
  conversation) from **to be built**. Only owned counts for criterion 5.
- Do not list a channel we have never successfully used and call it reach.
- **Apollo-enriched contacts are not reach.** A segment we can query in HubSpot is a
  list we could work, not a channel we own. It belongs in `$product-icp` and
  `$product-tam`, and must never score criterion 5 — letting it would inflate this
  criterion on all 28 offers at once. If a segment is only reachable by cold outreach
  to enriched records, that is **to be built**, and say what building it would cost.

## Where it goes
Evidence artefact under the offer's row in the Notion Products & Services Inventory,
linked from the Product Scope `Evidence index`.

## Stop point — this is a 🤝 command
Partner reach depends on relationships you cannot assess. Present the owned-channel
inventory with numbers, list the partner conversations that would be needed, and
stop for my read on whether those are realistic.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
