# Local demo app

A small Next.js listings app that lives in this tree so the Cursor Cloud Agent
environment (`.cursor/environment.json`) has something to install and run. It is
**not** plugin source, and its listings are **not** the plugin catalogs — those
are the JSON indexes described in the [README](../README.md) and validated by
`python3 scripts/validate.py`.

CI (`.github/workflows/validate.yml`) runs `scripts/validate.py`,
`scripts/catalog_parity.py`, `scripts/test_validate.py`,
`scripts/test_catalog_parity.py`, `scripts/test_dependabot_alerts.py`,
`scripts/test_npm_lockfile.py`, and `scripts/test_eslint_legacy_config.py`,
and builds the demo app (`npm ci`, `npx prisma generate`, `npm run build`)
against a local SQLite `DATABASE_URL` (`file:./dev.db`). `next build` runs
ESLint and the TypeScript check. `npm run lint` and `npm run typecheck` are
the standalone local commands.

## Tech stack

- **Next.js** (App Router; version is the `next` pin in [`package.json`](../package.json)) + **React 18.3** + **TypeScript 5.5**
- **Tailwind CSS 4.3** via `@tailwindcss/postcss`. `src/app/globals.css` uses `@import "tailwindcss"` and defines the `brand` palette in `@theme`.
- **Prisma ORM 5.22** backed by **SQLite** (file-based, zero external dependencies)
- **Zod 4.6** for request validation

`package.json` pins `next` (see that file for the version). `eslint-config-next` in the same file is `15.5.25`, and ESLint stays on 9.x so `npm run lint` (`next lint`) keeps reading `.eslintrc.json`. That config package peers ESLint 9.

## Getting started

Requires Node.js 20+ (this repo is developed on Node 22).

```bash
npm install
npx prisma generate          # generate the Prisma client
npx prisma migrate deploy    # apply migrations (creates prisma/dev.db)
npm run db:seed              # load sample listings (idempotent)
npm run dev                  # start the dev server on http://localhost:3000
```

Then open http://localhost:3000.

## Common commands

| Command | Description |
| --- | --- |
| `npm run dev` | Start the Next.js dev server on port 3000 |
| `npm run build` | Create a production build |
| `npm run start` | Serve the production build |
| `npm run lint` | Run ESLint (`next lint`) |
| `npm run typecheck` | Type-check with `tsc --noEmit` |
| `npm run db:migrate` | Apply pending migrations (`prisma migrate deploy`) |
| `npm run db:seed` | Seed sample listings (safe to re-run) |

Publishing goes through the server action on `/new`, not an HTTP endpoint; it
validates with the same Zod schema in `src/lib/listings.ts`.

## Project layout

```
prisma/
  schema.prisma      # Listing model (SQLite)
  seed.ts            # idempotent sample data
  migrations/        # committed migration history
src/
  app/
    page.tsx         # catalog (browse listings)
    new/page.tsx     # publish-a-tool form (server action)
    layout.tsx
    globals.css
  lib/
    prisma.ts        # Prisma client singleton
    listings.ts      # shared validation + helpers
```

## Cloud Agent environment

`.cursor/environment.json` configures the Cloud Agent environment: `install`
installs dependencies, generates the Prisma client, applies migrations, and
seeds sample data; the `dev` terminal runs `npm run dev` on port 3000.
Local config comes from `.env`, which is git-ignored — copy `.env.example`
(a SQLite `DATABASE_URL`) to get started; the Cloud Agent install does this.
