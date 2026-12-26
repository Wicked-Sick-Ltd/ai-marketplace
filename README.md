# Wicked Sick AI marketplace

Cross-host catalogue for agent plugins published by [Wicked Sick Ltd](https://wickedsick.com). This repository is the **headline marketplace** for Cursor team marketplace review: import `Wicked-Sick-Ltd/ai-marketplace` and install the featured Cursor plugins from paths inside this repo.

Plugin behaviour lives in each plugin's own upstream repository. For Cursor, we **vendor** `token-usage`, `publicuniverse`, `amiga-decoding`, and `obsidian` under `plugins/` so the Team Marketplace can resolve them as in-repo paths (Cursor's published importer resolves `source` as a directory in this repository). See each plugin's `VENDORED.md` for the upstream repo and commit. Those copies can lag upstream `main`; the `VENDORED.md` files say when they do. **red-team-review**, **asana-work-picker**, **bounceiq**, and **textexpander** are the first-party packages in `plugins/red-team-review/`, `plugins/asana-work-picker/`, `plugins/bounceiq/`, and `plugins/textexpander/`. **pr-flow** is not vendored: every host pins [Wicked-Sick-Ltd/pr-flow](https://github.com/Wicked-Sick-Ltd/pr-flow) at `4d1dc387bc618b32ae2120aa6603bf9914ff5218`.

Other hosts (Claude Code, Codex, Copilot, Gemini) use commit-pinned remote sources in their index files in this same repository. **amiga-decoding** is the exception: every host installs the vendored directory in this public repository, because the upstream checkouts are private. **red-team-review**, **asana-work-picker**, **bounceiq**, and **textexpander** are first-party and published in this repository; every host installs `plugins/red-team-review/`, `plugins/asana-work-picker/`, `plugins/bounceiq/`, and `plugins/textexpander/`. Each `VENDORED.md` records that there is no separate upstream pin. A host's version can differ from the Cursor copy when the pins do.

## Featured plugins (Cursor)

