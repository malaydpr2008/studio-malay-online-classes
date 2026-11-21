<!--
Sync Impact Report
- Version change: template → 1.0.0 (initial ratification, 2026-11-20)
- Amendment 1.1.0 (2026-11-20, ADR-0007): Standardized public subdomain and runtime identifiers to `studio.malayonlineclasses.in` (**Story Studio**, `studio_db`, `studio-prod`) and documented the deferred Film / Screenplay, Breakdown, Stripboard, Storyboard & Browser Animatic module (`docs/11-film-and-screenplay.md`, Slices `013`–`015`) sharing the same Project, Story Bible, Media Library, and Timeline Continuity Engine.
- Amendment 1.2.0 (2026-11-21, `home-cloud` D20, ADR-0003 amendment): Principle VIII. PR checks run `just gate` on the first PC's self-hosted runner `dev-pc` (the server is short of memory); the server's `hc-gate` stays the only go-live check on `main`. Dev toolchains run in the memory-limited dev VM (`home-cloud` S22).
- Principles added: I–IX (tailored for studio.malayonlineclasses.in)
- Sections added: Technology & Platform Constraints; Development Workflow & Quality Gates; Governance
- Dependent docs: GEMINI.md, CLAUDE.md, docs/00-vision.md through docs/10-agent-team.md, docs/adr/0007
-->

# Story Studio (`studio.malayonlineclasses.in`) Constitution

## Core Principles

### I. API-First, Single Source of Truth
Every domain capability is exposed through the Django REST API and described in the OpenAPI schema (`drf-spectacular`) **before** the web app consumes it. The Next.js frontend MUST call the backend through the generated TypeScript client in `packages/api-client`. Domain rules — permissions, project ownership, continuity conflict detection, export generation, and comic beat parsing — MUST live in backend Python services so logic never drifts between views, exports, or future clients.

