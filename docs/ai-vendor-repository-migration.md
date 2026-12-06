# AI vendor repository migration implementation plan

> **Status, 2026-11-14:** The index on `main` already uses the renamed repositories (`ai-claude-repo`, `ai-codex-repo`, `ai-cursor-repo`, `ai-gemini-repo`, `ai-copilot-repo`, `ai-grok-repo`). [ai-claude-repo #38](https://github.com/Wicked-Sick-Ltd/ai-claude-repo/pull/38) merged on 2026-09-24. Cursor has since vendored `token-usage`, `publicuniverse`, `amiga-decoding`, and `obsidian` under `plugins/`. `red-team-review` and `asana-work-picker` are the first-party packages in `plugins/red-team-review` and `plugins/asana-work-picker`. `pr-flow` is pinned to `Wicked-Sick-Ltd/pr-flow` at `c73608143e9fcf1dd5a916d02957dc91ffe9c1e4` and is not a directory in this repository. The "do not vendor" checkbox below is the original plan, not the current Cursor rule for the packages that remain vendored (see `AGENTS.md`). The open checkboxes are unfinished operational items (per-machine rollout, inventory reconciliation, live verification). They are not a claim that the catalogues still point at `claude-repo`, `codex-repo` or `cursor-repo`.

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task by task. Checkboxes track execution, not approval to deploy.

**Goal:** Coordinate catalog and documentation changes while keeping this repository an index.

**Architecture:** Vendor repositories own runtime material. This repository links to them using each host's supported catalog format and links to the plans held in each vendor repository.

**Tech stack:** GitHub repositories, JSON catalogs, Markdown, Python catalog validation.

**Spec:** [AI vendor repositories — migration and documentation plan](https://app.notion.com/p/3e44ce0f445181bb8c7dc1ac5eb6ac22).

**Status:** Repository renames verified, 2026-09-24. All nine implementation PRs are merged. Per-machine rollout, central inventory reconciliation and the Claude patch-release follow-up remain pending.

## Global constraints

- Standardise private host repositories on ai-<vendor>-repo; keep the public ai-marketplace name and index-only role.
- Preserve marketplace IDs wicked-sick, wickedsick and wicked-sick-codex, plugin identities, hook ownership and installed-state formats.
- Keep existing local checkout paths during the first cutover; change remotes first. Schedule optional directory moves separately.
- Keep credentials, machine-specific trust and private runtime data out of commits. Retain each host's supported schema and list only working runtimes.
- Prepare dependent changes and inventory mapping before renaming; rename Codex, then Cursor, then Claude. Never recreate an old repository slug.
- Recheck current default branches, open PRs, repository IDs, protections, app access and inventory records immediately before execution.

## Repository map

| Current repository | Destination | Work |
| --- | --- | --- |
| claude-repo | ai-claude-repo | Rename; preserve Claude plugin ownership |
| codex-repo | ai-codex-repo | Rename; preserve existing installer state |
| cursor-repo | ai-cursor-repo | Rename; move Grok material to its own private repository |
| New private repository | ai-gemini-repo | [Gemini creation plan](https://github.com/Wicked-Sick-Ltd/ai-gemini-repo/pull/1) |
| New private repository | ai-copilot-repo | [Copilot creation plan](https://github.com/Wicked-Sick-Ltd/ai-copilot-repo/pull/1) |
| New private repository | ai-grok-repo | [Grok creation plan](https://github.com/Wicked-Sick-Ltd/ai-grok-repo/pull/1) |
| ai-marketplace | ai-marketplace | Update references; retain the public index |

Acsendr and wicked-repo-inventory have companion plans in their own docs directories. The community awesome-copilot repository remains separate.

## Repository planning PRs

Each PR adds docs/ai-vendor-repository-migration.md and links it from the repository README. The planning PRs are merged. Implementation and cutover evidence follows below.

| Repository | Planning PR |
| --- | --- |
| claude-repo | [Review plan](https://github.com/Wicked-Sick-Ltd/claude-repo/pull/36) |
| codex-repo | [Review plan](https://github.com/Wicked-Sick-Ltd/codex-repo/pull/8) |
| cursor-repo | [Review plan](https://github.com/Wicked-Sick-Ltd/cursor-repo/pull/3) |
| acsendr | [Review plan](https://github.com/Wicked-Sick-Ltd/acsendr/pull/225) |
| wicked-repo-inventory | [Review plan](https://github.com/Wicked-Sick-Ltd/wicked-repo-inventory/pull/52) |
| ai-gemini-repo | [Review plan](https://github.com/Wicked-Sick-Ltd/ai-gemini-repo/pull/1) |
| ai-copilot-repo | [Review plan](https://github.com/Wicked-Sick-Ltd/ai-copilot-repo/pull/1) |
| ai-grok-repo | [Review plan](https://github.com/Wicked-Sick-Ltd/ai-grok-repo/pull/1) |

## Task 1: Establish the migration baseline

- [x] Review and land the Ponytail baseline PRs: [marketplace #14](https://github.com/Wicked-Sick-Ltd/ai-marketplace/pull/14), [Claude #35](https://github.com/Wicked-Sick-Ltd/claude-repo/pull/35), [Codex #7](https://github.com/Wicked-Sick-Ltd/codex-repo/pull/7), [Cursor #2](https://github.com/Wicked-Sick-Ltd/cursor-repo/pull/2). Recheck their current status and checks; they were separate, unmerged changes when this plan was written.
- [ ] Record the resulting default-branch commits and resolve any conflicts with this documentation.
- [ ] Verify access and protections for the three owner-created private repositories. Each has a separate documentation PR; creation is complete, runtime integration remains pending.
- [ ] Coordinate inventory page-ID mappings and dependent bootstrap/sidecar changes before the first rename.

## Task 2: Update catalogs after each destination is reachable

Files: .claude-plugin/marketplace.json, .agents/plugins/marketplace.json, .github/plugin/marketplace.json, .cursor-plugin/marketplace.json, gemini/README.md, README.md, AGENTS.md, CONTRIBUTING.md and docs/cursor-integration.md. Include docs/ponytail.md after baseline #14 lands.

- [ ] Change references to renamed first-party source repositories without changing plugin names or marketplace IDs.
- [ ] Keep Claude and Copilot remote entries pinned to full 40-character commits. Verify each pinned commit remains reachable at the new URL.
- [x] Codex schema correction (2026-10-01): native `url` and `git-subdir` sources accept `sha` and `ref`. Pin the reviewed packages in the index; verify with the installed CLI.
- [ ] Keep Cursor entries as in-repo paths, except `pr-flow`, which is the whole-repo pin of `Wicked-Sick-Ltd/pr-flow`. Point Team Marketplace setup at the repository actually containing the plugin directories; a repository rename does not relocate those directories.
- [ ] Keep Gemini installation instructions in gemini/README.md; do not invent a Gemini JSON catalog.
- [ ] Preserve upstream Ponytail source references unless an independently reviewed upstream update is intended. Do not vendor plugin source here.
- [x] Align CONTRIBUTING.md and AGENTS.md with current Codex revision support.
- [ ] Commit the catalog cutover separately from runtime implementation changes.

## Task 3: Verify and publish documentation

    python3 scripts/validate.py
    git diff --check
    rg -n --hidden -g '!.git/**' 'claude-repo|codex-repo|cursor-repo' .

- [ ] Require validator success and classify each old-name match as an active reference to update or intentional history/compatibility text.
- [ ] Verify discovery/install on each listed host in isolated profiles; do not infer runtime support from a manifest alone.
- [ ] Update the Notion knowledgebase, onboarding, governance and inventory links after the corresponding destinations are live. Preserve Notion page IDs and historical deployment evidence.
- [ ] Link completed per-repo execution records from this document and Notion.

## Rollback

Revert a failing catalog/reference cutover through a normal PR, retaining prior pin values and commit evidence. Prefer repairing a caller while retaining the new repository name. Before any rename-back, verify the original slug is still available and refers to the intended repository; never create a replacement at the old slug. Leave new runtime listings unpublished until validation succeeds.

## Completion record

During execution, record the responsible operator, date, source and destination repository IDs, baseline and landed commit SHAs, companion PRs, checks with results, pilot outcome, inventory page IDs and rollback evidence here and in the Notion plan. Until that evidence exists, leave the execution checkboxes open.

### Preparation evidence — 24 September 2026

The baseline merge commits are:

| Repository | Ponytail merge |
| --- | --- |
| ai-marketplace | `5c0d89c7de31f96c2b896106b6fd934bcde04a67` |
| claude-repo | `16d7217e779eb607c2f77d2765593ddc896ef5b3` |
| codex-repo | `f6e169d03e3262df8fd761c71d33c157db2bbb8d` |
| cursor-repo | `d12b19d4fdde2fbdbec071cf5ea494518c94beb2` |

This branch changes first-party source URLs and active documentation only. Marketplace IDs, plugin versions, all SHA pins, Codex source shapes and the empty in-repo-path Cursor catalog are preserved. Historical PR URLs above remain dated evidence.

Merge gate: inventory rename support landed; Codex, Cursor and Claude destinations reachable under their recorded repository IDs; Claude/Acsendr companions coordinated; vendor-home guides landed. Until then, the default branch retains operational old-name links. This draft is the combined final index cutover; during earlier individual rename batches, verify GitHub redirects for unchanged catalog URLs.

No live machine configuration, GitHub repository names or Notion inventory properties were changed while preparing this PR. Run the catalog validator again against the final cutover head and verify remote pins after the renames.

### Rename verification — 24 September 2026

Craig renamed the existing repositories in place. Authenticated GitHub API checks
confirmed the canonical names, private visibility and unchanged repository IDs:

| Repository | GitHub ID |
| --- | --- |
| ai-codex-repo | 1373289160 |
| ai-cursor-repo | 1379739987 |
| ai-claude-repo | 1263939071 |

The shared index's Claude fleet-presence pin
`0cb15af9a28adac61f0c7e9ffc709f96b5d92576` resolves in ai-claude-repo, and the
Codex destination's main branch resolves. Grok import PR #2 retained the extracted
history through a merge commit. The nine phase-2 PRs, including all cutover
companions, are merged.

[Claude PR #38](https://github.com/Wicked-Sick-Ltd/ai-claude-repo/pull/38)
corrects the missed plugin version increments from the source-reference change.
It must land before machines can obtain those versioned cached plugin updates.

Use the [per-machine broadcast prompt](local-ai-repository-migration-prompt.md)
for remote changes and eligible local folder moves. This record does not claim
live fleet pilots, service-path moves, central Notion inventory reconciliation
or Cursor source removal are complete.
