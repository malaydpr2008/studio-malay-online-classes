<!--
Sync Impact Report
- Version change: template → 1.0.0 (initial ratification, 2026-11-20)
- Amendment 1.1.0 (2026-11-20, ADR-0007): Standardized public subdomain and runtime identifiers to `studio.malayonlineclasses.in` (**Story Studio**, `studio_db`, `studio-prod`) and documented the deferred Film / Screenplay, Breakdown, Stripboard, Storyboard & Browser Animatic module (`docs/11-film-and-screenplay.md`, Slices `013`–`015`) sharing the same Project, Story Bible, Media Library, and Timeline Continuity Engine.
- Amendment 1.2.0 (2026-11-21, `home-cloud` D20, ADR-0003 amendment): Principle VIII. PR checks run `just gate` on the first PC's self-hosted runner `dev-pc` (the server is short of memory); the server's `hc-gate` stays the only go-live check on `main`. Dev toolchains run in the memory-limited dev VM (`home-cloud` S22).
- Amendment 1.3.0 (2026-11-22, ADRs 0008–0013): Universe → Series → Work hierarchy; one `WorldEntity` base with custom types; timeline as single source of truth with facts over time and world state; media limited to images + documents (no video/audio while on Cloudflare Tunnel); no AI on this server (second PC only); two-way Offline Project Folder; adaptation-script comic pipeline with server lettering. New Principle X (Documentation Is the Contract). Slices renumbered 000–021 (novel 000–013, comics 014–016, film 017–019, AI node 020, video 021).
- Amendment 1.3.1 (2026-11-22, PATCH, Slice 000 doc issue 1): workflow item 3 reworded to match D20 — PRs pass `just gate` on `dev-pc` (or in the dev VM until the runner exists); `hc-gate` tests `main` after merge and alone decides go-live.
- Amendment 1.4.0 (2026-12-03, `home-cloud` D21, ADR-0003 amendment 3): Principle VIII and workflow item 3. The repo is public; `just gate` runs on GitHub-hosted runners on every PR and every push to `main` (free for public repos); `hc-gate` reads the push run on `main` and alone decides go-live; the server's `ci-base` VM and the first PC's runner are gone. One dev VM for all projects, kept only while development needs it.
- Principles added: I–IX (tailored for studio.malayonlineclasses.in); X added in 1.3.0
- Sections added: Technology & Platform Constraints; Development Workflow & Quality Gates; Governance
- Dependent docs: GEMINI.md, CLAUDE.md, docs/00–15, docs/domain/*, docs/guides/*, docs/adr/0004–0013, .claude/agents/*, .agents/plugins/novel-team/agents/*, .specify/templates/spec-template.md, plan-template.md
-->

# Story Studio (`studio.malayonlineclasses.in`) Constitution

## Core Principles

### I. API-First, Single Source of Truth
Every domain capability is exposed through the Django REST API and described in the OpenAPI schema (`drf-spectacular`) **before** the web app consumes it. The Next.js frontend MUST call the backend through the generated TypeScript client in `packages/api-client`. Domain rules — permissions, project ownership, continuity conflict detection, export generation, and comic beat parsing — MUST live in backend Python services so logic never drifts between views, exports, or future clients.

### II. Vertical Slices via Spec Kit (NON-NEGOTIABLE)
Work is delivered slice by slice (DB → API → UI → tests) following `docs/08-slice-roadmap.md`. Every slice goes through `/slice-kickoff` (`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-checklist` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement`) and finishes with `/slice-wrapup`. No feature code is merged without a spec in `specs/NNN-*/` and a `validation.md` recording measured checks.

### III. Continuity & Data Integrity Are Test-First
The Continuity Conflict Engine (all rules in `docs/domain/06-timeline.md` §11), world-state computation, project access controls, autosave concurrency, and export pipelines MUST have deterministic unit and API tests (`pytest`) written before or alongside implementation. Every user story in a slice needs at least one automated acceptance test (`pytest` or Playwright E2E). Where `docs/guides/04-testing-and-golden-universe.md` lists golden expectations for a slice, they are acceptance tests and MUST pass exactly.

### IV. Text-First Novel Craft, Visual-Ready by Design
Prose writing is always clean, fast, and distraction-free — never slowed down by heavy media or comic UI. Visual galleries attach cleanly through a shared Project Media Library without bloating manuscript responses. Manuscript prose is stored as structured TipTap JSON following the single schema in `docs/domain/03-richtext.md` (plus server-computed plain-text projections for search, word counts, and exports) so Unicode/Devanagari text, Markdown round-trips, and comic script extraction work without rewrites. Every "current" fact (who is where, who holds what, alive or not) is computed from the timeline, never stored twice (ADR-0010).

### V. Full Unicode & Devanagari Fidelity
The studio interface is in English for rapid iteration, while all novel text, Story Bible notes, exports (DOCX, EPUB, PDF), and comic speech bubbles MUST support full Unicode including properly shaped Devanagari/Hindi (HarfBuzz/Pango/Raqm + Noto fonts). Raw font fallbacks that break Devanagari conjuncts are treated as defects.

### VI. Private & Secure by Default
All novel projects, Story Bible entries, timelines, drafts, and uploaded artwork are strictly private behind authentication. Multi-user ownership (`owner` + `ProjectMember` roles) is enforced at the queryset and permission layer from Slice 001, even while public registration defaults to closed (`ALLOW_SIGNUPS=false`). Media files are never exposed via unauthenticated public URLs; Caddy serves verified private files via internal redirects (`X-Accel-Redirect`). Secrets live only in root-owned `.env` files outside git.

### VII. Self-Hosted, Lean & Portable Operations
The application runs in Docker Compose (`infra/docker/compose.prod.yml`) on the home Ubuntu server inside the shared `apps` VM alongside `malayonlineclasses.in`, using its own PostgreSQL 17 database (`studio_db`), isolated HDD media folder (`/srv/hdd/media/studio-malay-online-classes/`), and a hostname on the existing Cloudflare Tunnel (`studio.malayonlineclasses.in`). Total steady-state RAM MUST stay ≤ 1.5 GiB so it never starves `malayonlineclasses.in` or the 7 GiB CI gate VM. Zero paid services or credit cards (home-cloud D5). **No video or audio** is stored or served while the site runs behind Cloudflare Tunnel (home-cloud C13, ADR-0011). **No AI model runs on this server**; AI work may run only on a separate PC the owner approves, and paid AI services need the owner's explicit yes per service. Everything MUST remain portable to any standard Linux/Docker host (including AWS).

### VIII. One Gate, Run by GitHub — The Gate Is Law
`just gate` is the one CI definition, and no run uses billed GitHub minutes (the repo is public, so GitHub-hosted runners are free). Every PR MUST pass `just gate` (lint, typechecks, migration checks, pytest, Vitest, Next.js build, OpenAPI client freshness, and Playwright E2E) in GitHub's `gate (just gate)` check before merging to `main`; `main` requires it. Only the push run on `main`, read by the server's `hc-gate` (`home-cloud` D21: all jobs passed on GitHub-hosted runners), decides what goes live. The workflow never receives secrets. A real failing test never gets waived.

### IX. Boring Technology, Clean Extension Points
Prefer Django/DRF built-ins, PostgreSQL 17, TipTap/ProseMirror, and mature Python document/image libraries (`python-docx`, `ebooklib`, `WeasyPrint`, `Pillow` + `libraqm0`) over speculative custom frameworks. Design clean seams for deferred capabilities (film, AI node on a second PC, video/audio, desktop sync tool) and document them as **Reserved** without building unused code early (YAGNI). No generic string links between tables; use real foreign keys (ADR-0009).

### X. Documentation Is the Contract
Implementation follows the written plan, read in this authority order: constitution → ADRs → `docs/domain/*` → `docs/13-api.md` → feature docs → slice roadmap → slice spec (`docs/guides/00-start-here.md` §1). Each slice brief in `docs/08-slice-roadmap.md` has a **Read first** context pack; specs MUST list their source documents by `path §section` and cite them in every functional requirement. When docs are silent or contradictory, implementers stop and ask instead of inventing fields, endpoints, error codes, or rules. A PR that changes behaviour or a data field updates the matching doc in the same PR. Anything marked **Reserved** is never built early.

## Technology & Platform Constraints

- **Frontend:** Next.js 16 (App Router, TypeScript strict), Tailwind CSS v4 (design tokens), TipTap/ProseMirror (rich-text editor), TanStack Query, HTML5/SVG Canvas (timeline swimlanes & comic page editor).
- **Backend:** Python 3.13, Django 5.2 + DRF + `drf-spectacular`, `django-allauth` (headless, email + Google OAuth + TOTP 2FA), Celery + Redis (image thumbnails, exports, comic rendering). No Wagtail.
- **Database:** Native host PostgreSQL 17 (`studio_db`, role `studio_user`, `en_US.UTF-8`, backed up by `pgBackRest` + `restic`).
- **Media Storage:** Host HDD `/srv/hdd/media/studio-malay-online-classes/` (originals + WebP thumbnails + temporary export/import artifacts). Images (PNG/JPEG/WebP) and documents (PDF/TXT/MD) only.
- **Edge:** Existing Cloudflare Tunnel (`moc-prod`) → `studio-caddy:80` → `web` / `api`.
- **Exports & imports:** `python-docx` (DOCX), `ebooklib` (EPUB), `WeasyPrint` (Unicode/Devanagari PDF), `Pillow` + `libraqm0` (thumbnails, comic lettering and PNG/CBZ; PDF via `img2pdf`), `markdown-it-py` (Markdown + Offline Project Folder).

## Development Workflow & Quality Gates

1. Branch per slice: `NNN-slice-name`. Conventional Commits.
2. Keep `.agents/skills/` + `GEMINI.md` (strictly < 24 KB) and `.claude/skills/` + `CLAUDE.md` in sync.
3. Before merging any PR to `main`: `just gate` MUST pass in the PR's GitHub check (run it in the dev VM first for fast feedback), with measured results recorded in `specs/NNN-*/validation.md`. After the merge, GitHub runs it again on the `main` push; `hc-gate` reads that run, and only a passed run may ever put a commit live.
4. Architectural decisions are recorded as ADRs in `docs/adr/`.
5. Any change affecting `home-cloud` (PostgreSQL roles, `apps` VM Compose, `edge.json`, `hc-gate`, `hc-watch`) is coordinated and logged in `home-cloud/docs/07-coordination.md`.
6. Every spec has a "Source documents" section (Principle X); every plan copies exact fields from `docs/domain/*` and lists owned endpoints from `docs/13-api.md` §7.


## Governance

This constitution supersedes ad-hoc preferences. Amendments require a documented rationale, a semantic version bump, and updates to dependent docs. Every `/speckit-plan` MUST include a Constitution Check against Principles I–X.

**Version**: 1.4.0 | **Ratified**: 2026-11-20 | **Last Amended**: 2026-12-03
