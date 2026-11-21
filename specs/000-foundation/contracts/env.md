# Contract: environment variables (Slice 000)

| Variable | Used by | Dev default (`.env.example`) | CI / gate | Prod (Slice 012) |
|---|---|---|---|---|
| `DJANGO_SETTINGS_MODULE` | api, worker | `config.settings.dev` | `config.settings.ci` | `config.settings.prod` |
| `DJANGO_SECRET_KEY` | api | `dev-only-not-secret-…` | `ci-only-not-secret-…` | root-owned `.env`, ≥ 50 chars |
| `DJANGO_ALLOWED_HOSTS` | api | `*` (allowed **only** in `dev.py`, because the dev VM address changes; `prod.py` refuses `*`) | `localhost,127.0.0.1` | `studio.malayonlineclasses.in` |
| `DATABASE_URL` | api, worker | `postgres://studio:studio@postgres:5432/studio_db` | `…@127.0.0.1:25432/studio_db` (gate) | host PG, `sslmode=require` |
| `CACHE_URL` | api | `redis://redis:6379/3` | `redis://127.0.0.1:26379/3` | compose redis with password |
| `CELERY_BROKER_URL` | api, worker | `redis://redis:6379/4` | `redis://127.0.0.1:26379/4` | same |
| `APP_VERSION` | api (health) | `dev` | commit SHA | `vYYYY.MM.DD` |
| `SITE_URL` | api, web | `http://localhost:8180` | `http://127.0.0.1:8090` | `https://studio.malayonlineclasses.in` |
| `API_INTERNAL_URL` | web (server-side fetch) | `http://api:8000` | `http://api:8000` | same |
| `EMAIL_URL` | api | `smtp://mailpit:1025` | `smtp://mailpit:1025` | Brevo (Slice 013) |
| `MEDIA_ROOT` | api, worker | `/data/media` (volume) | `/data/media` | `/srv/hdd/media/studio-malay-online-classes` mount |
No secret values are ever committed; `.env` is git-ignored.
