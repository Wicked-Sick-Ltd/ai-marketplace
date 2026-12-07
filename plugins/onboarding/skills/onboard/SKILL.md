---
name: onboard
description: "Verify this machine is set up with the Wicked Sick / Wizzo Codex tooling and orient the user to our workflow conventions. Read-only \u2014 reports status and the exact remaining steps; it does not install or commit."
---

You are running the **onboarding check**. This is **read-only** — verify state and
present a clear status + the exact next steps. Do not install, edit, or commit; for
actual setup, point the user at `python scripts/bootstrap.py` (see the `verify-setup` skill).

RUN CONFIG:
- PROFILE: `owner` if that word is in the user's arguments for this skill, else `dev`.

## Setup — locate the portfolio root
`ROOT` is `$WS_PORTFOLIO_ROOT` if set; otherwise walk up from the current directory
to the first folder containing `.remember/` that is **not itself a git repo** (the
portfolio root, the directory named by `WS_PORTFOLIO_ROOT`). If none is found, the machine isn't
onboarded yet — tell the user to run, from a clone of the private vendor checkout:
`python scripts/bootstrap.py --profile <dev|owner>` to preview, append `--apply`
to install, then re-run `$onboard`.

## Checks (report each as ✓ / ✗ with the fix)
1. **Prerequisites** — `git`, Python 3.11+, `codex` (required); `gh` authenticated
   (`gh auth status`); `node` + `pnpm` (for deepsec scanning; Ponytail also needs
   `node` on the non-interactive PATH for activation hooks); `op` (1Password).
2. **Portfolio root** — `ROOT/.remember/` exists with `tmp/`, `now.md` and `recent.md`, `ROOT` is not a git repo, and `CONVENTIONS.md` is present and read.
3. **Estate scripts** — `ROOT/Wicked-Sick-Ltd/wicked-repo-inventory/` is cloned
   (estate-maintenance's `findings-sync.py` / `deepsec-rollout.py` live there).
4. **Plugins installed** — `onboarding`, `session-lifecycle`, `pr-flow`, `estate-maintenance`,
   `product-lifecycle`, `token-usage`, `ponytail`; plus `wizzo-twin` only when PROFILE = owner. (Check the installed
   plugin list, or that `$startup`, `$maintain`
   and the skills resolve.)
5. **Secrets** — the org token is readable from your own 1Password item.
   You supply the vault, item, and field. This package names none of them.
   Suppress stdout and stderr, and never print the value. If you have no item,
   use the `--policy-file` or `--manifest` fallback.

## Orient
After the checks, give a 4–6 line orientation to how we work (summarise from
`CONVENTIONS.md`): the Engineering Inventory is the source of truth; bookend
sessions with `$startup` and `$shutdown`; estate
work is **dry-run by default**, lands via **PR not direct push**, and
**Critical-tier** repos are not merged autonomously — a finished PR is ready
for review, and draft is only while work is still in progress; and the mesh is
shipped but **the `dev`
profile is mesh-free** — no twin, no presence hooks, so the maintenance loop fails
open to worktrees on a dev machine. `owner` adds `wizzo-twin` (the `mesh` and
`queue-work` skills); `wizzo-fleet-presence` is an optional manual install. The existing Claude fleet policy does not
reconcile Codex plugins.

End with: **Resume at** - the latest handoff state from the bundled
`python <session-lifecycle-plugin>/scripts/remember.py show`, or "run `$startup`"
if fresh. The old `remember.md` is frozen; do not require or modify it.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.

The bootstrap itself stays in the private vendor checkout and needs GitHub read access. Claude runs `scripts/bootstrap.sh`. Codex previews with `python scripts/bootstrap.py` and installs with `--apply`. See the marketplace note on private plugins.
