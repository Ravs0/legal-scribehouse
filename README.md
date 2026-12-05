# Obiters · Trade Counsel

Website and internal workspace for Obiters, export-law counsel for small brands selling into Southeast Asia.
Live at [obiters.com](https://obiters.com).

## Stack

Vite, React 18, TypeScript, Tailwind CSS, shadcn/ui (Radix), TanStack Query and Supabase.

## Run it locally

```sh
npm install
npm run dev        # http://localhost:8080
npm run build      # production build in dist/
npm run preview    # serve the production build
```

## Configuration

Brand details (name, email, phone, city) live in `src/config/site.ts`.

Environment variables (set them in `.env` locally and in Vercel → Settings → Environment Variables):

| Variable | Purpose |
| --- | --- |
| `VITE_SUPABASE_URL` | Supabase project URL |
| `VITE_SUPABASE_PUBLISHABLE_KEY` | Supabase publishable (anon) key. It is safe in the browser. |
| `VITE_WORKSPACE_BACKEND` | Set to `supabase` to use the real database. If it is unset, the contact form and workspace run in an in-browser demo, and nothing is sent anywhere. |

Before switching to `supabase`, apply the migrations in `supabase/migrations/`. Access rules and tests are described in `docs/WORKSPACE.md`.

## Deploy

The site is hosted on Vercel. `vercel.json` rewrites every route to `index.html`, so deep links such as `/services` work.

## Docs

- `docs/DESIGN.md`: design system and change log
- `docs/WORKSPACE.md`: workspace, data model and access levels
