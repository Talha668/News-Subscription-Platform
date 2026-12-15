# NewsHub — Subscription News Platform

A full-stack news subscription product in a **monorepo layout**: a Django
REST API under `backend/`, a React + TypeScript SPA under `frontend/`.

- **Tiered content access** (Free / Premium / Pro) with monthly free previews
- **Lemon Squeezy** checkout + webhook-driven subscription lifecycle
- **Celery** jobs: article fetching, renewal reminders
- JWT auth with refresh + email verification
- 50-test regression suite for the money paths

| `backend/` | `frontend/` |
|---|---|
| Django 6 · Django REST Framework · SimpleJWT | React 19 + TypeScript (Vite) |
| PostgreSQL · Redis · Celery / Celery Beat | React Router · typed API client |
| Lemon Squeezy checkout + webhooks | Paywall cards, free-preview counter |
| Swagger / ReDoc API docs | Responsive (desktop & mobile) |

`legacy-frontend/` holds the Phase 2 single-file SPA — kept for reference,
not required to run anything.

## Project layout

```
backend/           Django project (manage.py, core/, accounts/, articles/, ...)
  requirements.txt
  .env.example     copy to backend/.env and fill in
frontend/          React + TypeScript SPA (Vite)
  src/api/         typed API client (JWT auto-refresh)
  src/pages/       Home, Articles, ArticleDetail, Login, Signup, Pricing,
                   Dashboard, Contact, VerifyEmail
legacy-frontend/   Phase 2 single-file SPA (reference only)
docs/
  RESTRUCTURING.md how to move your existing news_subscription repo into
                   this layout, and how frontend ↔ backend integrate
                   (dev workflow, CORS, production options)
screenshots/       screenshots of the running app
```

## Quick start

### 1. Backend (Django)

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                               # then edit values
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The API is now at `http://localhost:8000/api/`, docs at
`http://localhost:8000/swagger/`.

> Dev without Postgres/Redis? The test suite runs fully self-contained:
> `cd backend && DJANGO_SETTINGS_MODULE=core.test_settings python manage.py test`

### 2. Frontend (React + TypeScript)

```bash
cd frontend
npm install
npm run dev          # → http://localhost:5173
```

The API is expected at `http://localhost:8000/api`; override it with
`VITE_API_BASE` in `frontend/.env.local`. Make sure the origin
(`http://localhost:5173`) is listed in the backend's `FRONTEND_ORIGINS`
(it is, in `.env.example`).

Production: `npm run build` type-checks and outputs static files to
`frontend/dist/`, hostable from any static server (hash routing → no rewrite
rules needed). See `docs/RESTRUCTURING.md` for nginx and Django WhiteNoise
options.

### 3. Payments setup (Lemon Squeezy)

1. Create a store, then two subscription products: **Premium** ($9.99/month)
   and **Pro** ($29.99/month).
2. Put the variant IDs into `backend/.env` as `LS_VARIANT_PREMIUM` /
   `LS_VARIANT_PRO`.
3. Add a webhook in Lemon Squeezy pointing to
   `http://<your-host>/api/payments/webhook/` and copy its signing secret into
   `LEMON_SQUEEZY_WEBHOOK_SECRET`.
4. Seed the local plans: `python manage.py create_plan`

### 4. Background jobs (optional in dev)

```bash
cd backend
celery -A core worker -l info
celery -A core beat -l info        # scheduled article fetching + reminders
```

## API overview

| Endpoint | What it does |
|---|---|
| `POST /api/accounts/register/` · `login/` · `logout/` | JWT auth |
| `GET /api/accounts/user/` | current user profile |
| `POST /api/accounts/verify-email/` · `resend-verification/` | email flow |
| `POST /api/accounts/token/refresh/` | renew access token |
| `GET /api/articles/articles/` | list + `?search=&category=&tag=&tier=&ordering=&page=` |
| `GET /api/articles/articles/<slug>/` | detail (403 + paywall payload if locked) |
| `POST /api/articles/articles/<slug>/save/` · `bookmark/` · `DELETE .../unsave/` | reading list & bookmarks |
| `GET /api/articles/popular/` · `api/categories/` | homepage data |
| `GET /api/payments/plans/` | plan list for pricing page |
| `POST /api/payments/create-checkout/` | Lemon Squeezy checkout URL |
| `GET /api/payments/current-subscription/` · `transactions/` | account state |
| `POST /api/payments/update-subscription/` · `cancel-subscription/` | plan changes |
| `POST /api/payments/webhook/` | Lemon Squeezy webhook (HMAC-verified, idempotent) |

## How this project was built

1. **Phase 1 — stabilization.** Fixed the startup-breaking import in the
   `webhooks` app, registration/login bugs, API 500s, and the payment webhook
   (cents handling, `renews_at`, user matching from `custom_data`).
2. **Phase 2 — features + safety net.** Email verification, webhook
   idempotency, scoped rate limiting, article filters, token refresh, the
   single-file SPA, and a 50-test regression suite.
3. **Phase 3 — React + TypeScript frontend.** Rebuilt the SPA as a real Vite
   + React 19 + TS app with a typed API client; verified live against the API.
4. **Phase 4 — monorepo restructure.** Moved the Django project into
   `backend/` and the SPA into `frontend/` (see `docs/RESTRUCTURING.md`);
   zero code changes were needed because all backend paths are
   `BASE_DIR`-relative. Also fixed the logging setup to create its
   `logs/` directory on first run.

## License

Personal project — do whatever you like with it.
