# BounceIQ

Package name `bounceiq`. Website: https://bounceiq.com. The plugin directory in this repository is the install source for every host. There is no separate upstream pin. The remote MCP server is the contract merged in [Wicked-Sick-Ltd/bounceiq#232](https://github.com/Wicked-Sick-Ltd/bounceiq/pull/232).

| Item | Value |
| --- | --- |
| URL | `https://mcp.bounceiq.com/mcp` |
| Transport | Streamable HTTP |
| Auth | `Authorization: Bearer ${BOUNCEIQ_API_KEY}` |
| Key | Issued by BounceIQ support or `php artisan bounceiq:api-key:create`. Prefix `biq_live_`. Not stored in this repository. |
| Tools | `verify_email`, `verify_emails_batch`, `check_domain_deliverability`, `get_credits` |

`check_domain_deliverability` and `get_credits` are read-only. `verify_email` and `verify_emails_batch` consume credits (`readOnlyHint: false`). `check_domain_deliverability` reports MX, SPF, DMARC, disposable and free-provider signals. It does not probe a mailbox. `verify_emails_batch` accepts 1 to 50 addresses.

OAuth 2.1 discovery is advertised at `/.well-known/oauth-protected-resource` for a later release. This package sends the bearer API key.

| Host | Install |
| --- | --- |
| Claude, Cursor, Codex, Copilot | `./plugins/bounceiq` from this repository. Codex has no version field. The others are 1.0.0. |
| Gemini / Antigravity | `plugins/bounceiq` (`gemini-extension.json`, `plugin.json`). See [gemini/README.md](../gemini/README.md). |
| Grok | The Claude marketplace entry, or the HTTP URL above with the bearer header. |

Skills: `validate-email`, `clean-contact-list`, `check-domain`.

```bash
claude plugin install bounceiq@wickedsick
codex plugin add bounceiq@wickedsick
copilot plugin install bounceiq@wickedsick
```

Cursor installs 1.0.0 from `plugins/bounceiq/` after the team marketplace import in the [README](../README.md).
