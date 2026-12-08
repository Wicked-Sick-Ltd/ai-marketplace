# onboarding

Check whether this machine has the local tooling, then say exactly what is left.
The check is read-only. It does not install or commit.

Install this package from the public catalogue at `./plugins/onboarding`.
Claude and Copilot invoke `/onboarding:onboard` for the status check and
`/onboarding:verify-setup` when something is missing. Codex invokes `$onboard`
and `$verify-setup`. Cursor uses the skill names `onboard` and `verify-setup`.

## What it checks

1. Prerequisites: git, the agent CLI, authenticated `gh`, Node, and the 1Password CLI when you use it for org secrets.
2. A portfolio root from `WS_PORTFOLIO_ROOT` that holds `.remember/` and is not itself a git repository.
3. The plugins for the selected profile (`dev` or `owner`).
4. Secret access, if you use 1Password. Supply your own reference. This package does not name a vault, an item, or a field. Never print the value.

The one-command bootstrap stays in the private vendor checkout and needs GitHub read access.
Claude runs `scripts/bootstrap.sh`. Codex previews with `python scripts/bootstrap.py` and installs with `--apply`.
Cursor and Copilot install this package from the catalogue. They do not run that bootstrap. When they have no portfolio root, create it with `WS_PORTFOLIO_ROOT`, a `.remember/` directory, and a `CONVENTIONS.md`. A machine is not failed because `codex` is absent.
`dev` does not install the twin or presence hooks. `owner` adds the twin. Fleet presence stays a separate install.
