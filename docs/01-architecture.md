# 01 · System Architecture

## Architectural Overview
**Story Studio** is a monorepo composed of a TypeScript **Next.js 16** studio frontend and a Python **Django 5.2 / DRF** API backend, backed by the server's native **PostgreSQL 17** database (`studio_db`) and a stack-local **Redis 7** + **Celery** worker for image processing, manuscript exports, and comic page rendering. It runs as an isolated Docker Compose project (`studio-prod`) inside the existing `home-cloud` `apps` VM (`10.10.0.10`) and is exposed publicly only at `https://studio.malayonlineclasses.in` through the existing Cloudflare Tunnel.

```mermaid
flowchart LR
    User["Author Browser (HTTPS)"] --> CF["Cloudflare Edge + Tunnel (moc-prod)"]
    CF -->|"studio.malayonlineclasses.in"| Caddy["studio-caddy :80 (X-Accel-Redirect, CSP)"]
    Caddy -->|"/api/*, /_allauth/*, /admin/*"| API["Django 5.2 + DRF (Gunicorn)"]
    Caddy -->|"/internal-media/* (auth gated)"| HDD["/srv/hdd/media/studio-malay-online-classes"]
    Caddy -->|"/*"| Web["Next.js 16 Studio (TipTap + Swimlanes + Comic Canvas)"]
    API --> PG["Host PostgreSQL 17 (10.10.0.1:5432 / studio_db)"]
    API --> Redis["studio-redis (cache + Celery broker)"]
    Worker["Celery Worker (Pillow+Raqm, WeasyPrint, python-docx, ebooklib)"] --> Redis
    Worker --> PG
    Worker --> HDD
```

## Monorepo Layout
Mirrors `malay-online-classes` so tooling, workflows, and operational mental models stay identical across projects:

```text
studio-malay-online-classes/
├── apps/
│   ├── api/                    # Django 5.2 + DRF + Celery (no Wagtail)
│   │   ├── config/             # settings/{base,dev,ci,prod}.py, urls.py, celery.py
│   │   ├── core/               # Base models, BackgroundJob, rich text + word count, errors, permissions, pagination, ordering
│   │   ├── accounts/           # Custom User, allauth headless, TOTP 2FA
│   │   ├── projects/           # Project (= Universe), ProjectMember
│   │   ├── manuscript/         # Series, Work, Part, Chapter, Scene, MatterPage, beats, snapshots, drafts, plotlines, structure, scene links, mentions
│   │   ├── world/              # EntityType, WorldEntity + typed kinds, looks, relationships, routes, glossary, arcs, maps
│   │   ├── media_lib/          # MediaAsset (images + documents), attachments, regions, generation records, collections
│   │   ├── timeline/           # Calendars, events, participants, facts, world_state, continuity engine
│   │   ├── knowledge/          # Notes, secrets & knowledge events, reader reveals, story threads
│   │   ├── portability/        # Exports (DOCX/EPUB/PDF/MD), manuscript import, Offline Project Folder, hardcopy pack
│   │   ├── comics/             # AdaptationScript, ScriptBeat/Line, ComicIssue/Page/Panel/PanelOverlay, extractor, matcher, paginator, lettering, renderer (Slices 014–016)
│   │   └── screenplay/         # RESERVED (Film slices 017–019) — do not create yet
│   └── web/                    # Next.js 16 App Router (TS strict, Tailwind v4, shadcn/ui primitives: ADR-0014)
│       ├── src/app/            # Routes (docs/07 §2): auth, Universes dashboard, studio (/projects/[slug]/...)
│       ├── src/features/       # One folder per feature: manuscript, editor, bible, media, timeline, continuity, maps, knowledge, backup, comics
│       ├── src/components/     # Shared UI primitives + studio shell (Binder, Inspector, TopBar, CommandPalette)
│       └── src/lib/            # Configured API client, error type (see docs/guides/03-frontend-playbook.md)
├── packages/
│   └── api-client/             # Generated OpenAPI TypeScript client (never hand-edited)
├── infra/
│   └── docker/
│       ├── compose.dev.yml     # Local dev VM stack (hot reload, local Postgres/Redis/Mailpit)
│       ├── compose.ci.yml      # Clean CI stack used by `just gate`
│       ├── compose.prod.yml    # Production stack (project `studio-prod`, host PostgreSQL via DATABASE_URL)
│       ├── caddy/              # Caddyfile.dev, Caddyfile.prod (private media X-Accel-Redirect, strict CSP)
│       └── gate/               # Pinned toolbox Dockerfile for `just gate`
├── scripts/
│   ├── gate/                   # gate.sh + steps.sh (single CI definition: GitHub-hosted workflow; hc-gate reads its result)
│   └── slice-brief.sh          # Prints one slice brief + its Read-first list from docs/08-slice-roadmap.md
├── docs/                       # Start at docs/guides/00-start-here.md; domain specs in docs/domain/; ADRs in docs/adr/
├── specs/                      # Spec Kit feature folders (specs/000-foundation/, …)
└── justfile                    # Unified dev, test, client-gen, and gate commands
```

