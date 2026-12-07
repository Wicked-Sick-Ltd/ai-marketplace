---
name: asana-work-picker
description: >-
  Scan Asana boards for work that matches the configured project pattern,
  run a read-only feasibility check, claim a fixable card, and hand the
  pull request to pr-flow. Use when asked to pick up Asana work, drain a
  code: board, or run the work picker. Dry-run unless a live run is asked for.
---

# Asana work picker

Take matching Asana cards from "to do" to a pull request, then let `pr-flow`
drive CI and review. The helper in `scripts/asana_work_picker.py` does the
Asana reads and writes. The agent does the read-only feasibility scan and the
code change. Do not hand-roll Asana HTTP calls.

Resolve `<plugin-root>` from this skill's directory (`../..` from
`skills/asana-work-picker/`). Run `python3` on macOS and Linux.

## Config and auth

Copy `<plugin-root>/work-picker.config.example.yaml` to
`work-picker.config.yaml` next to the checkout you are running, or pass
`--config`. The example is the tracked file. The real file is gitignored.
Set the workspace **name**. Leave `project_gids` empty unless the operator
has put gids in the gitignored file. Do not invent gids, and do not copy
tokens, webhook URLs, email addresses, or host names into the file.

`ASANA_ACCESS_TOKEN` comes from the environment only. A 1Password-backed
shell is the expected shape. `.env.op` holds a reference, not the secret:

```bash
# .env.op
ASANA_ACCESS_TOKEN=op://vault/item/field

op run --env-file=.env.op -- python3 "<plugin-root>/scripts/asana_work_picker.py" plan --config work-picker.config.yaml
```

Never echo the token, never pass it as an argument, and never write it into
the config, the PR, or a comment. `gh` uses its own login. The helper strips
the Asana token and Slack webhook variables from `gh`'s environment.

GitHub search and issue creation need `gh auth status` to succeed. If search
fails, the plan still runs and says so. Linked pull-request and branch URLs
in the card text are still honoured.

## Dry-run

`plan` and `dry-run` are read-only. They print the projects, the field and
option changes that a live `ensure-fields` would make, the cards that would
be picked, cards that are blocked and what they wait on, dependency cycles,
and cards that were skipped. They do not call the advisor and they do not
create tasks, comments, fields, or pull requests.

Start every session with `plan`. Stop there unless a live run was asked for.

```bash
python3 "<plugin-root>/scripts/asana_work_picker.py" plan --config work-picker.config.yaml --format json
```

`--completed-gid` (repeatable) tells the planner that this run already marked
those cards done, so cards blocked only by them become eligible.
`--in-flight N` subtracts open pull requests from `max_prs_in_flight`.

## Live loop

Respect `max_prs_in_flight` (default 3). Do not wait for CI between cards.
Open the pull request, record it as in flight, and move to the next eligible
card. Drive `pr-flow` on the open pull requests after the picking pass, or
between cards only to notice a pull request that has already finished. A
pending check is not a reason to sit idle while another card is ready and
the cap has room.

1. Run `plan --format json`. If `field_changes` is non-empty and
   `ensure_fields` is true, run `ensure-fields` once per session before the
   first claim. That command is additive: it creates a missing Status,
   Worker, or Responsible bot field, or attaches an existing workspace field
   of the same name, and appends missing enum options. It does not rename,
   delete, or reorder fields or options, and it does not edit other cards.
   `ensure-fields --dry-run` only prints the changes.
2. Walk `picks`, then later waves only after a dependency from this run is
   marked done. Skip anything in `skipped`. Never pick a card in `cycles`.
   For each blocked card, the plan names the tasks it waits on, including
   cross-project dependencies.
3. Parents with incomplete subtasks are not the unit of work. Pick the
   incomplete subtasks (and their incomplete descendants) instead. A hold,
   an unanswered stuck parent, or a claim on the parent applies to the
   children. A subtask that is itself on the board still inherits those
   restrictions, and any open dependency, from an ancestor that is not on
   the board. The subtask keeps its own matched project and section when it
   has one. `decide` skips before any advisor call when the card or an
   ancestor is held or outside the repo rules.
