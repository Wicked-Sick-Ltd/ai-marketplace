# Google Antigravity & Gemini CLI

Google Antigravity (`agy` CLI, Antigravity 2.0 desktop app, and Antigravity IDE) supersedes the deprecated standalone Gemini CLI workflow across our hosts.

- **Antigravity (`agy` CLI, Antigravity 2.0, IDE):** Global plugins live under `~/.gemini/config/plugins/<name>/` (with `plugin.json`, optional `mcp_config.json`, `hooks.json`, `rules/AGENTS.md`, and `skills/<skill>/SKILL.md`), or can be staged for the CLI via `agy plugin install <local-path>` and verified with `agy plugin list`. Workspace-level plugins can also be declared via `.agents/plugins.json`.
- **Legacy Gemini CLI fallback:** Standalone `gemini` CLI reads `gemini-extension.json` at the plugin repository root (`gemini extensions install https://github.com/Wicked-Sick-Ltd/<plugin> --ref <sha>`).

## Ponytail

[Ponytail](https://github.com/DietrichGebert/ponytail) reviewed baseline is **5.3.3** (`ebd1742556064e4e87d94a8060ab19626d48bef8`).

### Antigravity (`~/.gemini/config/plugins/ponytail`)

Install the reviewed 5.3.3 revision into `~/.gemini/config/plugins/ponytail/` (with `plugin.json`, `rules/AGENTS.md`, and `skills/ponytail*/SKILL.md`) or stage a local checkout via `agy plugin install <local-ponytail-path>`. Antigravity loads `rules/AGENTS.md` automatically whenever the `ponytail` plugin is enabled, and exposes `/ponytail`, `/ponytail-review`, `/ponytail-audit`, `/ponytail-debt`, `/ponytail-gain`, and `/ponytail-help`. See the full setup in [ai-gemini-repo/docs/ponytail.md](https://github.com/Wicked-Sick-Ltd/ai-gemini-repo/blob/main/docs/ponytail.md).

### Legacy Gemini CLI

```bash
gemini extensions install https://github.com/DietrichGebert/ponytail --ref ebd1742556064e4e87d94a8060ab19626d48bef8
gemini extensions list
```

Start a new session and use `/ponytail-help` or `/ponytail-review`. It does not reuse Claude/Codex lifecycle hooks on standalone Gemini CLI.

## Token usage

`token-usage` **0.9.0** at `39cbb737084bf4f8aaa0c17b8cd1c560f6a0a47c` supplies an Antigravity plugin bundle (`plugin.json`, `mcp_config.json`, `skills/report/SKILL.md`), an Antigravity `transcript.jsonl` + legacy Gemini JSON/JSONL session adapter (`--runtime gemini`), and a legacy `gemini-extension.json`. That commit does not include the unreleased `cursor-cloud` runtime on upstream `main`. See [token-usage](../docs/token-usage.md).

### Antigravity (`~/.gemini/config/plugins/token-usage` or `agy plugin install`)

From a pinned checkout of `Wicked-Sick-Ltd/token-usage`, copy or link the plugin into `~/.gemini/config/plugins/token-usage` (or run `agy plugin install <path-to-token-usage>` and `agy plugin list` when using the `agy` CLI). Antigravity discovers both the `report` skill and the `token-usage` stdio MCP server (`session_cost`, `history`, `insights`, `diff`, `top_consumers`), reading Antigravity transcripts under `~/.gemini/antigravity*/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` as well as legacy `~/.gemini/tmp/*/chats/` recordings.

### Legacy Gemini CLI

```bash
gemini extensions install https://github.com/Wicked-Sick-Ltd/token-usage --ref 39cbb737084bf4f8aaa0c17b8cd1c560f6a0a47c
gemini extensions list
gemini mcp list
```

It reads local recordings and nested agents; unknown model prices stay unknown. It does not add Claude-style budget nudges. See [verification and limitations](../docs/token-usage.md) before rolling it out.

## Public Universe

The astronomy plugin ships `plugin.json`, `gemini-extension.json`, one public HTTP MCP server (`publicuniverse`) and seven shared skills. The source repository is `Wicked-Sick-Ltd/public-universe`. See [catalogue notes](../docs/publicuniverse.md).

The command below matches the Claude, Codex and Copilot pin: **0.4.1** at `bb5919e47e8c8e1eb66c2fc5dcdba9bbc51b2f56`. That tree's `mcp.json` still says `https://api.sol.wickedsick.com/mcp`. The alias answers. Cursor's vendored copy is 0.4.2 and advertises `https://api.publicuniverse.net/mcp`. Upstream `main` (`4d7fee039221247817b6ee7251a0a2970b6d66aa`) also advertises the new host. This command is not that commit.

```bash
# Legacy Gemini CLI — same SHA as the Claude/Codex/Copilot catalogs
gemini extensions install https://github.com/Wicked-Sick-Ltd/public-universe --ref bb5919e47e8c8e1eb66c2fc5dcdba9bbc51b2f56
gemini extensions list
gemini skills list
```

Windows local installation and discovery of 0.3.0 passed with Gemini CLI 0.62.0 on Node 24.21.0. That check is not a 0.4.2 acceptance pass. There are no extension hooks or credentials.

## PR Flow

Canonical package: [Wicked-Sick-Ltd/pr-flow](https://github.com/Wicked-Sick-Ltd/pr-flow) **1.1.5** at `4d1dc387bc618b32ae2120aa6603bf9914ff5218`, the same commit Claude, Codex, Copilot and Cursor pin. This repository does not vendor that tree and does not add a Gemini JSON catalog. GitHub access to the private repository is required until it is published.

### Legacy Gemini CLI

```bash
gemini extensions install https://github.com/Wicked-Sick-Ltd/pr-flow --ref 4d1dc387bc618b32ae2120aa6603bf9914ff5218
gemini extensions list
```

### Antigravity

From a checkout of that commit, copy or link the repository into `~/.gemini/config/plugins/pr-flow`, or run `agy plugin install <path-to-pr-flow>` and `agy plugin list`. The tree ships `plugin.json` and `skills/`.

## Fleet presence & workflow plugins (`ai-gemini-repo`)

Unlike standalone Gemini CLI (which had no session lifecycle hooks), **Google Antigravity natively supports `<plugin_dir>/hooks.json`** with `SessionStart`, `PreInvocation`, `PostInvocation`, `PreToolUse`, `PostToolUse`, and `Stop` events. Antigravity fleet-presence hooks bind `SessionStart`, `PreInvocation`, and `Stop` to `coordctl.py --vendor gemini`. Standalone Gemini CLI remains unsupported for `wizzo-fleet-presence`.

## Obsidian

`obsidian` **1.2.0** at `cd51b7076a1207c805cf1d95da4c56cb96bbe859` is the Wicked Sick review of [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (MIT, Copyright (c) 2026 Steph Ango). The pin is `Wicked-Sick-Ltd/obsidian-skills` on `wicked-main`, path `plugins/obsidian`. That commit is the merge of pull request #1. It installs three instruction-only skills: `obsidian-markdown`, `obsidian-bases`, and `json-canvas`. No shell, network, or credentials.

`gemini-extension.json` is at the repository root. The `skills` symlink there points at `plugins/obsidian/skills/`. Use this commit. The repository default branch is not this review.

### Antigravity (`~/.gemini/config/plugins/obsidian` or `agy plugin install`)

From a checkout of that commit, install `plugins/obsidian` (it has `plugin.json` and `skills/`). Copy or link it to `~/.gemini/config/plugins/obsidian`, or run `agy plugin install <path-to-plugins/obsidian>` and `agy plugin list`.

### Legacy Gemini CLI

```bash
gemini extensions install https://github.com/Wicked-Sick-Ltd/obsidian-skills --ref cd51b7076a1207c805cf1d95da4c56cb96bbe859
gemini extensions list
gemini skills list
```

## Amiga decoding

`amiga-decoding` 1.0.0 is the vendored directory `plugins/amiga-decoding/` in this repository (skill `amiga-adf-decompile`). `gemini-extension.json` is at the root of that directory. It is instructions only. Python disk utilities are not part of the plugin.

Clone this repository, then install that directory:

```bash
gemini extensions install /path/to/ai-marketplace/plugins/amiga-decoding
gemini extensions list
```

`onboarding` and `product-lifecycle` install from this repository (`plugins/onboarding`, `plugins/product-lifecycle`). Each directory has `plugin.json` and `gemini-extension.json`. `session-lifecycle`, `estate-maintenance` and `wizzo-fleet-presence` stay in private host repositories and need GitHub read access. See [Private plugins](../docs/private-plugins.md).

The private [ai-gemini-repo](https://github.com/Wicked-Sick-Ltd/ai-gemini-repo) still ships compiled Antigravity copies of the private plugins. This repository does not pin that repo in a JSON catalog. `pr-flow` installs from `Wicked-Sick-Ltd/pr-flow` at the commit in the section above. The Ponytail runtime remains in upstream Ponytail.

## Red-team review

`red-team-review` 1.0.0 is the directory `plugins/red-team-review/` in this repository (skill `red-team-review`). `plugin.json` and `gemini-extension.json` are at the root of that directory. The package ships no tool, network client or credential file. Carrying out the review may use the host's tools and the network to read code, live behaviour and official documentation. It is an adversarial fact-check and a pre-mortem. The reviewer did not author the work and does not fix it. For code, pair it with an independent code review.

Clone this repository, then install that directory on the host you use.

### Antigravity (`~/.gemini/config/plugins/red-team-review` or `agy plugin install`)

From a checkout of this repository, install `plugins/red-team-review` (it has `plugin.json` and `skills/`). Copy or link it to `~/.gemini/config/plugins/red-team-review`, or run `agy plugin install <path-to-plugins/red-team-review>` and `agy plugin list`.

### Legacy Gemini CLI

```bash
gemini extensions install /path/to/ai-marketplace/plugins/red-team-review
gemini extensions list
```

## Asana work picker

`asana-work-picker` 1.0.0 is the directory `plugins/asana-work-picker/` in this repository (skill `asana-work-picker`). `plugin.json` and `gemini-extension.json` are at the root of that directory. The helper is `scripts/asana_work_picker.py` (Python 3.9+, standard library). `plan` is read-only. A live run needs `ASANA_ACCESS_TOKEN` in the environment and `gh`. The default land policy is needs-review. `pr-flow` is installed separately.

Clone this repository, then install that directory on the host you use.

### Antigravity (`~/.gemini/config/plugins/asana-work-picker` or `agy plugin install`)

From a checkout of this repository, install `plugins/asana-work-picker` (it has `plugin.json` and `skills/`). Copy or link it to `~/.gemini/config/plugins/asana-work-picker`, or run `agy plugin install <path-to-plugins/asana-work-picker>` and `agy plugin list`.

### Legacy Gemini CLI

```bash
gemini extensions install /path/to/ai-marketplace/plugins/asana-work-picker
gemini extensions list
```

## BounceIQ

`bounceiq` 1.0.0 is the directory `plugins/bounceiq/` in this repository (skills `validate-email`, `clean-contact-list`, and `check-domain`). `plugin.json` and `gemini-extension.json` are at the root of that directory. The remote MCP server is `https://mcp.bounceiq.com/mcp` (Streamable HTTP). Set `BOUNCEIQ_API_KEY` in the environment the extension inherits. The header is `Authorization: Bearer ${BOUNCEIQ_API_KEY}`. `biq_live_` keys are issued by BounceIQ support or created with `php artisan bounceiq:api-key:create`. Do not commit a key. `check_domain_deliverability` and `get_credits` are read-only. `verify_email` and `verify_emails_batch` consume credits (`readOnlyHint: false`). See [catalogue notes](../docs/bounceiq.md).

Clone this repository, then install that directory on the host you use.

### Antigravity (`~/.gemini/config/plugins/bounceiq` or `agy plugin install`)

From a checkout of this repository, install `plugins/bounceiq` (it has `plugin.json`, `mcp_config.json`, and `skills/`). Copy or link it to `~/.gemini/config/plugins/bounceiq`, or run `agy plugin install <path-to-plugins/bounceiq>` and `agy plugin list`.

### Legacy Gemini CLI

```bash
gemini extensions install /path/to/ai-marketplace/plugins/bounceiq
gemini extensions list
```

## TextExpander

`textexpander` 1.0.0 is the directory `plugins/textexpander/` in this repository. It connects to TextExpander's own remote MCP server at `https://mcp.textexpander.com/mcp` (Streamable HTTP) and signs in with OAuth. It has no skills and no key. From a checkout of this repository:

```bash
agy plugin install /path/to/ai-marketplace/plugins/textexpander
gemini extensions install /path/to/ai-marketplace/plugins/textexpander
```

## Agent workflows

`agent-workflows` 1.2.0 is skills only. `ultracode` is a parallel-agent fan-out with scope, understand, change and verify stages. `ultrareview` is an adversarial review council with a rebuttal round and a judge, read-only by default.

Claude, Cursor, Codex and Copilot pin the public repository [Wicked-Sick-Ltd/agent-workflows](https://github.com/Wicked-Sick-Ltd/agent-workflows). This page does not add a JSON catalog entry for Gemini. The canonical `red-team-review` package remains `plugins/red-team-review` in this repository. Claude Code also has ultracode built in; the other four catalogs still list the public package so the rest of the skills are available.