## Where the details live
Exact models: `docs/domain/` (start with `00-conventions.md`). API contract: `docs/13-api.md`. Implementer guides: `docs/guides/`. This page only explains the big picture.

## Key Architectural Decisions

### 1. Why Django 5.2 + DRF (without Wagtail)?
- **Domain power:** Story Studio is an **authoring IDE & temporal consistency engine**, not a marketing CMS. Dropping Wagtail removes CMS bloat while keeping Django's rock-solid ORM, migrations, permissions, `django-allauth` headless auth + 2FA, and `drf-spectacular` OpenAPI generation.
- **Python ecosystem superpower:** The Continuity Conflict Engine (graph shortest-path travel times + interval overlap + location tree containment), Unicode/Devanagari PDF typesetting (`WeasyPrint` + Pango/HarfBuzz), Word export (`python-docx`), EPUB (`ebooklib`), and high-res comic lettering/rendering (`Pillow` + `libraqm0`) are all first-class, free, offline Python libraries.
- **Shared muscle memory:** Same Python/TS monorepo structure, OpenAPI client generation (`packages/api-client`), `just gate` contract, and `home-cloud` operations pattern as `malay-online-classes`.

### 2. Private Media Delivery (Never Public)
Uploaded illustrations and exports are private creative intellectual property:
1. Original uploads and generated thumbnails live under `/srv/hdd/media/studio-malay-online-classes/` (never in git, never served directly from a public folder).
2. Requests to `/api/v1/projects/{project_id}/media/{asset_id}/file/?variant=thumb|web|original` authenticate the user and verify `ProjectMember` access in Django.
3. Django responds with an empty body and `X-Accel-Redirect` (Caddy `handle_response` / internal file server pattern) so Caddy streams the file directly from disk at native speed without tying up Gunicorn workers.

### 3. Autosave & Conflict-Safe Editing
Writers lose trust permanently if a draft disappears:
- Every `Scene` carries an integer `revision` (optimistic locking counter).
- TipTap debounces edits (1.5 s idle or 10 s max) and sends `PUT /api/v1/projects/{project_id}/scenes/{id}/content/` with the `revision` it last saw; unsaved text is also kept in the browser (IndexedDB) until the server confirms.
- If a second tab edited the scene meanwhile, the API returns `409 Conflict` with the server version so the UI presents a clean side-by-side merge/keep choice instead of silently overwriting prose.
- Automatic background snapshots are created before destructive edits or major status transitions, alongside manual named snapshots ("Before Chapter 4 Rewrite").

### 4. Asynchronous Heavy Work via Celery
To keep HTTP responses snappy (< 200 ms) and stay lightweight:
- **Synchronous:** CRUD, Outliner reorder, Scene autosave, Continuity Conflict evaluation (fast in-memory Python over a project's events — typically < 30 ms even for 1,000 events!).
- **Asynchronous (Celery, single concurrency=2 worker, all tracked as `BackgroundJob`s):** image thumbnails, exports and hardcopy packs, manuscript and Project Folder imports, entity merges, bulk replace, full continuity runs on very large universes, and comic page rendering.
- **Never on this server:** AI inference, video/audio processing (ADR-0011).

### 5. Resource Budget on `home-cloud` (Target ≤ 1.5 GiB steady-state)
The Ubuntu server has 30 GiB RAM total (live `apps` VM = 12 GiB, `malay-online-classes` uses ~3.5–4 GiB idle, `hc-gate` throwaway VM = 7 GiB until 2026-12-03; now CI runs on GitHub, so 0 GiB on the server). `studio-prod` is intentionally lean (no ML models, no video transcoding, no Wagtail):

| Service (`studio-prod`) | Memory Limit | Expected Idle | Role |
|---|---|---|---|
| `studio-caddy` | 128 MiB | ~25 MiB | Internal router, CSP headers, auth-gated media streaming |
| `studio-web` | 512 MiB | ~220 MiB | Next.js 16 standalone server |
| `studio-api` | 512 MiB | ~200 MiB | Django 5.2 + DRF (2 Gunicorn workers) |
| `studio-worker` | 768 MiB | ~180 MiB | Celery worker (2 processes; spikes briefly during PDF/Comic export) |
| `studio-redis` | 128 MiB | ~20 MiB | Cache + Celery broker (`volatile-lru`, password + AOF) |
| **Total** | **2.05 GiB cap** | **~645 MiB idle** | Comfortably fits in the `apps` VM alongside `malayonlineclasses.in` |

### 6. Portability (AWS-Ready)
Nothing in application code depends on Incus or `home-cloud` scripts:
- Standard `DATABASE_URL`, `REDIS_URL`, `MEDIA_ROOT`, `SITE_URL`, and `EMAIL_URL`.
- Moving to AWS (ECS/EC2 + RDS + S3/EFS) requires only environment config and an optional Django storage backend swap.
