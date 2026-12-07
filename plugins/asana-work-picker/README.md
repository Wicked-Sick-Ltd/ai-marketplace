# Asana work picker

An agent scans Asana projects whose names match a pattern (default `^code: `),
checks each incomplete card before touching it, claims a fixable one, and
hands the pull request to [pr-flow](https://github.com/Wicked-Sick-Ltd/pr-flow).
The default land policy is `needs-review`: stop at a green, ready pull request.
`merge` is available only when CI is green, review threads are clear, the PR
is not draft or marked DNM/WIP/HOLD, the repo is allowed, and the blast
radius is low.

The [skill](skills/asana-work-picker/SKILL.md) is the agent procedure. The
helper is `scripts/asana_work_picker.py` (Python 3.9+, standard library only).
`plan` / `dry-run` never write to Asana.

## Install

Install **asana-work-picker** from the public Wicked Sick marketplace in this
repository (`Wicked-Sick-Ltd/ai-marketplace`, catalog name `wickedsick`).
`pr-flow` is a separate plugin and has to be installed too. The live run
needs `python3`, `gh` logged in to GitHub, and `ASANA_ACCESS_TOKEN` in the
environment.

```sh
# Claude Code
claude plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
claude plugin install asana-work-picker@wickedsick

# Grok Build uses the same Claude Code catalog
claude plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
claude plugin install asana-work-picker@wickedsick

# Cursor
# Import Wicked-Sick-Ltd/ai-marketplace as a Team Marketplace, then install asana-work-picker.

# Codex
codex plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
codex plugin add asana-work-picker@wickedsick

# GitHub Copilot CLI
copilot plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
copilot plugin install asana-work-picker@wickedsick

# Gemini CLI, after cloning this repository
gemini extensions install /path/to/ai-marketplace/plugins/asana-work-picker

# Antigravity, same directory
agy plugin install /path/to/ai-marketplace/plugins/asana-work-picker
agy plugin list
```

Inside a Claude Code or Grok session the same install is
`/plugin install asana-work-picker@wickedsick`. Gemini CLI and Antigravity
both install the plugin directory itself. `plugin.json` and
`gemini-extension.json` are at the root of `plugins/asana-work-picker/`.
Antigravity can also copy that directory to
`~/.gemini/config/plugins/asana-work-picker`. The host guide is
`gemini/README.md`.

Add the marketplace as a full checkout of this repository. A sparse checkout
that omits `plugins/asana-work-picker` cannot see this plugin: every catalog
entry points at that directory.

## Configure

Copy `work-picker.config.example.yaml` to `work-picker.config.yaml`. The
example is committed. The real file is gitignored. Set the workspace name.
Do not put tokens, webhook URLs, email addresses, host names, or gids in
the example. Real gids, if an operator needs `project_gids`, belong only in
the gitignored copy.

```sh
# .env.op holds a 1Password reference, not the secret value.
# ASANA_ACCESS_TOKEN=op://vault/item/field
op run --env-file=.env.op -- python3 scripts/asana_work_picker.py plan --config work-picker.config.yaml
```

The helper reads `ASANA_ACCESS_TOKEN` from the environment. It is not an
argument, and it is removed from the environment of `gh` child processes.
Slack, when used, is an incoming webhook whose URL lives in the environment
variable named by `coordination.slack_webhook_env` (default
`SLACK_WEBHOOK_URL`). The URL is never written to config or to the card.

Useful keys:

| Key | Default |
| --- | --- |
| `project_name_pattern` | `^code: ` |
| `project_gids` | empty; unioned with the name pattern |
| `sections` | empty; every section, in board order |
| `max_prs_in_flight` | `3` |
| `land_policy` | `needs-review` |
| `ensure_fields` | `true` |
| `worker_label` | `asana-work-picker` |
| `holds` | finance, billing, trading, auth, cookie, DNS, prod DB, infra |
| `advisor` | off; MCP `server`, `tool`, argument templates, timeout 60s |
| `coordination` | comment on the card; optional waiting-on-owner project, GitHub issue, Slack env name |

`ensure_fields` creates or reuses Status (to-do, in progress, needs review,
stuck, done), Worker (adds this runner's label if the enum option is
missing), and Responsible bot. Reuse is by field name in the workspace.
The helper only adds. It does not rename, delete, or reorder existing
fields or options, and it does not change other cards.

Holds and repo denylist entries are never overridden by the advisor or by
the land policy. Omit `holds` to keep the built-in list. An explicit
`holds` mapping replaces those lists; it does not extend them. A missing
`title`, `tags`, or `repos` list is empty. The example file lists the full
built-in set, including the `prod db` tag.

## What a run does

1. Discover matching projects and incomplete cards in board order.
2. Skip claimed cards (Worker set, Status other than empty or to-do,
   assignee someone else, or a branch or pull request already linked or
   found by the card id or title).
3. Pick incomplete subtasks instead of a parent that still has them.
4. Skip a card while any dependency is incomplete, including a dependency
   in another project. When one is completed during the run, plan again.
   Cycles are reported and left unpicked.
5. Score a candidate read-only: `fixable`, `unclear`, or `out-of-scope`.
6. On ambiguity, call the configured advisor MCP tool if there is one.
   The reply is a one-line gist on the card, not a verbatim dump, and it
   does not authorise a hold or a merge. No advisor, or a timeout, falls
   through to escalation.
7. Escalation comments, optionally opens a waiting-on-owner task (with an
   optional numeric priority on that new task only), a GitHub issue, or a
   Slack ping, marks the card stuck, and moves on. It does not wait.
   A later run resumes the card when someone comments after the stuck
   comment, or when the linked GitHub issue is closed.
8. Claim, implement, open the pull request, and hand it to `pr-flow`
   without blocking the next card on CI. `max_prs_in_flight` caps how many
   stay open.
9. Apply the land policy. Update Asana to needs review or done with the PR
   link, or stuck with a reason, or unclaim if the scan was wrong.
10. Print a run summary. If `summary_task` is set, the same text is a
    comment on that card. Field creates, blocked cards, and cycles are
    included.

```sh
python3 scripts/asana_work_picker.py plan --config work-picker.config.yaml
python3 scripts/asana_work_picker.py ensure-fields --dry-run --config work-picker.config.yaml
python3 scripts/asana_work_picker.py escalate --dry-run --config work-picker.config.yaml --task TASK --reason "Need a decision"
```

## Local model endpoint

The runner may point its own client at an OpenAI-compatible endpoint,
including a local server, through that client's configuration. This plugin
does not read or set that endpoint, and the work-picker config has no field
for it.

## Tests

```sh
python3 -m unittest discover -s plugins/asana-work-picker/tests -v
```

From this directory, `python3 -m unittest discover -s tests -v`. The tests
use mocked Asana responses and do not call the network.
