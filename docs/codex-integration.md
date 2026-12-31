# Codex integration and troubleshooting

`ai-marketplace` is the entry point; `ai-codex-repo` owns the remaining private
Codex packages and private configuration. The public index contains **eighteen**
native packages. Organisation access is required for `estate-maintenance`,
`session-lifecycle` and `wizzo-fleet-presence`. `onboarding` and
`product-lifecycle` are directories in this public repository, so a machine
with no GitHub credentials can install them. `red-team-review`,
`asana-work-picker`, `bounceiq` and `textexpander` are also published in this repository.

## Current Codex entries

From `.agents/plugins/marketplace.json`. Entries other than `helioadditive-dragon`, `scripting` and `helioadditive-slicing` omit a `version` field. Those three set `0.1.2` (`helioadditive-dragon`, `helioadditive-slicing`) or `0.1.1` (`scripting`) from their plugin.json. Remote entries are pinned by SHA. `amiga-decoding`, `red-team-review`, `asana-work-picker`, `bounceiq`, `textexpander`, `onboarding` and `product-lifecycle` are directories in this repository.

| Plugin | Source | SHA |
| --- | --- | --- |
| estate-maintenance | `ai-codex-repo` `plugins/estate-maintenance` | `15e471147d7a1f61cdec5fc77b2be23a415e79d9` |
| onboarding | this repo `./plugins/onboarding` | none (public directory) |
| product-lifecycle | this repo `./plugins/product-lifecycle` | none (public directory) |
| session-lifecycle | `ai-codex-repo` `plugins/session-lifecycle` | `15e471147d7a1f61cdec5fc77b2be23a415e79d9` |
| wizzo-fleet-presence | `ai-codex-repo` `plugins/wizzo-fleet-presence` | `15e471147d7a1f61cdec5fc77b2be23a415e79d9` |
| amiga-decoding | this repo `./plugins/amiga-decoding` | none (vendored directory; upstream commit in `VENDORED.md`) |
| red-team-review | this repo `./plugins/red-team-review` | none (first-party; no separate upstream pin) |
| asana-work-picker | this repo `./plugins/asana-work-picker` | none (first-party; no separate upstream pin) |
| bounceiq | this repo `./plugins/bounceiq` | none (first-party; no separate upstream pin) |
| textexpander | this repo `./plugins/textexpander` | none (first-party; no separate upstream pin) |
| pr-flow | `Wicked-Sick-Ltd/pr-flow` root | `4d1dc387bc618b32ae2120aa6603bf9914ff5218` |
| token-usage | `Wicked-Sick-Ltd/token-usage` root | `39cbb737084bf4f8aaa0c17b8cd1c560f6a0a47c` |
| ponytail | `DietrichGebert/ponytail` root | `c01848810e995f356b91dfcf5d1d24fa8c5dda67` |
| publicuniverse | `Wicked-Sick-Ltd/public-universe` root | `bb5919e47e8c8e1eb66c2fc5dcdba9bbc51b2f56` |
| obsidian | `Wicked-Sick-Ltd/obsidian-skills` `plugins/obsidian` (`ref` `wicked-main`) | `cd51b7076a1207c805cf1d95da4c56cb96bbe859` |
| agent-workflows | `Wicked-Sick-Ltd/agent-workflows` root | `8d51c2a182668efee8490c9f456e1429de5a7a6a` |
| helioadditive-dragon | `Helio-Additive/ai-plugins` `plugins/dragon/_generated/codex` (`ref` `main`) | `28ea7e7254c7a778f635185805badd09b9568721` |
| scripting | `Helio-Additive/ai-plugins` `plugins/scripting/_generated/codex` (`ref` `main`) | `28ea7e7254c7a778f635185805badd09b9568721` |
| helioadditive-slicing | `Helio-Additive/ai-plugins` `plugins/slicing/_generated/codex` (`ref` `main`) | `28ea7e7254c7a778f635185805badd09b9568721` |

