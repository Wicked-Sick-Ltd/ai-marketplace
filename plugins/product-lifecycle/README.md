# product-lifecycle

Installed from this public catalogue at `./plugins/product-lifecycle`. The files under `skills/` are the procedures. The lists below name the skill. Add the host's plugin prefix when you invoke it.

| Host | Invoke |
| --- | --- |
| Claude, Copilot | `/product-lifecycle:<skill>`, for example `/product-lifecycle:product-scope` |
| Codex | `$<skill>`, for example `$product-scope` |
| Cursor | the skill name, for example `product-scope` |

A bare `/product-scope` is not the Claude or Copilot command. Each skill's procedure uses the Codex `$` form.

The prompt library for the **Wicked Sick Product Lifecycle Framework v1**.

Sixteen commands implementing the nine Notion playbooks under
*Products & Services — GTM Index → Product Lifecycle Playbooks*. The playbooks are
the reference; tracking happens in each offer's `product: <Offer>` Asana project;
the Notion **Products & Services Inventory** is the index of record.

## The order they run in

```
1 · Discovery & Definition
   product-scope            🤖  creates the parameter file everything else reads
   product-icp              🤝  size the buyer segments, pick one primary
   product-competitors      🤖  ┐
   product-demand           🤝  │
   product-tam              🤖  ├─ the evidence gates
   product-pricing          🤖  │
   product-costs            🤝  │
   product-gtm-reach        🤝  ┘
   product-reuse            🤖  before any build is scoped, and before a new process
   product-score            🤝  eight criteria to 100 → human gate decision

2 · Build
   maintain                 🤖  (estate-maintenance — that plugin's own command)

3 · Launch Planning
   product-legal            🤝  MSA vs Product Terms, Clause 4, addendum, DPA

4 · GTM Plan
   product-gtm              🤝  writes the EXISTING stub — never a new doc

5 · Marketing
   product-marketing        🤝  landing copy from the approved GTM doc
   product-seo              🤖  Semrush baseline via code: semrush-dashboard

6 · Live Ops & Updates
   product-metrics          🤖  monthly
   product-register-sync    🤖  continuous

7 · Ongoing Build & Upgrades
   product-score            🤝  re-score with change detection
   maintain                 🤖  tech debt from the owner's ranked Next Actions
```

`product-reuse` is also the prior-work check for a new pipeline, flow, process
or tool. An offer check hands the estimated build reduction to `product-costs`.
A process-only check records the flows found and an extend, align or build-fresh
recommendation, and does not hand off to `product-costs`.

## Skills

Commands have to be typed. Skills trigger on how people actually ask.

| Skill | Triggers on |
|---|---|
| `opportunity-scoring` | "should we build this", "is it worth investing in", "score this offer", "should we kill it" |
| `register-hygiene` | "is the register up to date", "what's missing", "which offers have no owner", "what are we selling" |
| `lifecycle-navigator` | "what's next for this product", "where are we with X", "how does the process work", "who owns this step" |

## Execution markers

- 🤖 **The agent runs it** end to end
- 🤝 **The agent does the groundwork** and stops where judgement, a relationship, a
  signature or a spend decision is needed
- unmarked — **human only**

**The agent never marks an unmarked task complete, never approves, never signs off.**
Approve-first is the default. Nothing is declared done until its verifier passes.
No secrets in any brief. Anything requiring a **code change** is dispatched to
**the engineering work queue** as a work item — with one carve-out: **web and visual design** is
vibe coding in a Claude chat or Claude Code on the designer's machine, because the
judgement happens during the work rather than after it.

## Reused, not rewritten

| Command | Lives in | Used by |
|---|---|---|
| `maintain` | `estate-maintenance` | Build (Semgrep routing), Ongoing Build (tech debt). That plugin names its own command. |
| `consult-twin` | `wizzo-twin` | Judgement calls; Suite-vs-standalone. **`owner` profile only** — not available on a `dev` machine |
| `startup`, `shutdown` | `session-lifecycle` | Bookend every session. Claude uses `/startup` and `/shutdown`. Codex uses `$startup` and `$shutdown`. |

## Known blockers

Two decisions gate parts of this library. Both wait on the product owners.

1. **Opportunity Score weights are not signed off.** `product-score` will compute
   and present a **provisional** score but will not write it to the register.
   Amending weights later creates `v2`; historic numbers are never rewritten.
2. **There is no agreed brand kit** — three conflicting design systems are live.
   Playbook 5a (Graphics & Brand) is blocked at step 0, so **no `product-brand`
   command is shipped here**: it would have a process but no values.

## Deliberately not shipped

The playbooks mark several steps 🤝 without naming a command
(HubSpot nine-point launch wiring, billing and payment-flow testing, monitoring
and alerting setup, the customer feedback loop, sales enablement, the rolling
roadmap, the quarterly pricing review). Playbook 4 step 2 is the only 🤖 step in
the whole set with no command — its work is folded into `product-gtm`.

Those are candidates for v0.2 once the two blockers above clear. They are listed
here rather than invented so the gap stays visible.

## Systems each command touches

Notion (Products & Services Inventory, GTM Index stubs, Engineering Inventory) ·
HubSpot (Customer Platform Pro — channels, campaigns, pipeline) · Asana
(`product:` projects) · Xero (revenue) · Semrush (via `code: semrush-dashboard`) ·
GitHub · 1Password for any secret, resolved at runtime and never written down.
