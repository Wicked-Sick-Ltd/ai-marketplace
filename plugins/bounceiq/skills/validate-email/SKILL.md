---
name: validate-email
description: >
  Use before sending to one address, or when the user asks whether an email is
  deliverable, risky, a catch-all, disposable, a role account, or a typo.
  Calls BounceIQ verify_email and interprets DELIVERABLE, CATCH_ALL, RISKY,
  UNDELIVERABLE and INDETERMINATE.
metadata:
  version: "1.0.0"
---

# Validate one email

Check a single address with BounceIQ before it is used for outreach, a signup, or a CRM write.

## Client compatibility

Use the connected BounceIQ MCP server (`bounceiq`). Clients may prefix the tool name. Match the tools below to the names and argument schemas the client actually exposes. If the connection, the API key, or a required tool is unavailable, say what cannot be checked and ask for the server to be connected. Do not invent a verdict, a corrected address, or a credit balance. Do not print, log, or ask the user to paste `BOUNCEIQ_API_KEY`.

A tool error that says the key is missing or rejected means the bearer token was not accepted. A 402 means the key is out of credits. A 429 means the key is rate limited. Stop and report that status. Do not work around it by guessing.

## 1. Take the address as given

Use the address the user supplied. Trim surrounding whitespace. Do not "fix" the domain, swap a TLD, or drop a plus-tag before the check. If several addresses are present, use `clean-contact-list` instead of looping this skill.

Call `verify_email` with `{ "email": "<address>" }`.

## 2. Read the verdict

The result has `verdict`, `confidence` (`high`, `medium` or `low`), `reasons`, and `flags`.

| Verdict | What to tell the user |
| --- | --- |
| `DELIVERABLE` | The mailbox looks sendable. Still surface a disposable or role flag, and say medium or low confidence is not a guarantee. |
| `CATCH_ALL` | The domain accepts mail for unknown mailboxes. Do not treat the local part as a confirmed person. |
| `RISKY` | Do not send yet. Name the reasons and flags (disposable, role, typo, or low confidence). |
| `UNDELIVERABLE` | Suppress this address. Quote the reasons. Do not suggest a lookalike address unless the result itself includes one. |
| `INDETERMINATE` | The check did not settle. Do not suppress the address on this result alone. Offer one retry, then leave it in review. |

If `flags` or `reasons` include a suggested correction, show that suggestion and wait for the user to accept it. Then run `verify_email` on the accepted address. Never invent a correction from a nearby domain.

## 3. Reply

Lead with the verdict and confidence, then the reasons that changed the recommendation. End with one action: send, review, or suppress. Do not claim the message will reach the inbox. BounceIQ did not send it.