`ai-codex-repo` `main` was `e4e911ab30ecbb179c318c60681210d9f25de2d5` on 2026-11-05 (ready-for-review rule in that repo's own landing-prs). This index pins `estate-maintenance`, `session-lifecycle` and `wizzo-fleet-presence` at `15e471147d7a1f61cdec5fc77b2be23a415e79d9`, the merge commit of [ai-codex-repo#46](https://github.com/Wicked-Sick-Ltd/ai-codex-repo/pull/46). `session-lifecycle` is `plugins/session-lifecycle` at that SHA. That Codex entry has no `version` field; upstream `.codex-plugin/plugin.json` is `1.1.0`. `onboarding` and `product-lifecycle` are public directories in this repository, not private pins. **amiga-decoding** is not an `ai-codex-repo` pin: Codex installs `./plugins/amiga-decoding` from this public repository, the same directory Cursor installs. That entry has no SHA and no `version` field, matching the other Codex entries. **red-team-review** is the other directory source: Codex installs `./plugins/red-team-review` from this public repository. `plugins/red-team-review/VENDORED.md` records that there is no separate upstream pin. That entry also has no SHA and no `version` field. **asana-work-picker** is the same shape: Codex installs `./plugins/asana-work-picker`. `plugins/asana-work-picker/VENDORED.md` records that there is no separate upstream pin. That entry has no SHA and no `version` field. **bounceiq** is the same shape: Codex installs `./plugins/bounceiq`. `plugins/bounceiq/VENDORED.md` records that there is no separate upstream pin. That entry has no SHA and no `version` field. The MCP URL in that package is `https://mcp.bounceiq.com/mcp`. `pr-flow` is the root of `Wicked-Sick-Ltd/pr-flow` at `4d1dc387bc618b32ae2120aa6603bf9914ff5218` (manifests 1.1.5), the same pin as Claude, Copilot and Cursor. `publicuniverse` 0.4.1 still configures `https://api.sol.wickedsick.com/mcp`. `token-usage` does not include the unreleased `cursor-cloud` runtime. This page does not move those publicuniverse or token-usage pins. **obsidian** is the additional public package: `git-subdir` `plugins/obsidian` at `cd51b7076a1207c805cf1d95da4c56cb96bbe859` on `wicked-main`. It has no `version` field. Upstream is [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (MIT, Copyright (c) 2026 Steph Ango). The skills are `obsidian-markdown`, `obsidian-bases`, and `json-canvas`.

`helioadditive-dragon`, `scripting` and `helioadditive-slicing` are third-party plugins from public [Helio-Additive/ai-plugins](https://github.com/Helio-Additive/ai-plugins), pinned to `28ea7e7254c7a778f635185805badd09b9568721` on `main`. Codex installs `plugins/<plugin>/_generated/codex`. License: Helio AI Plugins License (Copyright © 2026 Helio Additive, Inc.). Helio's own Codex marketplace omits `policy.authentication` on `scripting`; this index sets `ON_INSTALL` because the catalog validator requires it. Versions in each `.codex-plugin/plugin.json` are `0.1.2` for `helioadditive-dragon` and `helioadditive-slicing`, and `0.1.1` for `scripting`. `scripting` has no homepage in that manifest.

## Packaging correction

The old fleet listing pointed at the root of `ai-codex-repo`. That directory
contained a separate configuration installer, not a native plugin manifest.
Codex could accept the listing by synthesizing a minimal manifest, so an
apparently successful install did not establish lifecycle-hook installation.

The index now selects `plugins/<name>` using `git-subdir`, with real
`.codex-plugin/plugin.json` resources. token-usage, Ponytail and `pr-flow`
select their upstream root packages. `pr-flow` is the root of
`Wicked-Sick-Ltd/pr-flow` at `4d1dc387bc618b32ae2120aa6603bf9914ff5218`
(`url` + `sha`, the same shape as token-usage). This repository does not
vendor that tree.
Every remote source is pinned by SHA; the validator
rejects missing or malformed pins and escaping subdirectory paths.

The earlier claim that Codex had no `sha` or `ref` field was incorrect for the
tested runtime. See the [official plugin documentation](https://developers.openai.com/plugins/build/plugins).

## If adding or installing fails

Check `codex --version`, then retry the exact command in the
[README](../README.md). Distinguish marketplace registration from individual
plugin installation: registration reads this public index. **amiga-decoding**,
**red-team-review**, **asana-work-picker**, **bounceiq**, **textexpander**, **onboarding** and **product-lifecycle** install from
`./plugins/<name>` in this checkout. The plugins that stay on private
repositories still need authenticated Git access to those repositories.
A `--sparse .agents/plugins` marketplace add does not include the `plugins/`
directories, so add the full marketplace before installing those seven.

On Windows, `Filename too long` or `cannot write keep file` during a plugin
clone can come from Git's staging path. Reproduced with a deeply nested temporary
`CODEX_HOME`; the identical install succeeded with a shorter home, and also with
`core.longpaths=true` supplied to the child Git process. A setting in the current
repository's `.git/config` does not apply to Codex's fresh plugin clones.
If this is the error, the user-level Git remedy is:

```powershell
git config --global core.longpaths true
```

Then retry the failed operation. This changes Git for that user; the diagnostic
tests used process-scoped configuration and did not change the real user profile.
The initial marketplace-add command itself succeeded in testing; these findings
do not establish which error occurred in a separate session.

## Validation evidence (2026-10-01)

2026-10-05 update: Codex 0.160.0 installed token-usage 0.7.0 but its MCP launcher
failed because a legacy argument placeholder was passed literally. The 0.8.0
candidate fixes startup and listing metadata. Its isolated native install and
five-tool discovery were verified again; see [the candidate record](token-usage.md).
The older successful MCP observation below does not establish compatibility of
0.7.0 with 0.160.0. The catalogue pin is now `39cbb737` (manifest 0.9.0), which
was not the build under that October check.

Tested with Codex CLI 0.159.3 on Windows, against the eight-package index of that
date:

- Marketplace registration from GitHub succeeded in an isolated `CODEX_HOME`.
- All eight entries then listed installed from their pinned remote sources with real native
  manifests, including private first-party sources and public upstream plugins.
- Codex app-server discovered all 34 expected public skills and fleet, handoff
  and token-usage hooks. The installed token-usage MCP server also initialized
  successfully and exposed its five tools.
- The private vendor catalog was separately checked for complete coverage of
  its Claude reference. Vendor CI validates Windows, macOS and Linux behavior.
- Catalog validation and regression tests passed.

These checks did not launch a live agent thread, grant hook trust or contact
production MCP/mesh services. Review hooks through `/hooks` and complete service
sign-in on each target machine. The existing config-based presence block must
be removed before enabling the native fleet plugin to avoid duplicate events.

## Agent workflows

`agent-workflows` is listed. It pins the public repository
`Wicked-Sick-Ltd/agent-workflows` with `source` `url`, a 40-character `sha`,
`policy` and `category` `Developer Tools`, and no `version` field. `ultracode`
is a parallel-agent fan-out with scope, understand, change and verify stages.
`ultrareview` is an adversarial review council with a rebuttal round and a
judge, read-only by default. The canonical `red-team-review` skill package
remains `plugins/red-team-review` in ai-marketplace.
