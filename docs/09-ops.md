# 09 · Self-Hosted Operations & `home-cloud` Integration

Story Studio is built to run reliably on the owner's Ubuntu 26.04 `home-cloud` server alongside live `https://malayonlineclasses.in` at **₹0/month**, while staying 100% portable to any standard Linux/Docker host (including AWS).

## 1. Production Placement on `home-cloud`
Per the owner's decision (2026-11-20), `studio.malayonlineclasses.in` shares the existing Incus **`apps` VM** (`10.10.0.10`, 6 vCPU, 12 GiB RAM) as a completely separate Docker Compose stack (`studio-prod`):

| Resource | `malay-online-classes` (existing) | `studio-malay-online-classes` (new) | Isolation Guarantee |
|---|---|---|---|
| Compose project | `moc-prod` (`/srv/moc/app`) | `studio-prod` (`/srv/studio/app`) | Separate containers, images, and networks; restarting `studio-prod` never touches `moc-prod` |
| Secrets file (mode 600) | `/etc/moc/prod.env` | `/etc/studio/prod.env` | Completely separate credentials & Django `SECRET_KEY` |
| PostgreSQL 17 (host `10.10.0.1:5432`) | DB `malay_online_classes_db`, user `malay_online_classes_user` | DB `studio_db`, user `studio_user` (no superuser/CREATEDB, SSL required, `scram-sha-256`) | Least-privilege DB separation; neither app can read the other's database |
| HDD Storage | `/srv/hdd/media/malay-online-classes/` | `/srv/hdd/media/studio-malay-online-classes/` | Dedicated virtiofs share + separate `restic` backup path |
| Public Hostname | `malayonlineclasses.in` → `moc-caddy:80` | `studio.malayonlineclasses.in` → `studio-caddy:80` | Routed over a tiny shared edge Docker network (`hc-edge-net`) attached to the existing `cloudflared` tunnel (`moc-prod`) |

### Slice 012 go-live notes (recorded in Slice 001; see `specs/001-accounts-universe-workspace/contracts/env.md`)
- **Worker runs Celery beat embedded (`-B`):** the production worker command must keep `-B -s /tmp/celerybeat-schedule` (`celery -A config worker -B -s /tmp/celerybeat-schedule -l INFO -c 1`, as in `compose.dev.yml`/`compose.ci.yml`). Without `-B` the nightly Trash purge never runs. No extra container, no extra RAM.
- **`ALLOW_SIGNUPS=false`** in `/etc/studio/prod.env`. Public sign-up stays closed; accounts are made with `manage.py create_user`. Turning it on is only the owner's decision.
- **`GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`:** the owner creates a free Google OAuth client (Google Cloud console, no card needed) with redirect URL on `https://studio.malayonlineclasses.in`, and puts both values only in the root-owned mode-600 `/etc/studio/prod.env`. While the id is empty, the Google button is hidden. The CI workflow never gets them.
- **`ENABLE_ADMIN=false`** (the default). Production settings refuse `true`: Django admin is a password-only login that would skip two-step codes. Admin exists only in the dev stack.
- **`SITE_URL=https://studio.malayonlineclasses.in`** (reset-password links).
- **`MFA_ENCRYPTION_KEY`** (secret, new in Slice 001): a Fernet key that encrypts TOTP secrets and recovery-code seeds at rest. Make one with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` and put it only in `/etc/studio/prod.env`. Production settings refuse an empty or malformed key, or the public dev/ci/test keys. If it is lost or changed, every stored two-step secret is unreadable and each user needs `reset_mfa`. Back it up with the other secrets.
- **Google OAuth callback URL:** in the Google console, add `https://studio.malayonlineclasses.in/_allauth/accounts/google/login/callback/` as the authorised redirect URI.
- **Other Slice 001 variables:** `MFA_TOTP_ISSUER` (default `Story Studio`), `SESSION_COOKIE_AGE` (default 14 days). Full table with dev/ci/prod values: `specs/001-accounts-universe-workspace/contracts/env.md`; dev defaults: `.env.example`.
- **Nightly Trash purge:** beat runs `core.tasks.purge_expired_trash` daily at 03:30 Asia/Kolkata. It deletes universes (and, as slices register kinds, other items) trashed longer than `settings.trash_days` (30).

