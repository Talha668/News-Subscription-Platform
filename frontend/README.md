# NewsHub frontend — React + TypeScript + Vite

The dedicated frontend for the News Subscription API (step 4 of the plan in
`REVIEW.md`). Same features as the Phase 2 single-file SPA, now a real
component app with typed API models, React Router, and a production build.

## Run it

```bash
npm install
npm run dev          # → http://localhost:5173
```

The API is expected at `http://localhost:8000/api` (Django runserver). To point
somewhere else, create `.env.local`:

```
VITE_API_BASE=http://localhost:8000/api
```

Make sure the origin is allowed by the backend's `FRONTEND_ORIGINS` env var
(`http://localhost:5173` is in the default example `.env`).

## Production build

```bash
npm run build        # type-checks (tsc -b) then bundles → dist/
npm run preview      # serve dist/ locally
```

`dist/` is fully static — any static file server (or Django's static serving,
or nginx) can host it. The app uses hash routing, so no server rewrite rules
are needed and the email verification link (`/#/verify?token=…`) works from
any host.

## Structure

```
src/
  api/
    types.ts     — TS models mirroring the DRF serializers (Article, Plan,
                   Subscription, Transaction, Paywall…)
    client.ts    — fetch wrapper: JWT bearer header, single-flight token
                   refresh + request replay on 401, DRF error flattening
  context/
    AuthContext  — session state (localStorage-backed)
    ToastContext — global toast notifications
  components/    — Navbar (responsive), ArticleCard, badges/spinner/format utils
  pages/         — Home, Articles (search + filters + pagination),
                   ArticleDetail (paywall card / free-preview counter),
                   Login, Signup, Pricing (LS checkout), Dashboard
                   (subscription / reading list / bookmarks / payments),
                   Contact, VerifyEmail
  App.tsx        — HashRouter + layout
```

## Feature notes

- **Auth**: JWT access+refresh in `localStorage`; on a 401 the client refreshes
  once (single-flight, concurrent requests share the refresh) and replays the
  original request; failed refresh clears the session.
- **Paywall**: a locked article is the API's `403` response — rendered as an
  upgrade card. A free user previewing a premium article sees a
  "Free preview · N left this month" badge fed by `remaining_free_articles`.
- **Pricing**: plans from `/api/payments/plans/`; "Current plan" state from
  `/api/payments/current-subscription/`; Subscribe posts `variant_id` to
  `/api/payments/create-checkout/` and redirects to Lemon Squeezy.
- **Responsive**: navbar collapses to a hamburger below 640px; grids collapse
  to one column; tables scroll inside their container.

The Phase 2 vanilla single-file SPA (`frontend/index.html` in the Django
project) still works and is kept as a fallback; this React app is the primary
frontend going forward.
