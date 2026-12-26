# Connect BounceIQ

The full plugin installs three skills and the `bounceiq` MCP server. An MCP-only connection supplies the four tools and does not install the skills. `check_domain_deliverability` and `get_credits` are read-only. `verify_email` and `verify_emails_batch` consume credits (`readOnlyHint: false`). Use one route per client so the tools are not registered twice.

The key always comes from `BOUNCEIQ_API_KEY`. `biq_live_` keys are issued by BounceIQ support or created with `php artisan bounceiq:api-key:create`. Committed files name that variable. They do not contain a key. Each host expands it differently:

| Host | Where | How the key is read |
| --- | --- | --- |
| Claude Code, and the Cursor plugin | `.mcp.json` | `Bearer ${BOUNCEIQ_API_KEY}`. Cursor only substitutes that name because `.cursor-plugin/plugin.json` declares it under `variables`. |
| Cursor tools only | `clients/cursor.json` | `Bearer ${env:BOUNCEIQ_API_KEY}` in `~/.cursor/mcp.json` |
| Codex plugin | `.mcp-codex.json` | `bearer_token_env_var = "BOUNCEIQ_API_KEY"`. Codex reads that variable. The portable `mcp.json` stays on the Agent Plugins schema and does not use this field. |
| Codex tools only | `clients/codex.toml` | the same `bearer_token_env_var = "BOUNCEIQ_API_KEY"` |
| VS Code | `clients/vscode.json` | `Bearer ${env:BOUNCEIQ_API_KEY}` |
| MCP registry | `server.json` | `Bearer {BOUNCEIQ_API_KEY}` with a `variables` entry |

## Claude Code and Grok

Merge [clients/claude.json](../clients/claude.json) into the project `.mcp.json`, or install the plugin:

```sh
claude plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
claude plugin install bounceiq@wickedsick
```

Grok CLI reads that marketplace and `.mcp.json`, which uses `Bearer ${BOUNCEIQ_API_KEY}`. Tools only:

```sh
grok mcp add --transport http bounceiq https://mcp.bounceiq.com/mcp
```

[clients/grok.toml](../clients/grok.toml) records the URL. Set the Authorization header in the Grok connector to `Bearer` plus the key. On grok.com, use the same URL and header. For the xAI API, add `{"type":"mcp","server_url":"https://mcp.bounceiq.com/mcp","server_label":"bounceiq"}` and the bearer header that client expects. Do not commit the key.

## Cursor

Install **bounceiq** from the Wicked Sick team marketplace. The plugin manifest declares `BOUNCEIQ_API_KEY` and `.mcp.json` sends `Bearer ${BOUNCEIQ_API_KEY}`. Set the value in Cursor's plugin configuration. It is not stored in this repository.

For tools only, merge [clients/cursor.json](../clients/cursor.json) into `~/.cursor/mcp.json`. That standalone file uses `Bearer ${env:BOUNCEIQ_API_KEY}`, which is the syntax Cursor expands outside a plugin.

## Codex and ChatGPT

```sh
codex plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
codex plugin add bounceiq@wickedsick
```

The Codex plugin reads [.mcp-codex.json](../.mcp-codex.json). That file and [clients/codex.toml](../clients/codex.toml) both set `bearer_token_env_var = "BOUNCEIQ_API_KEY"`. Codex reads the key from that variable. Leave both Codex files without an Authorization header. The portable [mcp.json](../mcp.json) stays limited to `type`, `url`, and `headers`.

Tools only: merge [clients/codex.toml](../clients/codex.toml) into `~/.codex/config.toml`. That file uses the same `bearer_token_env_var = "BOUNCEIQ_API_KEY"`. ChatGPT custom connectors use the Streamable HTTP URL and a bearer token supplied in the connector, not a committed key.

## GitHub Copilot

```sh
copilot plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
copilot plugin install bounceiq@wickedsick
```

Tools only: merge [clients/copilot-cli.json](../clients/copilot-cli.json) into `~/.copilot/mcp-config.json`. VS Code uses [clients/vscode.json](../clients/vscode.json) in `.vscode/mcp.json` (`servers`, not `mcpServers`). That file uses `Bearer ${env:BOUNCEIQ_API_KEY}`.

## Gemini CLI and Antigravity

`gemini-extension.json` and `mcp_config.json` point at the same URL.

```sh
gemini extensions install /path/to/ai-marketplace/plugins/bounceiq
agy plugin install /path/to/ai-marketplace/plugins/bounceiq
```

Export `BOUNCEIQ_API_KEY` in the environment the extension process inherits.
