# Changelog

## 1.0.0

- First public package. Scan matching Asana projects, skip claimed and held
  cards, respect dependencies and incomplete subtasks, and hand a fixable
  card to pr-flow.
- `plan` / `dry-run` reports picks, blocked cards, cycles, and field changes
  without writing.
- `ensure_fields` adds Status, Worker, and Responsible bot when they are
  missing, reusing a workspace field of the same name. Additive only.
- Optional advisor MCP tool (timeout 60s). Advice does not override holds
  or the land policy.
- Non-blocking escalation to an Asana comment, an optional waiting-on-owner
  task, a GitHub issue, and a Slack webhook URL from the environment.
  Later runs resume a stuck card when the question is answered.
- Default land policy is `needs-review`.
