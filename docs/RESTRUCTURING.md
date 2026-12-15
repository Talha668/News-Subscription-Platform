# Restructuring `news_subscription` into `backend/` + `frontend/` — and how the two integrate

Two separate concerns are covered here:

- **Part A** — move your existing `news_subscription/` repo into the monorepo
  layout (`backend/`, `frontend/`, `legacy-frontend/`).
- **Part B** — how the frontend and backend work together in dev and in
  production.

---

## Part A — the restructure

### Why no code changes are needed

Every path in the Django project is derived from

```python
BASE_DIR = Path(__file__).resolve().parent.parent   # core/settings.py
```

`.env` loading, templates, static dirs, media, the sqlite dev DB and the log
file are all relative to `BASE_DIR`. Moving the whole tree one level down
into `backend/` simply relocates `BASE_DIR` — nothing breaks. The only real
fix needed was the logging config assuming `logs/` already exists; that is
fixed now (`settings.py` creates it on startup).

### Step-by-step (git mv, history-preserving)

From inside your existing `news_subscription/` repo:

```bash
cd news_subscription

# 1. Create the target folders
mkdir backend frontend legacy-frontend

# 2. Move everything Django into backend/
git mv manage.py requirements.txt .env.example \
       core accounts articles subscriptions payments webhooks \
       templates static backend/

# 3. The old vanilla SPA becomes legacy-frontend/ (reference only)
git mv frontend/index.html legacy-frontend/index.html
git mv frontend legacy-frontend          # if the folder is now empty, this renames it

# 4. Copy the new React app into frontend/ (it is a separate deliverable)
#    — copy react-frontend/ (src/, public/, index.html, package.json,
#      tsconfigs, vite.config.ts, README.md) — NOT node_modules/ and NOT dist/
cp -r /path/to/react-frontend/* frontend/
git add frontend

# 5. Move the runtime .env into the backend (git-ignored)
mv .env backend/.env                     # if you had one

# 6. Runtime artifacts that live at the old root can be deleted or moved
rm -rf local_dev.sqlite3 staticfiles logs   # all recreated on demand

# 7. Replace the root .gitignore with the monorepo one (covers Python + Node)
```

After this your repo looks like:

```
news_subscription/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env.example        (+ your local .env, git-ignored)
│   ├── core/  accounts/  articles/  subscriptions/  payments/  webhooks/
│   ├── templates/  static/
│   └── logs/  staticfiles/  local_dev.sqlite3   ← recreated at runtime
├── frontend/               ← React + TS app (npm run dev)
├── legacy-frontend/        ← Phase 2 single-file SPA (reference)
├── docs/  screenshots/  README.md  .gitignore
```

### Update your dev commands

Everything just gains a `cd backend`:

| Old | New |
|---|---|
| `python manage.py runserver` | `cd backend && python manage.py runserver` |
| `pip install -r requirements.txt` | `pip install -r backend/requirements.txt` |
| `.env` at repo root | `backend/.env` |
| `DJANGO_SETTINGS_MODULE=core.test_settings python manage.py test` | same, from `backend/` |

Frontend dev commands are unchanged (`cd frontend && npm install && npm run dev`).

### Post-move checklist

```bash
cd backend
python manage.py check                 # → no issues
python manage.py migrate               # DB is reachable, .env found
DJANGO_SETTINGS_MODULE=core.test_settings python manage.py test   # 50 tests, OK
```

All three were verified after the move (this is exactly how the delivered
`newshub/` tree was validated — fresh migrate, 50/50 tests, registration and
plans endpoints responding).

---

## Part B — integrating frontend and backend

### How the frontend talks to the API

- The React app calls `fetch()` against `API_BASE`, which defaults to
  `http://localhost:8000/api` and can be overridden via `VITE_API_BASE` in
  `frontend/.env.local`.
- Auth uses JWT: `access` + `refresh` tokens from
  `POST /api/accounts/login/` are kept in `localStorage`; on a `401` the
  client refreshes once and replays the request.
- Routing is hash-based (`#/articles`, `#/article/<slug>`, …), so any static
  host can serve `frontend/dist/` with no rewrite rules, and the email
  verification link (`/#/verify?token=…`) always resolves.

### CORS (the one setting that matters)

Django only answers browser requests from origins you allow. In
`backend/.env`:

```
FRONTEND_ORIGINS=http://localhost:5173,https://app.yourdomain.com
```

`http://localhost:5173` (Vite's default port) is already in
`backend/.env.example`. If you change Vite's port or add a production
domain, add it here — otherwise the browser blocks every request.

### Development workflow (two terminals)

```bash
# terminal 1
cd backend && python manage.py runserver          # API on :8000

# terminal 2
cd frontend && npm run dev                        # SPA on :5173 (proxies nothing —
                                                  # calls the API directly, CORS above)
```

Open http://localhost:5173. Hot reload on the frontend; the Django
auto-reloader handles backend edits.

### Production options

**Option 1 — static host + API host (simplest separation).**
`npm run build`, then upload `frontend/dist/` to Netlify/Vercel/S3/any static
host and point it at `https://api.yourdomain.com` via `VITE_API_BASE` baked
in at build time. Deploy Django behind gunicorn + nginx as usual. Add the
frontend origin to `FRONTEND_ORIGINS`.

**Option 2 — nginx serves both from one origin.** One server block: serve
`frontend/dist/` as static files, proxy `/api/` (and `/admin/`) to gunicorn.
Same-origin means no CORS concerns at all:

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    root /srv/newshub/frontend/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
    location /admin/  { proxy_pass http://127.0.0.1:8000; }
    location /swagger/ { proxy_pass http://127.0.0.1:8000; }

    location / {
        try_files $uri /index.html;   # SPA fallback (hash routing barely needs it)
    }
}
```

**Option 3 — Django serves the built SPA (no nginx config, single process).**
After `npm run build`, tell Django to serve `frontend/dist/` as its static
root. Add to `backend/.env` / `settings.py`:

```python
# settings.py
STATIC_DIRS = BASE_DIR.parent / 'frontend' / 'dist' / 'assets'
```

and in `core/urls.py`, plus `whitenoise` in `MIDDLEWARE` (see
<https://whitenoise.readthedocs.io>):

```python
from django.views.static import serve as static_serve
from django.urls import re_path

urlpatterns += [
    re_path(r'^(?P<path>assets/.*)$',
            static_serve, {'document_root': BASE_DIR.parent / 'frontend' / 'dist'}),
]
```

This is the quickest path for a personal project on a single VPS, but Option
1 or 2 keeps concerns cleaner as the project grows.

### Environment variable cheat sheet

| Variable | Where | Purpose |
|---|---|---|
| `FRONTEND_ORIGINS` | backend/.env | CORS allow-list for browser calls |
| `FRONTEND_URL` | backend/.env | absolute URL used in verification emails |
| `VITE_API_BASE` | frontend/.env.local | API origin the SPA calls |
| `LS_VARIANT_PREMIUM` / `LS_VARIANT_PRO` | backend/.env | Lemon Squeezy variant IDs |
| `LEMON_SQUEEZY_WEBHOOK_SECRET` | backend/.env | HMAC check on webhook deliveries |
