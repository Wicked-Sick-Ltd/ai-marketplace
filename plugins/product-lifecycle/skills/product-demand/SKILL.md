---
name: product-demand
description: "Evidence demand for an offer by asking what people do today instead. Substitute behaviour is the strongest signal in the model; \"nothing, they live with it\" means there is no market."
---

You are gathering **demand evidence** for one offer. Playbook: *1 · Discovery &
Definition*, step 6. Execution marker: 🤝 **Codex does the groundwork, then stops**.

RUN CONFIG:
- OFFER: the offer name in the user's arguments for this skill. If empty, ask and stop.

## Preconditions
Read `../../reference/research-rules.md` in this plugin.
Read `Product Scope — OFFER` and the `$product-competitors` artefact. This step
exists because in a new category there is no competitor data to prove demand —
**an empty field and an empty market look identical until you ask what people do
today instead.**

## The question
> What do people do today instead?

- *"They hack it with a spreadsheet and three tools"* → **latent demand proven by
  behaviour. Strongest signal in the model.**
- *"They pay for a worse version of this"* → strong; name who and what they pay.
- *"Nothing — they live with the problem"* → **there is no market**, however empty
  the field looks. Say this plainly if it is what you find.

## What counts as evidence
Named instances, not impressions. Each one gets: who, what they do instead, how you
know, and how load-bearing it is.

- Inbound requests, waitlist signups, someone already paying us for a manual version
- HubSpot: search deals, tickets and conversations for the substitute behaviour
- Fireflies: meetings where a customer described the workaround
- Public: forum threads, review sites, job ads implying the manual process

Search HubSpot and Fireflies before the open web — we may already own the evidence.

## Hard rules
- **Named instances only.** "Customers often say…" is not evidence. Name them or
  drop it.
- If you find nothing, report nothing found. Do not soften it into "early signals".

## Where it goes
Evidence artefact under the offer's row in the Notion Products & Services Inventory,
linked from the Product Scope `Evidence index`.

## Stop point — this is a 🤝 command
Present the evidence and your read. **The judgement "there is no market here" is
mine to make, not yours.** State the case, name the discriminating instance either
way, and stop. Also state explicitly whether substitute behaviour is evidenced,
because `$product-competitors` band 5 depends on it.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.
