# Vendored copy: obsidian plugin

Cursor team marketplaces resolve plugin sources as directories inside this catalogue repository, so this directory holds a copy of the Obsidian plugin package.

- Upstream project: [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (MIT, Copyright (c) 2026 Steph Ango).
- Pinned checkout: `Wicked-Sick-Ltd/obsidian-skills` `plugins/obsidian` at `cd51b7076a1207c805cf1d95da4c56cb96bbe859` (`wicked-main`, merge of pull request #1, 2026-11-15).
- Version in the manifests at this commit: 1.2.0.
- Skills in this copy: `obsidian-markdown`, `obsidian-bases`, `json-canvas`. Instruction-only format guidance. No shell, network, or credentials.
- `README.md` is unchanged from that commit. Its links `../../docs/PORTING.md` and `../../REVIEW.md` address the obsidian-skills repository root, which this catalogue does not vendor. At this pin those documents are [docs/PORTING.md](https://github.com/Wicked-Sick-Ltd/obsidian-skills/blob/cd51b7076a1207c805cf1d95da4c56cb96bbe859/docs/PORTING.md) and [REVIEW.md](https://github.com/Wicked-Sick-Ltd/obsidian-skills/blob/cd51b7076a1207c805cf1d95da4c56cb96bbe859/REVIEW.md).
- Claude, Codex, and Copilot do not install this directory. They pin the same commit with `path` `plugins/obsidian` and `ref` `wicked-main`. Gemini installs that same commit from the repository root, where `gemini-extension.json` lives.

Do not edit these files here. To update: check out the reviewed commit, replace this directory's contents (except this file), and update the commit above.

## Catalogue-added files

`NOTICE` and `SUBMISSION.md` are added in this repository and are not part of the pinned commit. This catalogue also adds `.codex-plugin/plugin.json`, `.plugin/plugin.json` and `.github/plugin/plugin.json`, because that commit has no Codex or Copilot manifest and the parity check requires them on the in-repo package. The Claude and Cursor manifests are unchanged from the pin. Grok Bot installs from this directory (see `SUBMISSION.md`). The `README.md` install steps are the fork's Claude and Codex steps and are unchanged.
