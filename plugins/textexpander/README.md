# TextExpander

Connects an agent to [TextExpander](https://textexpander.com)'s official remote MCP server for snippet management.

This package is a connector published by Wicked Sick Ltd. TextExpander runs the server; its [terms](https://textexpander.com/terms) and [privacy policy](https://textexpander.com/privacy) apply. TextExpander is a trademark of its owner.

| Field | Value |
| --- | --- |
| Server name | `textexpander` |
| Transport | Streamable HTTP |
| URL | `https://mcp.textexpander.com/mcp` |
| Auth | OAuth sign-in with your own TextExpander account. There is no API key to set. |
| Scopes the server advertises | `baseline`, `read`, `write` |

The server advertises a `write` scope, so review tool calls that would change shared snippets.

## Install

```sh
# Claude Code and Grok Build: install, then run /mcp in a session and authenticate
claude plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
claude plugin install textexpander@wickedsick

# Codex
codex plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
codex plugin add textexpander@wickedsick

# GitHub Copilot CLI
copilot plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
copilot plugin install textexpander@wickedsick
```

Cursor: import `Wicked-Sick-Ltd/ai-marketplace` as a Team Marketplace and install **textexpander**.

Gemini CLI and Antigravity, from a checkout of this repository:

```sh
gemini extensions install /path/to/ai-marketplace/plugins/textexpander
agy plugin install /path/to/ai-marketplace/plugins/textexpander
```

If you already added the server by hand (`claude mcp add ... textexpander`), remove that entry so the tools are not registered twice.
