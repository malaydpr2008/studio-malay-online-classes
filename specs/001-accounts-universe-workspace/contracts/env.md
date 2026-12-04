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
| `MFA_ENCRYPTION_KEY` | empty (two-step then fails with a clear error) | fixed public dev key `zMmY8AcNqvRV4k_e78__IambUU9zqx-3oaC_A5AS7fQ=` (`compose.dev.yml`) | ci: fixed public key `N7KJHlSmdo6zIH1T3iIHd6n5M6RLizsu83cn6OKLw-A=` (`compose.ci.yml`); test: fixed key in `config/settings/test.py` | **secret**: a new Fernet key (`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`); `guards.py` refuses empty, malformed or the dev/ci/test keys | Encrypts TOTP secrets and recovery-code seeds at rest (`accounts/adapters.py::MFAAdapter.encrypt/decrypt`, Fernet). Losing or changing it makes every stored two-step secret unreadable: every user then needs `reset_mfa` |

Secrets (`GOOGLE_CLIENT_SECRET`, `MFA_ENCRYPTION_KEY`) live only in the root-owned `.env` on the server (Constitution VI). The CI workflow gets none.
