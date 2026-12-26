# Published copy: bounceiq

This directory is the public package and the canonical source. Claude, Cursor,
Codex, Copilot, Gemini and Grok install it from `Wicked-Sick-Ltd/ai-marketplace`.
Their catalog entries point here.

Provenance: first-party package published in this repository. There is no separate upstream pin.

The remote MCP server is the public contract from [Wicked-Sick-Ltd/bounceiq#232](https://github.com/Wicked-Sick-Ltd/bounceiq/pull/232): Streamable HTTP at `https://mcp.bounceiq.com/mcp`, bearer auth with `BOUNCEIQ_API_KEY`, and the tools `verify_email` and `verify_emails_batch` (both consume credits) plus `check_domain_deliverability` and `get_credits` (both read-only). That repository is private. This package does not vendor its Worker source and does not invent a commit pin for it.

- Version on every manifest and on the Claude, Cursor and Copilot catalog entries: `1.0.0`. The Codex catalog entry has no version field.
- The skill text in this directory is the published copy.
- `.codex-plugin/plugin.json` is the Codex manifest. `.plugin/plugin.json` is the manifest Copilot CLI reads first. `.github/plugin/plugin.json` is the same manifest. `.cursor-plugin/plugin.json` is the Cursor manifest. `.claude-plugin/plugin.json` is the Claude manifest. `plugin.json` and `gemini-extension.json` are the Antigravity / Gemini manifests.