### Cloudflare Tunnel & DNS Update (`home-cloud/infra/edge/edge.json`)
Security review notes for go-live (Slice 001, 2026-12-05):
- Back up `MFA_ENCRYPTION_KEY` together with the database; without it nobody can finish a two-step sign-in.
- Production `DJANGO_ALLOWED_HOSTS` must include `api`: the web server's session check calls the API at `api:8000`.
- `Caddyfile.prod` needs `handle_response` for `X-Accel-Redirect` (serve `/internal-media/` from the media folder) before any job writes an output file; today a download would be an empty 200.
- Narrow `trusted_proxies private_ranges` in `Caddyfile.prod` so the per-IP login limit counts real clients.
- Sign in right after `create_user`: until two-step is set up, a new account is protected only by its password.

When Slice 012 goes live, `home-cloud` adds:
1. Tunnel ingress rule: `{"hostname": "studio.malayonlineclasses.in", "service": "http://studio-caddy:80"}` (before the final `http_status:404` catch-all).
2. Proxied CNAME DNS record: `studio.malayonlineclasses.in` → `@tunnel`.
3. Cloudflare cache rule: bypass `/api/*`, `/_allauth/*`, and `/internal-media/*` on `studio.malayonlineclasses.in`; cache only `/_next/static/*`.

## 2. Backups & Disaster Recovery (Zero Data Loss)
Because `studio_db` runs on the host's native PostgreSQL 17 and artwork lives on `/srv/hdd/media/studio-malay-online-classes/`:
- **Database:** Automatically included in **`pgBackRest`** continuous WAL archiving (point-in-time recovery to the minute!) AND added to the nightly `pg_dump` manifest + encrypted `restic` archive (7 daily / 4 weekly / 6 monthly).
- **Media & Artwork:** `/srv/hdd/media/studio-malay-online-classes/` added to the nightly encrypted `restic` backup job.
- **Monthly Restore Drill:** `studio-malay-online-classes` supplies `scripts/prod/restore-check.sh` to verify restored row counts (`projects`, `scenes`, `characters`, `timeline_events`, `media_assets`) into `studio_restore_test`.
- **In-App Portability (Slice 011):** the owner can export the two-way **Offline Project Folder** and a printable **hardcopy pack** anytime from `/projects/[slug]/backup` (`docs/14-offline-project-folder.md`). This is an extra, human-readable copy; the server backups above remain the real disaster recovery.
- **Media size watch:** the media folder grows with artwork; Slice 006 adds a per-universe storage meter, and the restic job's size is reviewed monthly with the restore drill.

## 3. Local Development & Zero-Minute Local CI on This PC
The production Ubuntu host intentionally has no `docker`, `node`, `pnpm`, or `uv` installed directly on the host OS. Therefore:

