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

### Cloudflare Tunnel & DNS Update (`home-cloud/infra/edge/edge.json`)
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

### A. Day-to-Day Development (the dev VM, `home-cloud` S22 — before Slice 000)
- The memory-limited development VM that `home-cloud` S22 builds for the app and Studio (size from S22's measurements; the server is short of memory, D20), mount-sharing `/home/malay-dixit/AI_Lab/studio-malay-online-classes`, runs Docker Compose (`compose.dev.yml`) with hot-reloading Next.js, Django, local Postgres 17, Redis, and Mailpit.
- Keeps the Ubuntu production host 100% clean and gives < 5 second fast feedback (`just lint`, `just test`, `just typecheck`) while coding!
- Stopped automatically when not coding so it consumes 0 RAM during idle/production hours.

### B. Full CI & Deploy Gate (`just gate` via Multi-Repo `hc-gate` — 0 GitHub Minutes!)
- `home-cloud/infra/gate/bin/hc-gate` is extended in Slice 000 from single-repo hardcoded `malay-online-classes` to a clean multi-repo config (`/etc/home-cloud/gate-repos.json` supporting both `malay-online-classes` and `studio-malay-online-classes`).
- Both repos share the **exact same single-run lock** (`/run/home-cloud-gate.lock`), **`ci-base` VM image**, **`br-ci` strict firewall** (internet only — blocks host, LAN, `apps` VM, and PostgreSQL!), and **lowest CPU/disk priority** (`4 vCPU`, `7 GiB`).
- `just gate` inside `studio-malay-online-classes` runs every check in one pinned toolbox (`infra/docker/gate/Dockerfile`):
  1. API lint & format (`ruff check`, `ruff format --check`)
  2. API static types (`mypy`)
  3. Django migrations check (`makemigrations --check --dry-run`)
  4. API & Continuity Engine tests (`pytest` — including Devanagari PDF/image rendering with `REQUIRE_RAQM=true`)
  5. OpenAPI schema validation (`spectacular --validate --fail-on-warn`) & generated TS client freshness (`git diff --exit-code packages/api-client`)
  6. Web lint (`eslint` incl. `jsx-a11y`), format (`prettier`), TypeScript (`typecheck`), unit tests (`vitest` incl. AA token contrast)
  7. Next.js production build (`pnpm --filter web build`)
  8. Playwright E2E smoke & feature suite against `compose.ci.yml` (`Caddyfile.prod` + real headers/CSP!)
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
