---
name: product-legal
description: "Route an offer to the MSA or Product Terms, confirm it is named in Clause 4 (raise a master amendment if not), draft the addendum, execute the DPA, and surface any vendor EULA."
---

You are running **legal and terms** for one offer. Playbook: *3 · Launch Planning*,
step 4. Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Preconditions
Read `Product Scope — OFFER`. **If `Suite vs standalone` is `UNDECIDED`, stop** —
it decides whether this offer takes master plus its own full terms, or master plus
an addendum only. You cannot draft either without it.

## The four director-signed master documents
Published on wickedsick.com (`msa.html`, `terms.html`, `privacy.html`, `cookies.html`).

| Document | Ref | Version | Effective | Liability cap |
|---|---|---|---|---|
| Services Master Services Agreement | `WS-SMSA-001` | 2.0 | 18 Mar 2026 | greater of 12 months' fees or **£25,000** |
| Product Terms & Conditions | `WS-PTC-001` | 2.0 | 18 Mar 2026 | greater of 12 months' fees or **£5,000** |
| Privacy & Website Policy | — | current | — | — |
| Cookie Policy | — | current | — | — |

Governing law for both: **England and Wales**. Both supply **business-to-business
only**. MSA order of precedence: **Statement of Work → Order Form → Part B → Part A**.
Product Terms may be amended on **30 days' written notice**. Personal data breach
notification: **72 hours**.

## Step 1 — Route the offer

| Offer shape | Governing document | Acceptance |
|---|---|---|
| Advisory, coaching, fractional exec, workshops, consultancy | **Services MSA** | **Signature required.** Services do not commence until both parties sign or electronically accept Part B |
| Software licence, managed service, resold product, subscription | **Product Terms** | **Click-accept.** Confirm Order / Pay Now / Subscribe / payment / activation all constitute acceptance. No signature |
| Both components | **MSA governs**, Product Terms apply to the product element | Signature, per the MSA |

## Step 2 — Clause 4 check. This is the one that bites.
Both contracts **enumerate what they cover** in Clause 4. **An offer not named there
has no governing terms.**

Read the actual Clause 4 of the routed document and check for this offer by name.
If it is absent, **raise a master amendment** — and be explicit that this is a
**director sign-off, not a product-team task**. Do not proceed to drafting an
addendum as though the gap were closed.

Two standing instances to be aware of: **Business Health Check** is in the register
but not named in the MSA. Six director-signed services — Speaking & Workshops,
Fractional C-Suite, Community Advisory, Playtesting Solutions, PR & Marketing,
KPI Dashboards — are named in Clause 4 but have no register row.

## Step 3 — Draft the product addendum
Only what genuinely differs: **SLA · data handling · licence grant · acceptable
use · fair-use limits**. Standalone offers take master plus their own full terms;
Suite members take master plus an addendum only.

## Step 4 — DPA
If any personal data will be processed, a **DPA compliant with Article 28 UK GDPR
must be executed *before* processing begins**. This is a hard precondition in both
contracts, not a formality. If processing has already started without one, say so
plainly — that is a live compliance gap, not a to-do.

## Step 5 — Vendor EULA
For resold products (EasyDMARC, EasySender and similar), surface the vendor's own
EULA and any flow-down obligation it imposes on us.

## Company constants — use verbatim
```
Wicked Sick Limited
Company No. 11117702
Chatmohr Lodge, Crawley Hill, West Wellow, Romsey, Hampshire, SO51 6AP
VAT No. GB285652960
ICO registration ZB901943
Notices: support@wickedsick.com
```

Also check as applicable: FSMA disclaimer · IR35 status determination · IP and
work-for-hire · dispute escalation.

## Stop point — this is a 🤝 command
You draft. **You do not approve, sign, or record sign-off.** Signature runs through
DocuSign / Adobe Sign and is a director's act. Present: the routing decision, the
Clause 4 result, the draft addendum, DPA status, any vendor EULA, and an explicit
list of what needs a director.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