### A. Day-to-Day Development (the dev VM, `home-cloud` S22)
- The memory-limited development VM that `home-cloud` S22 builds for the app and Studio (size from S22's measurements; the server is short of memory, D20), mount-sharing `/home/malay-dixit/AI_Lab/studio-malay-online-classes`, runs Docker Compose (`compose.dev.yml`) with hot-reloading Next.js, Django, local Postgres 17, Redis, and Mailpit.
- Keeps the Ubuntu production host clean. Daily commands: `README.md` ("Daily workflow").
- **Dev VM rules learned in Slice 000:** programs can't be executed from the shared repo folder ("Bad address") and SQLite databases there fail ("disk I/O error"). So virtualenvs, caches and the gate's work clone live on the VM's own disk or inside containers; the API reloader and Next.js watch by polling (`WATCHFILES_FORCE_POLLING`, `WATCHPACK_POLLING`); web checks run in throwaway containers (`docker compose run`) so they don't share the dev server's memory limit.
- **Web container memory (Slice 001):** the dev `web` container has `mem_limit: 2048m` (`infra/docker/compose.dev.yml`); at 1200m the E2E compiles got it OOM-killed. After hours of hot reload it can still be killed, so run `just dev-restart` (or `docker compose restart web`) before a long E2E run.
- Stopped automatically when not coding so it consumes 0 RAM during idle/production hours.
- **One dev VM for all projects** (owner, 2026-12-03): the app and Studio share it; it stays only while development needs it, otherwise it is removed.

### B. CI & Go-Live Check (`just gate` on GitHub; `hc-gate` reads the result — `home-cloud` D21, 2026-12-03)
- **Now:** the repo is public. `.github/workflows/ci.yml` runs `just gate` on GitHub-hosted runners (free) on every PR and every push to `main`; `main` requires the `gate (just gate)` check. The server's `hc-gate` has `"check": "github"` for Studio: it reads the push run on `main` with no token and marks the commit deployable only if every job passed on GitHub-hosted runners. No VM runs on the server; `ci-base` is deleted. The bullets below about `ci-base`, `br-ci`, the deploy key and `dev-pc` describe the setup **before 2026-12-03** (kept for history; `hc-gate` can switch back with `"check": "vm"`).
- `home-cloud/infra/gate/bin/hc-gate` was extended in Slice 000 (owner-authorised `home-cloud` PR, 2026-11-22) to read `infra/gate/repos.json` (installed at `/usr/local/lib/home-cloud/gate/repos.json`): repo `app` (the website, unchanged paths, the only one deployed) and repo `studio` (own read-only deploy key `/etc/home-cloud/gate-deploy-key-studio`, mirror `studio.git`, state `state-studio.json`, deployable file `/var/lib/home-cloud/studio-deployable` that nothing reads until Slice 012, run folders `/srv/hdd/ci/runs/<utc>-studio-<sha12>`). `poll` tests the website first. Story Studio setup errors go to `last-error-studio` and never trigger `hc-watch` alerts. Commands: `sudo hc-gate status`, `sudo hc-gate run --repo studio [--retry|--trial-failing]`.
- Both repos share the **exact same single-run lock** (`/run/home-cloud-gate.lock`), **`ci-base` VM image**, **`br-ci` strict firewall** (internet only — blocks host, LAN, `apps` VM, and PostgreSQL!), and **lowest CPU/disk priority** (`4 vCPU`, `7 GiB`).
- `just gate` inside `studio-malay-online-classes` runs every check in one pinned toolbox (`infra/docker/gate/Dockerfile`):
  0. Router config (`caddy validate` on both Caddyfiles)
  1. API lint & format (`ruff check`, `ruff format --check`)
  2. API static types (`mypy`)
  3. Django migrations check (`makemigrations --check --dry-run`)
  4. API tests (`pytest`; Devanagari PDF/image rendering tests with `REQUIRE_RAQM=true` from Slice 011)
  5. OpenAPI schema validation (`spectacular --validate --fail-on-warn`) & generated TS client freshness (`git diff --exit-code packages/api-client`)
  6. Web lint (`eslint` incl. `jsx-a11y`), format (`prettier`), TypeScript (`typecheck`), unit tests (`vitest` incl. AA token contrast)
  7. Next.js production build (`pnpm --filter web build`)
  8. Playwright E2E smoke & feature suite against `compose.ci.yml` (`Caddyfile.prod` + real headers/CSP!)
- **How the gate isolates itself:** it tests the committed `HEAD` in a clone on local disk (`~/.cache/studio-gate/work`), runs every check in the pinned toolbox image, and the check containers join the throwaway stacks' own Docker networks (`studio-gate-svc_default`, `studio-gate-e2e_default`) instead of using published ports. So it works the same with rootless Docker (dev VM), Docker in WSL (`dev-pc`) and the `hc-gate` VM, and never collides with the main site's gate (`moc-gate-*`). Logs: `.gate/logs/<step>.log`.
- **PR branches are not tested here (`home-cloud` D20, 2026-11-21):** `.github/workflows/ci.yml` runs the same `just gate` on the first PC's self-hosted runner `dev-pc` (no billed minutes). `hc-gate` tests only new `main` commits, and only its result decides a deploy (the first PC is untrusted, D16/D17).

## 4. Monitoring & Alerts (`hc-watch`)
Once Slice 012 launches, `home-cloud/infra/watch/` adds lightweight health checks for `https://studio.malayonlineclasses.in/healthz` and `/api/v1/health/`, sending Telegram alerts on sustained outage alongside `malayonlineclasses.in`.

## 5. Security & Cloudflare Tunnel Compliance Checklist (Every Production Deploy)
- `DJANGO_SETTINGS_MODULE=config.settings.prod` refuses `DEBUG=True`, weak `SECRET_KEY`, missing `DATABASE_URL` SSL, or test email hosts.
- `ALLOW_SIGNUPS=false` by default until the owner deliberately enables multi-writer registration.
- Strict CSP in `Caddyfile.prod` (no `unsafe-eval`, scoped image/font origins).
- All media served strictly behind Django auth + Caddy `X-Accel-Redirect`.
- **No video or audio (`home-cloud` C13, ADR-0011):** Story Studio stores only images and documents. Video/audio uploads are refused until the owner has a static IP and serves the site without Cloudflare Tunnel (Slice 021). No `ffmpeg` worker on this server. The future storyboard animatic runs in the browser over images only.
- **No AI on this server (ADR-0011):** no model weights, no GPU/CPU inference containers in `studio-prod` or the dev VM. AI work only on a second PC (Slice 020).
- **Upload limits fit the tunnel:** Caddy `request_body max_size 50MB`; folder import uploads changed files in ≤ 50 MB batches (Cloudflare allows 100 MB per request).
- Zero secrets committed to git; `.env.prod.example` documents every required variable without values.
