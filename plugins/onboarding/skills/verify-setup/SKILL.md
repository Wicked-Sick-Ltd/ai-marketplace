---
name: verify-setup
description: Check whether this machine is set up for the host that invoked this skill, and guide the fix. Use when the user asks "am I set up", "is my environment ready", "onboard me", "set up this machine", "what do I need to install", or after cloning the team repos on a new device. Verifies that host's prerequisites, the portfolio root, installed plugins, and secret access. The dev profile is mesh-free (no twin, no presence hooks), so mesh membership is not checked there.
version: 0.1.4
---

# Verify / repair local setup

Confirm a machine has the tooling for the host that invoked this skill, and
hand back the precise remaining steps. **Local only — the mesh is shipped, but the
`dev` profile is mesh-free (no twin, no presence hooks), so mesh membership is not
checked or installed here.**

## Host
Use the agent that invoked this skill. Do not require a CLI that host does not use.

| Host | Required CLI | Bootstrap, from the private vendor checkout |
| --- | --- | --- |
| Claude | `claude` | `scripts/bootstrap.sh` or `scripts/bootstrap.sh --profile owner` |
| Codex | `codex`, Python 3.11+ | `python scripts/bootstrap.py` previews; append `--apply` to install. `--profile owner` adds the twin. |
| Cursor | `cursor-agent` | none; create the portfolio root as below |
| Copilot | `copilot` | none; create the portfolio root as below |

A Claude, Cursor, or Copilot machine is not a failed check because `codex` is absent.

## The one-command setup
The bootstrap installs local conventions and plugins for Claude and Codex only.
Find it in the private vendor checkout, which needs GitHub read access.
Claude runs `scripts/bootstrap.sh`. Codex previews with `python scripts/bootstrap.py` and installs with `--apply`.

Cursor and Copilot do not run that bootstrap. When they have no portfolio root, the fix is to create one. Pick a directory that is not a git repo:

```bash
export WS_PORTFOLIO_ROOT="$HOME/portfolio"
mkdir -p "$WS_PORTFOLIO_ROOT/.remember"
```

Write `$WS_PORTFOLIO_ROOT/CONVENTIONS.md` if it is missing. Copy it from the private vendor checkout when that checkout is already present. Otherwise start it with the working rules: dry-run by default, land work by pull request, and do not merge a critical-tier repo autonomously. This package's install does not create those files. Then verify below.

## What to verify
1. **Prereqs:** `git` and the Required CLI for the host; `gh` authenticated; `node` + `pnpm`
   (`node` is also needed on the non-interactive PATH for Ponytail activation);
   `op` (1Password CLI) when the user keeps org secrets there.
2. **Portfolio root:** `$WS_PORTFOLIO_ROOT`, else the nearest ancestor holding
   `.remember/` that is not itself a git repo (the directory named by `WS_PORTFOLIO_ROOT`); it has the
   memory cycle, and `CONVENTIONS.md` is present.
3. **Estate scripts:** `Wicked-Sick-Ltd/wicked-repo-inventory` cloned under the root
   (estate-maintenance runs `findings-sync.py` / `deepsec-rollout.py` from there).
4. **Plugins:** `onboarding` and `product-lifecycle` from this public catalogue.
   `session-lifecycle`, `pr-flow`, `estate-maintenance`, `token-usage`, and `ponytail`
   from the same catalogue when the host can read them. The private entries need
   GitHub read access. One copy of each. `wizzo-twin` only for the `owner` profile.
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

`wizzo-fleet-presence` is on neither profile. It is an optional install from its
private pin and needs GitHub read access. Don't report its absence as a failed check.

## After verifying
Orient the user from `CONVENTIONS.md` and point them at the `onboard` skill
(status + resume) and the session bookend for the host that invoked this skill.
Claude and Copilot invoke `/onboarding:onboard`. Codex invokes `$onboard`.
Cursor uses the skill name `onboard`. Claude's session bookends are `/startup`
and `/shutdown`. Codex's are `$startup` and `$shutdown`. Cursor and Copilot use
that host's session skills. If a check fails, give the exact command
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
