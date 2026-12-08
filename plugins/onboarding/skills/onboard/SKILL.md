---
name: onboard
description: "Verify this machine is set up for the host that invoked this skill and orient the user to our workflow conventions. Read-only — reports status and the exact remaining steps; it does not install or commit."
---

You are running the **onboarding check**. This is **read-only** — verify state and
present a clear status + the exact next steps. Do not install, edit, or commit.

RUN CONFIG:
- PROFILE: `owner` if that word is in the user's arguments for this skill, else `dev`.
- HOST: the agent that invoked this skill. Do not require a CLI that host does not use.

## Host
Pick one and use only that column.

| Host | Required CLI | Bootstrap, from the private vendor checkout | Session bookends |
| --- | --- | --- | --- |
| Claude | `claude` | `scripts/bootstrap.sh --profile <dev\|owner>` | `/startup`, `/shutdown` |
| Codex | `codex`, Python 3.11+ | `python scripts/bootstrap.py --profile <dev\|owner>`, then `--apply` | `$startup`, `$shutdown` |
| Cursor | `cursor-agent` | none; create the portfolio root as below, then install from this catalogue | the host's session skills |
| Copilot | `copilot` | none; create the portfolio root as below, then install from this catalogue | the host's session skills |

A Claude, Cursor, or Copilot machine is not a failed check because `codex` is absent.
Only Claude and Codex run the private bootstrap. See the marketplace note on private plugins before cloning that checkout.

## Setup — locate the portfolio root
`ROOT` is `$WS_PORTFOLIO_ROOT` if set; otherwise walk up from the current directory
to the first folder containing `.remember/` that is **not itself a git repo**.
If none is found, the machine is not onboarded yet. Give the fix for HOST, then
ask the user to re-run this skill.

- **Claude** — from the private vendor checkout: `scripts/bootstrap.sh --profile <dev|owner>`.
- **Codex** — from the private vendor checkout: `python scripts/bootstrap.py --profile <dev|owner>`, then `--apply`.
- **Cursor and Copilot** — do not send them to that bootstrap. They create the root themselves. Pick a directory that is not a git repo, then:

```bash
export WS_PORTFOLIO_ROOT="$HOME/portfolio"
mkdir -p "$WS_PORTFOLIO_ROOT/.remember"
```

Write `$WS_PORTFOLIO_ROOT/CONVENTIONS.md` if it is missing. If the private vendor checkout is already on the machine, copy its `CONVENTIONS.md`. If it is not, start the file with the working rules: dry-run by default, land work by pull request, and do not merge a critical-tier repo autonomously. Installing this catalogue package does not create those files.

## Checks (report each as ✓ / ✗ with the fix)
1. **Prerequisites** — `git`; the Required CLI for HOST; `gh` authenticated
   (`gh auth status`); `node` + `pnpm` (for deepsec scanning; Ponytail also needs
   `node` on the non-interactive PATH for activation hooks); `op` (1Password) when
   the user keeps org secrets there.
2. **Portfolio root** — `ROOT/.remember/` exists, `ROOT` is not a git repo, and `CONVENTIONS.md` is present and read. Codex also expects `tmp/`, `now.md` and `recent.md`.
3. **Estate scripts** — `ROOT/Wicked-Sick-Ltd/wicked-repo-inventory/` is cloned
   (estate-maintenance's `findings-sync.py` / `deepsec-rollout.py` live there).
4. **Plugins installed** — `onboarding`, `session-lifecycle`, `pr-flow`, `estate-maintenance`,
   `product-lifecycle`, `token-usage`, `ponytail`; plus `wizzo-twin` only when PROFILE = owner.
   `onboarding` and `product-lifecycle` come from this public catalogue. The others may
   need GitHub read access. Check the installed plugin list for HOST.
5. **Secrets** — the org token is readable from your own 1Password item.
   You supply the vault, item, and field. This package names none of them.
   Suppress stdout and stderr, and never print the value. If you have no item,
   use the `--policy-file` or `--manifest` fallback.

## Orient
After the checks, give a 4–6 line orientation to how we work (summarise from
`CONVENTIONS.md`): the Engineering Inventory is the source of truth; bookend
sessions with the bookends for HOST; estate
work is **dry-run by default**, lands via **PR not direct push**, and
**Critical-tier** repos are not merged autonomously — a finished PR is ready
for review, and draft is only while work is still in progress; and the mesh is
shipped but **the `dev`
profile is mesh-free** — no twin, no presence hooks, so the maintenance loop fails
open to worktrees on a dev machine. `owner` adds `wizzo-twin` (the `mesh` and
`queue-work` skills); `wizzo-fleet-presence` is an optional manual install. The existing Claude fleet policy does not
reconcile Codex plugins.

End with: **Resume at** — the latest handoff the host can read, or the session
bookend for HOST if the machine is fresh. Codex can run
`python <session-lifecycle-plugin>/scripts/remember.py show`. Do not require that
command on Cursor or Copilot. The old `remember.md` is frozen; do not require or modify it.

## Codex execution

Use this skill through Codex's skill picker or by name. Resolve bundled
paths from this SKILL.md location; PLUGIN_ROOT is provided to hooks, not
necessarily to interactive shell commands. Use the installed absolute plugin
path when running helpers. Read repository AGENTS.md instructions first.
Use connected Notion/MCP tools only when available; do not invent tool names.
On Windows, use Python (`py -3` or `python`) and PowerShell equivalents;
bundled .sh helpers require Git Bash or WSL.

The bootstrap itself stays in the private vendor checkout and needs GitHub read access. Claude runs `scripts/bootstrap.sh`. Codex previews with `python scripts/bootstrap.py` and installs with `--apply`. See the marketplace note on private plugins.