### II. Vertical Slices via Spec Kit (NON-NEGOTIABLE)
Work is delivered slice by slice (DB → API → UI → tests) following `docs/08-slice-roadmap.md`. Every slice goes through `/slice-kickoff` (`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-checklist` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement`) and finishes with `/slice-wrapup`. No feature code is merged without a spec in `specs/NNN-*/` and a `validation.md` recording measured checks.

### III. Continuity & Data Integrity Are Test-First
The Continuity Conflict Engine (location overlap, hierarchical location containment, travel-time gaps, lifespan/state rules, unique item overlap, flashback/chronology checks), project access controls, autosave concurrency, and export pipelines MUST have deterministic unit and API tests (`pytest`) written before or alongside implementation. Every user story in a slice needs at least one automated acceptance test (`pytest` or Playwright E2E).

### IV. Text-First Novel Craft, Visual-Ready by Design
Prose writing is always clean, fast, and distraction-free — never slowed down by heavy media or comic UI. Visual galleries attach cleanly through a shared Project Media Library without bloating manuscript responses. Manuscript prose is stored as structured TipTap JSON (plus plain-text projections for search, word counts, and exports) so Unicode/Devanagari text and future Comic Creator beat extraction work without rewrites.

### V. Full Unicode & Devanagari Fidelity
The studio interface is in English for rapid iteration, while all novel text, Story Bible notes, exports (DOCX, EPUB, PDF), and comic speech bubbles MUST support full Unicode including properly shaped Devanagari/Hindi (HarfBuzz/Pango/Raqm + Noto fonts). Raw font fallbacks that break Devanagari conjuncts are treated as defects.

### VI. Private & Secure by Default
All novel projects, Story Bible entries, timelines, drafts, and uploaded artwork are strictly private behind authentication. Multi-user ownership (`owner` + `ProjectMember` roles) is enforced at the queryset and permission layer from Slice 001, even while public registration defaults to closed (`ALLOW_SIGNUPS=false`). Media files are never exposed via unauthenticated public URLs; Caddy serves verified private files via internal redirects (`X-Accel-Redirect`). Secrets live only in root-owned `.env` files outside git.

### VII. Self-Hosted, Lean & Portable Operations
The application runs in Docker Compose (`infra/docker/compose.prod.yml`) on the home Ubuntu server inside the shared `apps` VM alongside `malayonlineclasses.in`, using its own PostgreSQL 17 database (`studio_db`), isolated HDD media folder (`/srv/hdd/media/studio-malay-online-classes/`), and a hostname on the existing Cloudflare Tunnel (`studio.malayonlineclasses.in`). Total steady-state RAM MUST stay ≤ 1.5 GiB so it never starves `malayonlineclasses.in` or the 7 GiB CI gate VM. Zero paid services or credit cards (home-cloud D5). Everything MUST remain portable to any standard Linux/Docker host (including AWS).

### VIII. Zero GitHub Minutes — Local Gate Is Law
`just gate` is the one CI definition, and no run uses billed GitHub minutes. Every PR MUST pass `just gate` (lint, typechecks, migration checks, pytest, Vitest, Next.js build, OpenAPI client freshness, and Playwright E2E) on the first PC's self-hosted runner `dev-pc` before merging to `main`. Only the server's `hc-gate`, running `just gate` on each new `main` commit inside a throwaway Incus VM (`ci-base` / `br-ci`), decides what goes live: the first PC is untrusted (`home-cloud` D16/D17) and never holds secrets. A real failing test never gets waived.

### IX. Boring Technology, Clean Extension Points
Prefer Django/DRF built-ins, PostgreSQL 17, TipTap/ProseMirror, and mature Python document/image libraries (`python-docx`, `ebooklib`, `WeasyPrint`, `Pillow` + `libraqm0`) over speculative custom frameworks. Design clean seams for deferred capabilities (AI image generation hooks, Vertical Webtoon strip export, collaborator invites) without building unused code early (YAGNI).

## Technology & Platform Constraints

- **Frontend:** Next.js 16 (App Router, TypeScript strict), Tailwind CSS v4 (design tokens), TipTap/ProseMirror (rich-text editor), TanStack Query, HTML5/SVG Canvas (timeline swimlanes & comic page editor).
- **Backend:** Python 3.13, Django 5.2 + DRF + `drf-spectacular`, `django-allauth` (headless, email + Google OAuth + TOTP 2FA), Celery + Redis (image thumbnails, exports, comic rendering). No Wagtail.
- **Database:** Native host PostgreSQL 17 (`studio_db`, role `studio_user`, `en_US.UTF-8`, backed up by `pgBackRest` + `restic`).
- **Media Storage:** Host HDD `/srv/hdd/media/studio-malay-online-classes/` (originals + WebP thumbnails + temporary export artifacts).
- **Edge:** Existing Cloudflare Tunnel (`moc-prod`) → `studio-caddy:80` → `web` / `api`.
- **Exports:** `python-docx` (DOCX), `ebooklib` (EPUB), `WeasyPrint` (Unicode/Devanagari PDF), `Pillow` + `libraqm0` (thumbnails + comic PNG/PDF/CBZ).

## Development Workflow & Quality Gates

1. Branch per slice: `NNN-slice-name`. Conventional Commits.
2. Keep `.agents/skills/` + `GEMINI.md` (strictly < 24 KB) and `.claude/skills/` + `CLAUDE.md` in sync.
3. Before merging any PR to `main`: `just gate` MUST pass cleanly in a fresh throwaway `ci-base` VM (`hc-gate`), with measured results recorded in `specs/NNN-*/validation.md`.
4. Architectural decisions are recorded as ADRs in `docs/adr/`.
5. Any change affecting `home-cloud` (PostgreSQL roles, `apps` VM Compose, `edge.json`, `hc-gate`, `hc-watch`) is coordinated and logged in `home-cloud/docs/07-coordination.md`.

## Governance

This constitution supersedes ad-hoc preferences. Amendments require a documented rationale, a semantic version bump, and updates to dependent docs. Every `/speckit-plan` MUST include a Constitution Check against Principles I–IX.

**Version**: 1.2.0 | **Ratified**: 2026-11-20 | **Last Amended**: 2026-11-21