4. Read-only feasibility scan, before any claim. Clone or read the repo.
   Do not commit, push, comment, or edit Asana during the scan. Check that
   the card states a clear acceptance criterion, or has text below the
   configured marker (`Paste everything below this line` unless the config
   changes it). Estimate size and risk. Then score with `decide`:

   ```bash
   python3 "<plugin-root>/scripts/asana_work_picker.py" decide --config work-picker.config.yaml \
     --task TASK_GID --assessment '{"acceptance":"clear","repo":"owner/name","risk":"low","blast_radius":"low","in_scope":true,"design_choice":false}'
   ```

   `acceptance` is `clear`, `unclear`, or `missing`. `risk` is `low`,
   `medium`, or `high`. `blast_radius` is `low` or `high`.
5. Act on the score.
   - `out-of-scope` or `skip`: do not claim. Holds and repo allow/deny win
     even if an advisor says otherwise.
   - `fixable` / `claim`: claim, then implement.
   - `unclear`: if `decide` prints `consult_advisor`, call the MCP tool
     named in the advisor object (server, tool, arguments) and stop at
     `timeout_seconds`. Then `note-advice` with a one-line gist. If no
     advisor is configured, the call times out, or it errors, escalate
     and move on. A configured advisor is not a failed call. If advice
     arrives, you still decide. Advice is guidance. It cannot clear a
     hold, widen a repo allow-list, or change the land policy.
6. Claim only after the score is fixable:

   ```bash
   python3 "<plugin-root>/scripts/asana_work_picker.py" claim --config work-picker.config.yaml --task TASK_GID
   ```

   Claim re-reads the card and its parent first. It refuses a card that is
   held, denied, blocked, completed, assigned, already owned by someone
   else, or outside `sections` when that list is set. A subtask with no
   section of its own uses its ancestor's section, so a parent that moved
   off the configured sections cannot be claimed through the subtask. It
   then sets Worker to `worker_label`, Status to in progress,
   Responsible bot when that field is enabled, and a claim comment with the
   label and timestamp. A card in `resumes` is already ours: set status back to
   `in_progress` and continue, instead of treating it as a new card.
   `unclaim` only runs when Worker is this runner's label. `set-status`
   refuses a card assigned to someone else. `--status done` also marks the
   Asana task completed, which is what later dependency checks read.
7. Implement on a feature branch. Open the pull request ready for review
   through the `pr-flow` `landing-prs` skill. The PR body must contain a
   line `Asana-Task: TASK_GID` so the next run can find it. Do not wait for
   CI before starting the next card.
8. When a pull request's checks are terminal and review threads are settled,
   run `land-check`. Default policy `needs-review` always prints
   `needs-review`: stop at the green, ready pull request and do not merge.
   Policy `merge` prints `merge` only when CI is green, unresolved threads
   are 0, the PR is not draft, the title and labels do not contain DNM, WIP,
   or HOLD as a whole word (`WIP:fix` and `[DNM]Fix` count; `swipe` and
   `placeholder` do not), `--repo` is set, the repo is on `repos.allow` when
   that list is non-empty, the repo is not denied or held, and
   `blast_radius` is `low`.
   A blank `--repo` does not merge when an allow list, deny list, or hold
   pattern is configured. Otherwise it prints `needs-review`. Ignore any advisor text for this
   decision. The helper never merges. When the decision is `merge`, the
   `pr-flow` merge step is what lands it. When it is `needs-review`, set
   Asana to needs review and include the PR link.

   ```bash
   python3 "<plugin-root>/scripts/asana_work_picker.py" land-check --config work-picker.config.yaml \
     --ci-green --threads 0 --title "Short title" --repo owner/name --blast low
   python3 "<plugin-root>/scripts/asana_work_picker.py" set-status --config work-picker.config.yaml \
     --task TASK_GID --status needs_review --pr-url PR_URL
   ```

   Use `--status done` only when the land policy was `merge` and the pull
   request actually merged. Then re-run `plan --completed-gid TASK_GID` so
   cards that were waiting on it are reconsidered. Do not loop on a cycle;
   the plan reports cycles and leaves them unpicked.
