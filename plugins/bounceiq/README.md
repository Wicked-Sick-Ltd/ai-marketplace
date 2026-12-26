# BounceIQ

Email and domain validation for **Claude Code, Cursor, Codex, ChatGPT, Gemini CLI, GitHub Copilot, Grok and any MCP client**. Check one address before you send, clean a contact list, or audit a domain's mail authentication with [BounceIQ](https://bounceiq.com).

- Plugin / package name: **`bounceiq`** (display name: BounceIQ)
- MCP server name: **`bounceiq`**
- Homepage: https://bounceiq.com
- Contact: hello@wickedsick.com

## Remote MCP

| Field | Value |
| --- | --- |
| Name | `bounceiq` |
| Transport | Streamable HTTP |
| URL | `https://mcp.bounceiq.com/mcp` |
| Auth | `BOUNCEIQ_API_KEY`, sent as `Authorization: Bearer`. Each client file uses that host's own substitution. See [docs/clients.md](docs/clients.md). |

`biq_live_` keys are issued by BounceIQ support or created with `php artisan bounceiq:api-key:create`. Put the key in `BOUNCEIQ_API_KEY` for the client that connects. Do not paste the key into chat or into a file in this repository.

`GET /.well-known/oauth-protected-resource` on the MCP host is the OAuth 2.1 discovery scaffold for a later release. This package authenticates with the bearer API key.

`check_domain_deliverability` and `get_credits` are read-only. `verify_email` and `verify_emails_batch` consume credits (`readOnlyHint: false`):

| Tool | Arguments | What it returns |
| --- | --- | --- |
| `verify_email` | `email` | One verdict: `DELIVERABLE`, `UNDELIVERABLE`, `RISKY`, `CATCH_ALL` or `INDETERMINATE`, plus confidence, reasons and flags |
| `verify_emails_batch` | `emails` (1 to 50) | A verdict per address, summary counts and credit usage |
| `check_domain_deliverability` | `domain` | MX, SPF, DMARC, disposable and free-provider signals, without a mailbox probe |
| `get_credits` | none | Remaining credits, monthly limit, plan tier and reset time |

## Skills

| Skill | Use it when |
| --- | --- |
| `validate-email` | You are about to email one address |
| `clean-contact-list` | You have a list to split into keep, review and suppress |
| `check-domain` | You want a domain's MX, SPF and DMARC picture |

## Install

```sh
# Claude Code and Grok Build (this catalog)
claude plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
claude plugin install bounceiq@wickedsick

# Codex
codex plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
codex plugin add bounceiq@wickedsick

# GitHub Copilot CLI
copilot plugin marketplace add Wicked-Sick-Ltd/ai-marketplace
copilot plugin install bounceiq@wickedsick
```

Cursor: import `Wicked-Sick-Ltd/ai-marketplace` as a Team Marketplace and install **bounceiq**. Gemini CLI, from a checkout of this repository:

```sh
gemini extensions install /path/to/ai-marketplace/plugins/bounceiq
```

Antigravity, same directory:

```sh
agy plugin install /path/to/ai-marketplace/plugins/bounceiq
agy plugin list
```

Grok CLI reads the Claude marketplace. For tools only: `grok mcp add --transport http bounceiq https://mcp.bounceiq.com/mcp` and send the bearer header. Client snippets are in [clients/](clients/) and [docs/clients.md](docs/clients.md).

Set `BOUNCEIQ_API_KEY` before the first tool call. A missing key returns an unauthorized error from the server. Do not retry a call by putting the key in the prompt.

## Licence

MIT. Copyright (c) 2026 Wicked Sick Limited. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