| Plugin | Version in this tree | What it does | Upstream |
| --- | --- | --- | --- |
| **token-usage** | 0.9.0 at `39cbb737084bf4f8aaa0c17b8cd1c560f6a0a47c` | Token profiler: attribute usage to activities, query history via MCP, optional hook-based attribution. Estimates API list prices; not a subscription bill. This copy reads an explicit Cursor Cloud Agent export `.json`. It does not include upstream's unreleased `cursor-cloud` Admin API runtime. | [token-usage](https://github.com/Wicked-Sick-Ltd/token-usage) |
| **publicuniverse** | 0.4.2 at `8b1e7b348067194d5a400f6bf16a0144a51d74aa` | Astronomy skills and a public MCP server: tonight's sky, lessons, fact-checking, and catalogue exploration. This copy calls `https://api.publicuniverse.net/mcp`. No API key for interactive MCP. | [public-universe](https://github.com/Wicked-Sick-Ltd/public-universe) |
| **pr-flow** | 1.1.5 at `4d1dc387bc618b32ae2120aa6603bf9914ff5218` (not vendored) | Pull-request lifecycle skills (`landing-prs`, `pr`) and `pr-wait.sh`. A finished PR is opened ready for review. Waits for CI and reviewer bots, then fixes or answers every finding. | [pr-flow](https://github.com/Wicked-Sick-Ltd/pr-flow) |
| **amiga-decoding** | 1.0.0 | Works with any AI agent. Evidence-led Amiga ADF extraction and decompilation to exhaustion, with separate disk, content and semantic coverage. Instructions only. | This repository, `plugins/amiga-decoding/` |
| **obsidian** | 1.2.0 at `cd51b7076a1207c805cf1d95da4c56cb96bbe859` | Vetted Obsidian format skills: Obsidian Flavored Markdown, Bases (`.base`) and JSON Canvas. Instruction-only; no shell, network or credentials. | [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (MIT, Copyright (c) 2026 Steph Ango). This catalog pins the reviewed fork [Wicked-Sick-Ltd/obsidian-skills](https://github.com/Wicked-Sick-Ltd/obsidian-skills) `plugins/obsidian` on `wicked-main`. |
| **red-team-review** | 1.0.0 | Adversarial fact-check and pre-mortem for a claim, plan, launch or merge. The reviewer did not author the work and does not fix it. Instructions only. | This repository, `plugins/red-team-review/` |
| **asana-work-picker** | 1.0.0 | Scan matching Asana projects, claim a fixable card, and hand the pull request to pr-flow. Read-only until a card is claimed. Default land policy is needs-review. | This repository, `plugins/asana-work-picker/` |
| **bounceiq** | 1.0.0 | Validate one email, clean a contact list, or check a domain's MX, SPF and DMARC. Calls `https://mcp.bounceiq.com/mcp` with `BOUNCEIQ_API_KEY`. | This repository, `plugins/bounceiq/` |
| **textexpander** | 1.0.0 | Connect to TextExpander's official remote MCP server for snippet management. Calls `https://mcp.textexpander.com/mcp`; sign in with OAuth, no key. | This repository, `plugins/textexpander/` |

Vendored paths: `plugins/token-usage/`, `plugins/publicuniverse/`, `plugins/amiga-decoding/`, `plugins/obsidian/`. First-party paths: `plugins/red-team-review/`, `plugins/asana-work-picker/`, `plugins/bounceiq/`, `plugins/textexpander/`.

Claude, Codex and Copilot do not install the token-usage or publicuniverse directories. They install the SHAs in the inventory below. `pr-flow` is the same SHA on every host, `4d1dc387bc618b32ae2120aa6603bf9914ff5218` (manifests 1.1.5). For `publicuniverse` that pin is 0.4.1, whose MCP URL is still `https://api.sol.wickedsick.com/mcp`. Both Public Universe hosts answer; there is no redirect. **amiga-decoding** is the other way around: every host installs `plugins/amiga-decoding/` from this public repository. **red-team-review** is the same shape: every host installs `plugins/red-team-review/` from this public repository. **asana-work-picker** is the same shape: every host installs `plugins/asana-work-picker/` from this public repository. **bounceiq** is the same shape: every host installs `plugins/bounceiq/` from this public repository. Its MCP URL is `https://mcp.bounceiq.com/mcp`. **obsidian** is pinned at `cd51b7076a1207c805cf1d95da4c56cb96bbe859` on `wicked-main`, path `plugins/obsidian`. Claude, Codex and Copilot install that remote subdirectory. Cursor installs the vendored copy of the same commit. Upstream is [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (MIT, Copyright (c) 2026 Steph Ango).

## Install in Cursor (team marketplace)

1. **Admin:** In the Cursor dashboard, open **Plugins → Team Marketplaces → Import from Repo** and import `https://github.com/Wicked-Sick-Ltd/ai-marketplace`.
2. Turn on **Auto Refresh** if you want the catalog to track new commits on this repo.
3. Grant your team access to the marketplace.
4. **Developers:** **Cursor Settings → Plugins**, open the Wicked Sick marketplace, and install **token-usage**, **publicuniverse**, **amiga-decoding**, **obsidian**, **red-team-review**, **asana-work-picker**, **bounceiq**, and/or **textexpander**. The same marketplace includes **onboarding** and **product-lifecycle**. Team access from step 3 is enough for those two: they are directories in this repository and do not need another import. Enable the bundled MCP servers when prompted.
5. **pr-flow:** import `https://github.com/Wicked-Sick-Ltd/pr-flow` as well. The catalog entry records that commit, and Cursor's importer still loads plugin files from the imported repository. GitHub access to that private repository is required until it is published.

Detailed Cursor notes (formats, vendoring rationale, Cloud Agents, verification): [`docs/cursor-integration.md`](docs/cursor-integration.md).

**Requirements:** Python 3.9+ on the PATH for **token-usage** (stdio MCP and hooks) and for **asana-work-picker**. **publicuniverse** uses the remote HTTP MCP server in the plugin README. **bounceiq** uses `https://mcp.bounceiq.com/mcp` and `BOUNCEIQ_API_KEY` (a `biq_live_` key issued by BounceIQ support or `php artisan bounceiq:api-key:create`). **pr-flow** needs authenticated `gh`, Bash, `jq`, and GitHub access to `Wicked-Sick-Ltd/pr-flow`. **asana-work-picker** also needs `gh` and `ASANA_ACCESS_TOKEN` in the environment for a live run; `plan` is read-only. **amiga-decoding**, **obsidian**, and **red-team-review** are instructions only.

Cloud Agents do not inherit a laptop's Cursor plugins. See [Token usage and Cloud Agents](docs/token-usage.md#cursor-cloud-agents).

## Other agents

```bash
# Claude Code (also used by Grok Build for this catalog)
claude plugin marketplace add Wicked-Sick-Ltd/ai-marketplace

# Codex CLI
codex plugin marketplace add Wicked-Sick-Ltd/ai-marketplace --sparse .agents/plugins
```

Then install plugins by name from that marketplace (for example `claude plugin install token-usage@wickedsick`, or `/plugin install amiga-decoding@wickedsick`). Copilot CLI, Gemini, and Codex workflow details are in the host-specific index files listed below. **amiga-decoding**, **red-team-review**, **asana-work-picker**, **bounceiq**, **textexpander**, **onboarding** and **product-lifecycle** are directories in this checkout. A Codex `--sparse .agents/plugins` add omits those `plugins/` directories; add the full marketplace before installing them.

### Upgrade everything on a machine

`scripts/upgrade-agents.sh` upgrades each agent CLI that is installed (Claude Code, Codex, Antigravity `agy`, Copilot CLI, `cursor-agent`), then adds these marketplaces where missing, installs the essential plugins and updates the installed ones. Antigravity has no marketplace command, so its plugins are installed from the `ai-gemini-repo` `plugins.json` catalog at the pinned commits. It runs on macOS, Linux and Windows under Git Bash. `--dry-run` prints the commands without running them; `--help` lists the options and the plugin sets. A copy installed with Homebrew or Chocolatey is also upgraded through that package manager. `--install-missing` also installs any of those CLIs that is absent, with the vendor's own installer (PowerShell or WinGet on Windows). Verified on macOS with Claude Code, Codex, `agy` and `cursor-agent`; the Copilot steps, the Windows path, and `--install-missing` for anything but the Cursor CLI are untested.

## Catalog indexes

| Client | File | Notes |
| --- | --- | --- |
| Cursor | `.cursor-plugin/marketplace.json` | In-repo paths for vendored plugins, including onboarding and product-lifecycle. External plugins use a `github` pin and sha, with `path` when the plugin is a subdirectory. Marketplace `metadata.version` is `0.5.0`. |
| Claude Code / Grok | `.claude-plugin/marketplace.json` | GitHub SHA pins, except amiga-decoding, red-team-review, asana-work-picker, bounceiq, textexpander, onboarding and product-lifecycle at `./plugins/<name>`. Marketplace name `wickedsick`. |
| ChatGPT / Codex | `.agents/plugins/marketplace.json` | Native Codex packages, SHA pins, except amiga-decoding, red-team-review, asana-work-picker, bounceiq, textexpander, onboarding and product-lifecycle at `./plugins/<name>` |
| Copilot CLI | `.github/plugin/marketplace.json` | SHA pins, except amiga-decoding, red-team-review, asana-work-picker, bounceiq, textexpander, onboarding and product-lifecycle at `./plugins/<name>`. Marketplace `metadata.version` is `0.1.0`. |
| Antigravity / Gemini | [`gemini/README.md`](gemini/README.md) | Antigravity (`~/.gemini/config/plugins/`, `agy plugin`) and legacy Gemini CLI. No JSON catalog. |

## Catalog inventory

Versions and SHAs are the values in the index files and `VENDORED.md` files on this branch. They are not a claim that upstream `main` is the same commit.

| Plugin | Claude | Codex | Copilot | Cursor | Gemini |
| --- | --- | --- | --- | --- | --- |
| token-usage | 0.9.0 `39cbb737084bf4f8aaa0c17b8cd1c560f6a0a47c` | same SHA | 0.9.0, same SHA | 0.9.0 vendored at that SHA | `--ref` that SHA |
| publicuniverse | 0.4.1 `bb5919e47e8c8e1eb66c2fc5dcdba9bbc51b2f56` | same SHA | 0.4.1, same SHA | 0.4.2 vendored at `8b1e7b348067194d5a400f6bf16a0144a51d74aa` | `--ref` the 0.4.1 SHA |
| pr-flow | 1.1.5 `4d1dc387bc618b32ae2120aa6603bf9914ff5218` | same SHA, no version field | 1.1.5, same SHA | 1.1.5, same SHA | `--ref` that SHA |
| amiga-decoding | 1.0.0, `./plugins/amiga-decoding` | same directory, no version field | 1.0.0, same directory | 1.0.0, this directory | this directory (`gemini/README.md`) |
| obsidian | 1.2.0 `cd51b7076a1207c805cf1d95da4c56cb96bbe859` (`wicked-main` `plugins/obsidian`) | same SHA, no version field | 1.2.0, same SHA | 1.2.0 vendored at that SHA | `--ref` that SHA (`gemini/README.md`) |
| red-team-review | 1.0.0, `./plugins/red-team-review` | same directory, no version field | 1.0.0, same directory | 1.0.0, this directory | this directory (`gemini/README.md`) |
| asana-work-picker | 1.0.0, `./plugins/asana-work-picker` | same directory, no version field | 1.0.0, same directory | 1.0.0, this directory | this directory (`gemini/README.md`) |
| bounceiq | 1.0.0, `./plugins/bounceiq` | same directory, no version field | 1.0.0, same directory | 1.0.0, this directory | this directory (`gemini/README.md`) |
| textexpander | 1.0.0, `./plugins/textexpander` | same directory, no version field | 1.0.0, same directory | 1.0.0, this directory | this directory (`gemini/README.md`) |
| ponytail | 5.3.3 `ebd1742556064e4e87d94a8060ab19626d48bef8` | same SHA | 5.3.3, same SHA | 5.3.3, same SHA (`github` pin) | install guide only |
| wizzo-fleet-presence | 0.1.0 `a41deeb46c1bb016676ec55821dc3fb985586b0f` (`ai-claude-repo` `plugins/wizzo-fleet-presence`) | `06f5c0a19808e91ccc53bba9111346fdbb86ee23` (`ai-codex-repo` `plugins/wizzo-fleet-presence`) | `700bd8155baabe38b11c3abf271338d752024dc5` (`ai-copilot-repo` `plugins/wizzo-fleet-presence`) | `44908d0accdcaa2de6520bd395d43c6bffc79e77` (`ai-cursor-repo` `plugins/wizzo-fleet-presence`) | not in this index |
| estate-maintenance | `fdea66a23473481e5a11d9ba178ec6850014d3e0` (`ai-claude-repo` `plugins/estate-maintenance`) | `06f5c0a19808e91ccc53bba9111346fdbb86ee23` (`ai-codex-repo` `plugins/estate-maintenance`) | `700bd8155baabe38b11c3abf271338d752024dc5` (`ai-copilot-repo` `plugins/estate-maintenance`) | `44908d0accdcaa2de6520bd395d43c6bffc79e77` (`ai-cursor-repo` `plugins/estate-maintenance`) | not in this index |
| onboarding | 1.0.0, `./plugins/onboarding` | same directory, no version field | 1.0.0, same directory | 1.0.0, this directory | this directory (`gemini-extension.json`) |
| product-lifecycle | 1.0.1, `./plugins/product-lifecycle` | same directory, no version field | 1.0.1, same directory | 1.0.1, this directory | this directory (`gemini-extension.json`) |
| session-lifecycle | `fdea66a23473481e5a11d9ba178ec6850014d3e0` (`ai-claude-repo` `plugins/session-lifecycle`) | `d55f2c14259f3079aad43763d46a25bc4b06edfd` (`ai-codex-repo` `plugins/session-lifecycle`) | `700bd8155baabe38b11c3abf271338d752024dc5` (`ai-copilot-repo` `plugins/session-lifecycle`) | `44908d0accdcaa2de6520bd395d43c6bffc79e77` (`ai-cursor-repo` `plugins/session-lifecycle`) | not in this index |
| agent-workflows (`ultracode`, `ultrareview`, and three more skills) | 1.2.0 `8d51c2a182668efee8490c9f456e1429de5a7a6a` (`Wicked-Sick-Ltd/agent-workflows`) | same SHA, no version field | 1.2.0, same SHA | 1.2.0, same SHA | no JSON catalog; see [`gemini/README.md`](gemini/README.md) |
| helioadditive-dragon | 0.1.1 `8bc7a5fb50a80e609ce73544b081219a901041ec` (`Helio-Additive/ai-plugins` `plugins/dragon/_generated/anthropic`, `main`) | 0.1.1, same SHA, `plugins/dragon/_generated/codex` | no Copilot package in Helio-Additive/ai-plugins | no Cursor variant in Helio-Additive/ai-plugins | not in this index |
| scripting | 0.1.1 `8bc7a5fb50a80e609ce73544b081219a901041ec` (`Helio-Additive/ai-plugins` `plugins/scripting/_generated/anthropic`, `main`) | 0.1.1, same SHA, `plugins/scripting/_generated/codex` | no Copilot package in Helio-Additive/ai-plugins | no Cursor variant in Helio-Additive/ai-plugins | not in this index |
| helioadditive-slicing | 0.1.1 `8bc7a5fb50a80e609ce73544b081219a901041ec` (`Helio-Additive/ai-plugins` `plugins/slicing/_generated/anthropic`, `main`) | 0.1.1, same SHA, `plugins/slicing/_generated/codex` | no Copilot package in Helio-Additive/ai-plugins | no Cursor variant in Helio-Additive/ai-plugins | not in this index |

`helioadditive-dragon`, `scripting` and `helioadditive-slicing` are third-party plugins from [Helio-Additive/ai-plugins](https://github.com/Helio-Additive/ai-plugins), pinned to `8bc7a5fb50a80e609ce73544b081219a901041ec` on `main` (Helio AI Plugins License, Copyright © 2026 Helio Additive, Inc.). The catalog name `scripting` is Helio's own name; it does not clash with an existing entry. Claude installs `plugins/<plugin>/_generated/anthropic`. Codex installs `plugins/<plugin>/_generated/codex`. Generated hosts at that commit are anthropic, codex, openai and kimi. There is no `plugins/*/_generated/cursor` directory and no `.cursor-plugin` manifest.

Third-party pin: helioadditive-dragon, scripting and helioadditive-slicing at `8bc7a5fb50a80e609ce73544b081219a901041ec` — no Cursor variant in Helio-Additive/ai-plugins; no Copilot package in Helio-Additive/ai-plugins.

Codex descriptions, from `.agents/plugins/marketplace.json`:

- **estate-maintenance** — repository maintenance, findings triage and scanning setup. Dry-run by default.
- **onboarding** — check prerequisites, installed Codex plugins and portfolio setup.
- **product-lifecycle** — product scope, research, opportunity scoring, pricing, go-to-market and inventory updates.
- **session-lifecycle** — startup and shutdown skills, a portable handoff log, and native lifecycle hooks.
- **wizzo-fleet-presence** — optional fleet-presence hooks. Presence is self-reported; install and trust on each machine.
- **amiga-decoding** — evidence-led Amiga ADF extraction and decompilation to exhaustion, with separate disk, content and semantic coverage. Installed from `plugins/amiga-decoding/` in this repository.
- **red-team-review** — adversarial fact-check and pre-mortem for a claim, plan, launch or merge. The reviewer did not author the work and does not fix it. Installed from `plugins/red-team-review/` in this repository. Instructions only.
- **asana-work-picker** — scan matching Asana projects, claim a fixable card, and hand the pull request to pr-flow. Installed from `plugins/asana-work-picker/` in this repository. `plan` is read-only. Default land policy is needs-review.
- **bounceiq** — validate one email, clean a contact list, or check a domain's MX, SPF and DMARC. Installed from `plugins/bounceiq/` in this repository. Calls `https://mcp.bounceiq.com/mcp` with `BOUNCEIQ_API_KEY`.
- **textexpander** — connect to TextExpander's official remote MCP server for snippet management. Installed from `plugins/textexpander/` in this repository. Calls `https://mcp.textexpander.com/mcp` and signs in with OAuth.
- **obsidian** — vetted Obsidian format skills: Obsidian Flavored Markdown, Bases (`.base`) and JSON Canvas. Instruction-only. Upstream [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (MIT, Copyright (c) 2026 Steph Ango). Codex installs `plugins/obsidian` from [Wicked-Sick-Ltd/obsidian-skills](https://github.com/Wicked-Sick-Ltd/obsidian-skills) at `cd51b7076a1207c805cf1d95da4c56cb96bbe859` (`wicked-main`).
- **helioadditive-dragon** — prepare, run, monitor and retrieve Helio Dragon thermal workflows. Third-party, pinned to `8bc7a5fb50a80e609ce73544b081219a901041ec`.
- **scripting** — generate typed Helio GraphQL clients from a fresh schema. Third-party, same pin. Helio's plugin name does not clash with another catalog entry.
- **helioadditive-slicing** — create, monitor and retrieve Helio Additive slicing jobs. Third-party, same pin.

`wizzo-fleet-presence` on Claude is the same idea for Claude Code hooks. It is fail-open. The hub credential stays in the operator's local config and is not in this repository.

`agent-workflows` 1.2.0 is the public repository [Wicked-Sick-Ltd/agent-workflows](https://github.com/Wicked-Sick-Ltd/agent-workflows). `ultracode` is a parallel-agent fan-out with scope, understand, change and verify stages. `ultrareview` is an adversarial review council with a rebuttal round and a judge, read-only by default. The same package also ships `directory-submission-pack`, `say-it-then-do-it`, and a copy of the `red-team-review` skill. The canonical catalog plugin for that skill remains `plugins/red-team-review` in this repository. Installing both packages gives two copies of the skill. Claude Code also has ultracode built in; the catalog still lists this package so the other skills are available.

`onboarding` and `product-lifecycle` install from this repository. Their skill text does not name a vault or a secret. Supply your own 1Password reference if a check needs one.

Private plugins (`estate-maintenance`, `session-lifecycle`, `wizzo-fleet-presence`) stay pinned to private host repositories. A machine with no GitHub credentials cannot clone them. See [Private plugins](docs/private-plugins.md). Cursor's published importer still resolves an external `source` as a directory inside the imported repository, so a team that wants one of those pins also imports that repository.

## Daily pin refresh

This repository does not move external pins on a schedule. The daily repin runs in [wicked-repo-inventory](https://github.com/Wicked-Sick-Ltd/wicked-repo-inventory) (workflow `repin-plugins`). It compares discovered plugin repositories with the shas in these four manifests and opens or updates one pull request on branch `bot/repin-plugins`. The parity check in this repo (`python3 scripts/catalog_parity.py`) is what that pull request must pass.

Host write-ups: [`docs/token-usage.md`](docs/token-usage.md), [`docs/cursor-integration.md`](docs/cursor-integration.md), [`docs/codex-integration.md`](docs/codex-integration.md), [`docs/publicuniverse.md`](docs/publicuniverse.md), [`docs/bounceiq.md`](docs/bounceiq.md), [`docs/ponytail.md`](docs/ponytail.md), [pr-flow](https://github.com/Wicked-Sick-Ltd/pr-flow#readme).

## Validation

```bash
python3 scripts/validate.py
python3 scripts/test_validate.py
python3 scripts/test_dependabot_alerts.py
python3 -m unittest discover -s plugins/asana-work-picker/tests -v
```

CI (`.github/workflows/validate.yml`) runs those commands on every pull request. It does not lint or build the demo app.

`scripts/dependabot_alerts.py` lists Dependabot alerts. Cloud Agent app tokens cannot read that API; see [`docs/github-security-api-access.md`](docs/github-security-api-access.md).

## Demo app

A small Next.js + Prisma app lives in this tree for Cursor Cloud Agent environments. The `next` version is the pin in [`package.json`](package.json). It is not part of the plugin catalog. See [`docs/demo-app.md`](docs/demo-app.md).

## Contributing

- [Contributor guide](CONTRIBUTING.md)
- [Agent instructions](AGENTS.md)
- [Security policy](SECURITY.md)

MIT licensed; see [LICENSE](LICENSE). Preserve third-party notices in vendored plugin directories.

Contact: [hello@wickedsick.com](mailto:hello@wickedsick.com)