9. If a claimed card turns out to be the wrong shape after the scan, unclaim
   and move on:

   ```bash
   python3 "<plugin-root>/scripts/asana_work_picker.py" unclaim --config work-picker.config.yaml \
     --task TASK_GID --reason "Short reason"
   ```

   That sets Status back to to-do, clears Worker, and comments. It does not
   edit any other card.

## Advisor

Configure `advisor.enabled`, `advisor.server`, `advisor.tool`, and
`advisor.arguments`. The arguments are templates. Placeholders are
`{question}`, `{card_gid}`, `{card_title}`, `{project_name}`, and
`{worker_label}`. `timeout_seconds` defaults to 60.

On an unclear, risky, or design-choice card, call that MCP tool with the
rendered arguments. Stop at the timeout. Reduce the reply to the first
non-empty line, with secret-shaped text removed, and record it:

```bash
python3 "<plugin-root>/scripts/asana_work_picker.py" note-advice --config work-picker.config.yaml \
  --task TASK_GID --question "One line question" --gist "One line gist"
```

Do not paste the raw tool payload into Asana. If the tool is missing or the
call times out, go straight to escalation.

`decide --dry-run` prints the call it would make and does not invoke it.

## Coordination

Escalation never waits for a person. `escalate` comments on the card, sets
Status to stuck and Worker to this runner, and returns. It refuses first
when the card is assigned to someone else, or when the card or an ancestor
is held or owned by someone else. An ancestor does not have to sit on a
configured board. Optional targets,
all from config except the Slack URL:

- `coordination.waiting_on_owner_project`: a new task in that project. Name,
  not a gid. `priority_field` plus numeric `priority` sets that number on
  the new task only.
- `coordination.github_issue`: a GitHub issue on `--repo owner/name`.
- `coordination.slack_webhook_env`: environment variable **name** whose
  value is the incoming webhook URL. The URL is not written to the card,
  the summary, or the config.

```bash
python3 "<plugin-root>/scripts/asana_work_picker.py" escalate --config work-picker.config.yaml \
  --task TASK_GID --reason "What is unclear" --repo owner/name
```

The stuck comment is always posted. It is the marker a later run uses to
see that the question was answered. `--dry-run` prints the comment and the
targets and writes nothing.

On a later run, a stuck card is resumed when a non-runner comment appears
after the stuck comment, or when a GitHub issue linked from that comment is
closed. Until then it stays skipped.

## Summary

Write a JSON object with `worker`, `projects`, `field_changes`, `picks`,
`blocked` (`name`, `waiting_on`), `cycles`, `advisor` (`question`, `gist`),
`escalations` (`name`, `reason`, `links`), and `outcomes` (`name`, `result`,
`pr`). Then:

```bash
python3 "<plugin-root>/scripts/asana_work_picker.py" summary --config work-picker.config.yaml --from summary.json
```

The same text is printed and, when `summary_task` is a task name or gid in
the gitignored config, posted as a comment on that card. Empty `summary_task`
prints stdout only. `--dry-run` does not post.

## Holds and repos

Title, tag, and repo patterns are case-insensitive substrings. The built-in
list covers finance, billing, trading, auth, cookie, DNS, prod DB, and
infra. Omit `holds` to keep that list. An explicit `holds` mapping replaces
the built-in lists; it does not extend them. Each of `title`, `tags`, and
`repos` replaces that list, and a missing list is empty. The example file
lists the full built-in set, including the `prod db` tag. `repos.allow`
is an exact `owner/name` list; empty means no allow-list. `repos.deny` is a
substring list. A hold or a deny is final.

## Local model endpoint

The runner may point its own client at an OpenAI-compatible endpoint,
including a local server, through that client's configuration. This plugin
does not read or set that endpoint, and the work-picker config has no field
for it.
