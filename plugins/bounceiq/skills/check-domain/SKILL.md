---
name: check-domain
description: >
  Use for a quick domain deliverability and authentication audit: MX, SPF,
  DMARC, disposable-domain and free-provider signals. Calls BounceIQ
  check_domain_deliverability. It does not probe a mailbox.
metadata:
  version: "1.0.0"
---

# Check a domain

Audit one mail domain without running a full mailbox probe.

## Client compatibility

Use the connected BounceIQ MCP server (`bounceiq`). Clients may prefix the tool name. Match the tools below to the names and argument schemas the client actually exposes. If the connection, the API key, or a required tool is unavailable, say what cannot be checked and ask for the server to be connected. Do not invent a verdict, a corrected address, or a credit balance. Do not print, log, or ask the user to paste `BOUNCEIQ_API_KEY`.

A tool error that says the key is missing or rejected means the bearer token was not accepted. A 402 means the key is out of credits. A 429 means the key is rate limited. Stop and report that status. Do not work around it by guessing.

## 1. Normalise to a bare domain

Accept a domain such as `example.com`. If the user pastes a URL or an email address, take the host only (`https://mail.example.com/path` becomes `mail.example.com`, `ada@example.com` becomes `example.com`) and show that reduction before the call.

Reject empty strings, wildcards, spaces, and anything that is still a URL or a full email after that reduction. The tool argument is `{ "domain": "<bare-domain>" }` on `check_domain_deliverability`.

This skill does not call `verify_email`. A domain that accepts mail is not proof that a particular mailbox exists.

## 2. Read the result

Report these fields when they are present:

- `has_mx`, `mx_hosts`, `mx_implicit`
- `has_spf`, `spf_record`
- `has_dmarc`, `dmarc_policy`
- `is_disposable`, `is_free_provider`
- `status`, `warnings`

Interpret them as:

- No MX, and `mx_implicit` is false: do not expect mail to be delivered.
- SPF missing: say so. Do not draft a replacement SPF record unless the user asks for a recommendation, and label it as a recommendation rather than the live DNS.
- DMARC missing, or `dmarc_policy` of `none`: the domain publishes no enforcement. `quarantine` and `reject` are enforcement policies.
- `is_disposable`: treat the domain as a throwaway provider.
- `is_free_provider`: say it is a consumer mailbox host, not a failure.

Quote `warnings` verbatim. Do not add DNS lookups of your own and present them as BounceIQ results.

## 3. Reply

Lead with one line: whether the domain can receive mail, and whether SPF and DMARC are present. Then the field table. Close by stating that no mailbox was probed.
