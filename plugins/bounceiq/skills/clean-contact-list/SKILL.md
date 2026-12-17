---
name: clean-contact-list
description: >
  Use when the user wants a contact list, CSV, or set of addresses cleaned
  before a send. Checks BounceIQ credits, validates in batches of at most 50
  with verify_emails_batch, and returns keep, review, and suppress buckets.
metadata:
  version: "1.0.0"
---

# Clean a contact list

Split a list into addresses to keep, review, and suppress. BounceIQ validates at most 50 addresses per call.

## Client compatibility

Use the connected BounceIQ MCP server (`bounceiq`). Clients may prefix the tool name. Match the tools below to the names and argument schemas the client actually exposes. If the connection, the API key, or a required tool is unavailable, say what cannot be checked and ask for the server to be connected. Do not invent a verdict, a corrected address, or a credit balance. Do not print, log, or ask the user to paste `BOUNCEIQ_API_KEY`.

A tool error that says the key is missing or rejected means the bearer token was not accepted. A 402 means the key is out of credits. A 429 means the key is rate limited. Stop and report that status. Do not work around it by guessing.

## 1. Check credits first

Call `get_credits` with no arguments. Read `plan`, `credits_remaining`, `monthly_limit` and `resets_at`.

Count the distinct addresses after trimming whitespace and ignoring blanks. Comparison for duplicates is case-insensitive. If `credits_remaining` is a number and it is lower than that count, stop. Say how many addresses are unchecked and do not start a batch that the balance cannot cover. If `credits_remaining` is null, say the plan did not report a balance and continue only when the user still wants the check.

## 2. Batch in chunks of 50

Preserve the user's original address text in the output. Send each chunk to `verify_emails_batch` as `{ "emails": [ ... ] }` with 1 to 50 strings.

Read `results`, `summary`, `credits_used`, `credits_remaining`, `incomplete` and `omitted`.

When `incomplete` is true, the omitted rows were not validated. List them as unchecked. Do not put an omitted address in keep, review, or suppress.

## 3. Bucket each result

Apply this order:

- **Suppress** when `verdict` is `UNDELIVERABLE`, or when flags mark the address disposable.
- **Review** when `verdict` is `RISKY`, `CATCH_ALL` or `INDETERMINATE`, or when flags mark a role account that was otherwise deliverable.
- **Keep** when `verdict` is `DELIVERABLE`, confidence is not `low`, and the address was not sent to suppress or review.
- **Review** when `DELIVERABLE` comes back with `low` confidence.

A typo suggestion stays in review next to the original address. Do not replace the original unless the user accepts the suggestion and a fresh `verify_email` returns a keep.

## 4. Reply

Open with the three counts and the unchecked count. Then a table:

| Address | Bucket | Verdict | Why |
| --- | --- | --- | --- |

Add the `summary` counts (`deliverable`, `undeliverable`, `risky`, `catch_all`, `indeterminate`) and `credits_used`. For a long list, show every suppress and review row, and summarise keep as a count plus the first few examples. Do not claim the kept rows are safe to mail in bulk without the user's own sending rules.
