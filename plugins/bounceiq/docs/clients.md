# Connect BounceIQ

The full plugin installs three skills and the `bounceiq` MCP server. An MCP-only connection supplies the four read-only tools and does not install the skills. Use one route per client so the tools are not registered twice.

Every remote profile sends:

```http
Authorization: Bearer ${BOUNCEIQ_API_KEY}
```

The value is a self-serve key from https://app.bounceiq.com. The committed files reference the environment variable. They do not contain a key.

## Claude Code and Grok

Merge [clients/claude.json](../clients/claude.json) into the project `.mcp.json`, or install the plugin:

```sh
claude plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
claude plugin install bounceiq@wickedsick
```

Grok CLI reads that marketplace and `.mcp.json`. Tools only:

```sh
grok mcp add --transport http bounceiq https://mcp.bounceiq.com/mcp
```

Then set the bearer header from [clients/grok.toml](../clients/grok.toml). On grok.com, add a custom MCP connector for `https://mcp.bounceiq.com/mcp` with the same header. For the xAI API, add `{"type":"mcp","server_url":"https://mcp.bounceiq.com/mcp","server_label":"bounceiq"}` and the bearer header your client uses for remote MCP auth.

## Cursor

Install **bounceiq** from the Wicked Sick team marketplace, or merge [clients/cursor.json](../clients/cursor.json) into `~/.cursor/mcp.json`. Cursor's standalone MCP config uses `mcpServers` and `url`.

## Codex and ChatGPT

```sh
codex plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
codex plugin add bounceiq@wickedsick
```

Tools only: merge [clients/codex.toml](../clients/codex.toml) into `~/.codex/config.toml`. ChatGPT custom connectors use the same Streamable HTTP URL and bearer header.

## GitHub Copilot

```sh
copilot plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
copilot plugin install bounceiq@wickedsick
```

Tools only: merge [clients/copilot-cli.json](../clients/copilot-cli.json) into `~/.copilot/mcp-config.json`. VS Code uses [clients/vscode.json](../clients/vscode.json) in `.vscode/mcp.json` (`servers`, not `mcpServers`).

## Gemini CLI and Antigravity

`gemini-extension.json` and `mcp_config.json` point at the same URL.

```sh
gemini extensions install /path/to/ai-marketplace/plugins/bounceiq
agy plugin install /path/to/ai-marketplace/plugins/bounceiq
```

Export `BOUNCEIQ_API_KEY` in the environment the extension process inherits.
