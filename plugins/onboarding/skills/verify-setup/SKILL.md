---
name: verify-setup
description: Check whether this machine is set up with the Wicked Sick / Wizzo Codex tooling, and guide the fix. Use when the user asks "am I set up", "is my environment ready", "onboard me", "set up this machine", "what do I need to install", or after cloning the team repos on a new device. Verifies prerequisites, the portfolio root + .remember/, installed plugins, and 1Password secret access; points at python scripts/bootstrap.py for the actual setup. The dev profile is mesh-free (no twin, no presence hooks), so mesh membership is not checked there.
version: 0.1.4
---

# Verify / repair local setup

Confirm a machine has the team's local Codex tooling and conventions, and
hand back the precise remaining steps. **Local only — the mesh is shipped, but the
`dev` profile is mesh-free (no twin, no presence hooks), so mesh membership is not
checked or installed here.**

## The one-command setup
The bootstrap script installs local conventions and plugins; prerequisites,
authentication and the inventory checkout are verified separately. Find it in
the private vendor checkout. From a clone of that repo:
```bash
python scripts/bootstrap.py                 # profile=dev  (teammates, shared tooling)
python scripts/bootstrap.py --profile owner # adds wizzo-twin (the owner-profile twin)
```
These commands preview setup. Append `--apply` to install. Existing plugins
(including those from another marketplace) are preserved; update them explicitly
through Codex plugin management. Then verify below.

## What to verify
1. **Prereqs:** `git`, Python 3.11+, `codex` (required); `gh` authenticated; `node` + `pnpm`
   (`node` is also needed on the non-interactive PATH for Ponytail activation);
   `op` (1Password CLI) for org secrets.
2. **Portfolio root:** `$WS_PORTFOLIO_ROOT`, else the nearest ancestor holding
   `.remember/` that is not itself a git repo (the directory named by `WS_PORTFOLIO_ROOT`); it has the
   memory cycle, and `CONVENTIONS.md` is present.
3. **Estate scripts:** `Wicked-Sick-Ltd/wicked-repo-inventory` cloned under the root
   (estate-maintenance runs `findings-sync.py` / `deepsec-rollout.py` from there).
4. **Plugins:** `onboarding`, `session-lifecycle`, `pr-flow`, `estate-maintenance`,
   `product-lifecycle`, `token-usage`, `ponytail` installed
   from either `wickedsick` or `wicked-sick-codex` (one copy each); `wizzo-twin` only for the `owner` profile.
5. **Secrets:** reading your own 1Password item succeeds, with stdout and stderr suppressed.
   You supply the vault, item, and field. This package names none of them. Never print the value.
   Otherwise use `--policy-file` / `--manifest`, or ask your admin for access to your own secret store.

## Profiles
- **dev** — shareable team tooling + conventions; no twin, no mesh, no presence
  hooks. The default for teammates and CI-style machines. `estate-maintenance`
  prefers the Jarvis mesh but fails open to git worktrees, so a "hub unreachable"
  notice on a dev machine is expected, not a fault.
- **owner** — dev plus `wizzo-twin` (the Acsendr judgment MCP + the `mesh` and
  `queue-work` skills). the owner profile.

`wizzo-fleet-presence` (the four presence hooks) is on neither profile — it's an
optional `codex plugin add wizzo-fleet-presence@wicked-sick-codex`. The existing
Claude fleet policy does not reconcile Codex plugins. Don't report its absence as a failed check.

## After verifying
Orient the user from `CONVENTIONS.md` and point them at `$onboard`
(status + resume) and `$startup` (begin a session). If a check fails, give the exact command
to fix it rather than a vague pointer.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.

The bootstrap itself stays in the private vendor checkout and needs GitHub read access. Claude runs `scripts/bootstrap.sh`. Codex previews with `python scripts/bootstrap.py` and installs with `--apply`. See the marketplace note on private plugins.
