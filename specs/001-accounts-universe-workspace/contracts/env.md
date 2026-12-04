# Settings & Environment: Slice 001

| Variable / setting | Default | dev | ci / test | prod (Slice 012) | Notes |
|---|---|---|---|---|---|
| `ALLOW_SIGNUPS` | `false` | false | false | **false** (turning it on is the owner's decision) | `AccountAdapter.is_open_for_signup()` |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | empty | empty (button hidden) | empty (tests use `dummy` provider) | set by owner (free Google OAuth client, no card) | Provider configured only when the id is set |
| `ENABLE_ADMIN` | `false` | **true** | false | **false** (`guards.py` refuses `true`) | R12 |
| `SITE_URL` | `http://localhost:8180` | dev VM URL (set by `just dev-up`) | `http://caddy` (the gate browser's address) | `https://studio.malayonlineclasses.in` | Used in reset-password links |
| `SESSION_COOKIE_AGE` | 14 days | | | | `SESSION_SAVE_EVERY_REQUEST = True` |
| `CELERY_BEAT_SCHEDULE` | `purge_expired_trash` daily 03:30 Asia/Kolkata | worker `-B` | — (task tested directly) | worker `-B` | R11 |
| `MFA_TOTP_ISSUER` | `Story Studio` | | | | Name shown in the authenticator app |

Secrets (`GOOGLE_CLIENT_SECRET`) live only in the root-owned `.env` on the server (Constitution VI). The CI workflow gets none.
