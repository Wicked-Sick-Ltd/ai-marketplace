---
name: lifecycle-navigator
description: Orient someone in the Wicked Sick product lifecycle and tell them what to do next. Use when the user asks "what's next for this product", "where are we with X", "what section is this offer in", "how does the product process work", "what do I do after the GTM doc", "who owns this step", or picks up an unfamiliar offer. Maps the seven lifecycle sections to their commands, playbooks and Asana project, and says which steps Codex may run and which are human-only.
version: 0.1.0
---

# Lifecycle navigator

Someone who has never touched a given product should be able to open its
`product: <Offer>` Asana project, read the brief for the section it is in, and know
what to do and which system to do it in. This skill is that orientation.

## Where things live — the split that matters

- **Repo-level work** stays in the owner's `code:` Asana projects.
- **Offer-level commercial work** lives in `product:` projects.
- **The Notion register is the index of record.**
- The **playbooks** are the reference, written once and used by every product;
  tracking happens per product in Asana.

## The seven sections

```
1 · Discovery & Definition    commercial analysis + the Opportunity Score gate
2 · Build
3 · Launch Planning
4 · GTM Plan
5 · Marketing        (5a · Graphics & Brand)
6 · Live Ops & Updates
7 · Ongoing Build & Upgrades
```

**Commercial analysis sits in section 1, before Build — deliberately.** The point of
scoring an opportunity is to decide whether to build it at all. Section 4 executes
against assumptions already validated and scored, rather than discovering them.

## What runs where

| Section | Commands | Entry condition |
|---|---|---|
| 1 · Discovery | `$product-scope` → `$product-competitors` `$product-demand` `$product-tam` `$product-pricing` `$product-costs` `$product-gtm-reach` → `$product-reuse` → `$product-score` | An offer row exists |
| 2 · Build | `/maintain` (security review) | Gate returned `Priority`, or `Build the case` with a funded plan. **Never before** |
| 3 · Launch Planning | `$product-legal` | Build complete |
| 4 · GTM Plan | `$product-gtm` | Launch planning underway, score recorded |
| 5 · Marketing | `$product-marketing` `$product-seo` | GTM doc approved, `GTM Status` = `Doc exists` |
| 6 · Live Ops | `$product-metrics` `$product-register-sync` | Offer is trading. **Continuous** |
| 7 · Ongoing Build | `$product-score change-detection` · `/maintain` | Trading and stable. **Continuous** |

`$product-scope` is the root — **nothing else starts until it exists**, because it is
the parameter file every later prompt reads.

## Execution markers — what Codex may and may not do

- 🤖 **Codex runs it** end to end
- 🤝 **Codex does the groundwork** and stops where judgement, a relationship, a
  signature or a spend decision is needed
- unmarked — **human only**

**The agent never marks an unmarked task complete, never approves, never signs off.**
Approve-first is the default; nothing is declared done until its verifier passes; no
secrets in any brief.

Anything requiring a **code change** is dispatched to **the engineering work queue** as a work item,
not done in a chat session. **One carve-out: web and visual design.** Landing pages,
layout and visual iteration stay in a chat session on the designer's machine, because the judgement happens *during* the work rather than after it.

## Two blockers that stop whole sections

**The Opportunity Score weights are not signed off** (the product owners). Section 1
runs to completion but `$product-score` will not write a number to the register.

**There is no agreed brand kit** — three conflicting design systems are live
(wickedsick.com Orbitron/Rajdhani on `#050810`; the Colour Architecture artifact in
cream and amber; the BounceIQ scripts in Inter). **Playbook 5a is blocked at step 0**
and ships no command: it can describe the process but not the values. It also
hard-stops on the section 1 Suite-vs-standalone determination.

## Priority order — don't start at the top of the alphabet

The GTM Index ranks by commercial signal. **Tier 1 first: Managed DMARC, then
Pikawiz, BounceIQ, Team Futwiz Esports, Futwiz.**

Wiz Media offers are out of scope for this pass — they get a separate,
tracking-oriented treatment later.

## The mistakes the playbooks call out by name

- Scoring before the evidence gates are done — the number then means nothing
- Creating a *second* GTM doc instead of writing the existing stub (26 already exist)
- Re-running competitor research section 1 already documented
- Leaving `GTM Status` on `Placeholder` after the doc is written
- Skipping the reuse check and rebuilding something the product owner already has
- Building a second tech-debt list instead of working the ranked Next Actions
- Reviewing metrics without anything changing as a result

## Suite vs standalone

Determined in section 1, governs branding, pricing ladder and legal downstream.
Standalone offers get their own identity, domain, terms. Suite members get a Wicked
Sick sub-brand, the shared design system, a coherent slot in the price ladder, and
master terms plus an addendum only.

The equivalent question is already open in the GTM Index for IT Services and its
sub-offers, and generalises to the whole Suite. Until it is settled, criterion 7
(Suite leverage) is scored on judgement rather than a defined ladder.

## Reference

Framework: the external team `Product Lifecycle Framework` (locate through connected Notion search). Playbooks: Notion →
Products & Services — GTM Index → Product Lifecycle Playbooks. Shared research
rules: `../../reference/research-rules.md` in this plugin.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
