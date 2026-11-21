# Story Studio (`studio.malayonlineclasses.in`) — Agent Guide (Gemini / Antigravity)

Self-hosted professional novel-writing, Story Bible + visual galleries, timeline continuity engine, and comic-creation studio (`malaydpr2008/studio-malay-online-classes`), developed on the home Ubuntu 26.04 server alongside `home-cloud` and `malay-online-classes`.

The project constitution lives at `.specify/memory/constitution.md` (v1.1.0) and wins over everything else. Keep `GEMINI.md` (strictly under 24 KB) and `CLAUDE.md` in sync.

## Stack
- **Frontend (`apps/web`):** Next.js 16 (App Router, TS strict), Tailwind v4 design tokens (Light/Sepia/Dark, WCAG 2.2 AA), TipTap/ProseMirror, TanStack Query, HTML5/SVG canvas (Timeline Swimlanes & Comic Editor). English UI; full Unicode + Devanagari prose/comic support.
- **Backend (`apps/api`):** Python 3.13, Django 5.2 + DRF + `drf-spectacular` + `django-allauth` headless (Email, Google OAuth, TOTP 2FA; `ALLOW_SIGNUPS=false` default) + Celery/Redis. No Wagtail. Modular apps (`manuscript`, `world`, `media_lib`, `timeline`, `exports`, `comics`, plus deferred `screenplay` seam per ADR-0007).
- **Client (`packages/api-client`):** Generated from OpenAPI (`just gen-client`). Never hand-edit.
- **Data & Storage:** Native host PostgreSQL 17 (`studio_db`, role `studio_user`, `en_US.UTF-8`), private media on `/srv/hdd/media/studio-malay-online-classes/` served strictly via Django auth + Caddy `X-Accel-Redirect`.
- **Hosting:** Isolated Docker Compose stack (`studio-prod`, target ≤ 1.5 GiB steady-state) inside `home-cloud`'s shared `apps` VM (`10.10.0.10`), routed through the existing Cloudflare Tunnel (`studio.malayonlineclasses.in`).

## Current status (2026-11-20)
- **Architecture & Planning:** Complete (`docs/00`–`11`, ADRs `0001`–`0007`, Constitution v1.1.0, 7-agent team plugin).
- **Next slice:** Slice `000` — Foundation & Local CI Gate (`just gate` + multi-repo `hc-gate`). Start with `/slice-kickoff 000`.

## Read before touching
| Area | Doc |
|---|---|
| Constitution & non-negotiable rules | `.specify/memory/constitution.md` |
| Vision, personas & scope | `docs/00-vision.md` |
| Architecture, stack, RAM budget | `docs/01-architecture.md` |
| Hierarchy, Binder, Outliner, Corkboard, Editor | `docs/02-novel-writing-and-outliner.md` |
| Database tables & relationships | `docs/03-domain-model.md` |
| Story Bible entities & Shared Media Library | `docs/04-story-bible-and-galleries.md` |
| Timeline Editor & Continuity Conflict Engine | `docs/05-timeline-and-continuity-engine.md` |
| Comic Creator Studio (Final Phase, Slices 011–012) | `docs/06-comic-creator.md` |
| Routes, 3-pane shell, design tokens, shortcuts | `docs/07-ui-and-information-architecture.md` |
| Slice order & briefs (`bash scripts/slice-brief.sh NNN`) | `docs/08-slice-roadmap.md` |
| Server ops, `home-cloud`, local CI (`hc-gate`) | `docs/09-ops.md`, `/home/malay-dixit/AI_Lab/home-cloud/docs/07-coordination.md` |
| Specialized agent team & slice delegation | `docs/10-agent-team.md` |
| Film, Screenplay, Breakdown, Stripboard & Animatic (Phase 3) | `docs/11-film-and-screenplay.md` |
| Key technical choices | `docs/adr/` (`0001`–`0007`) |
| Measured results / known issues | `specs/*/validation.md` |

## Agent Team Delegation (`.agents/plugins/novel-team/`)
| Specialist | Mode | Owns / When to Invoke |
|---|---|---|
| `story-domain-expert` | Read-only | Novel/comic craft & publishing review on Novel & Comic slices (`002`–`008`, `011`–`012` only) |
| `film-domain-expert` | Read-only | Screenplay, 1st AD breakdown/stripboard & cinematography review on Film slices (`013`–`015` only) |
| `ux-architect` | Read-only | UI/UX flow specs during kickoff & pass/fail visual/a11y audit before wrap-up |
| `backend-engineer` | Read/Write | `apps/api/**` & `packages/api-client/schema.yml` (models, DRF, Continuity Engine, Exports, Comics, pytest) |
| `frontend-engineer` | Read/Write | `apps/web/**` & regenerated `packages/api-client/**` (Next.js studio, TipTap, Canvases, Vitest, Playwright) |
| `ops-gate-engineer` | Read/Write | `infra/**`, `scripts/**`, `justfile`, coordinated `home-cloud` infra (`hc-gate`, `studio_db`, Caddy, RAM cap) |
| `qa-security-reviewer` | Read-only | Adversarial Constitution I–IX & multi-tenant security audit (`APPROVE`/`BLOCK`) before every `hc-gate` run |
*(Reuse built-in `browser` for live visual checks and `research` for broad lookups. Default to `invoke_subagent`; use `/teamwork` with `workspace:"share"` on heavy parallel slices.)*

## Workflow & Skills (automatic, don't wait to be asked)
1. Work slice by slice with **GitHub Spec Kit**: specs live in `specs/NNN-name/`, branch = `NNN-name`. Read only the single slice brief via `bash scripts/slice-brief.sh NNN`. Open a PR to `main` and merge only after `just gate` passes.
2. Skills in `.agents/skills/` (mirrored in `.claude/skills/`):
   - `/slice-kickoff NNN`: `specify → clarify → plan → checklist → tasks → analyze`, wait for approval, then implement story by story.
   - `/slice-wrapup`: `converge` → local gate (`just gate` / `hc-gate`) → `validation.md` → docs → PR → merge.
   - `/speckit-constitution`, `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-checklist`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-implement`, `/speckit-converge`.

## Core Guardrails
- **API-First:** Domain rules (permissions, continuity conflict engine, exports, comic beat extraction) live in Django Python services, never duplicated in React.
- **CI (0 billed GitHub minutes; `home-cloud` D20):** PR checks run `just gate` on the first PC's self-hosted runner `dev-pc` (Windows PC; untrusted, D16: tests only, never secrets). The **go-live check** is the server's `hc-gate`: `just gate` on each new `main` commit inside a throwaway `ci-base` Incus VM (sharing `/run/home-cloud-gate.lock` with `malay-online-classes`). Only it decides a deploy (D17).
- **Keep the Ubuntu host clean:** Run Docker/Node/Python dev toolchains inside the memory-limited dev VM (`home-cloud` S22), never directly on the production Ubuntu host.
- **Privacy & Security:** All projects and media are strictly private behind auth (`ProjectMember` scoped); never expose direct public media URLs; never commit `.env` files or secrets.
- **Unicode / Devanagari:** Always verify proper Devanagari shaping (Noto fonts + HarfBuzz/Pango/Raqm) in editor, PDF/EPUB/DOCX exports, and comic lettering.
- **Simple words** in every report to the owner. Ask before anything that costs money, needs a card, exposes a public endpoint, or deletes data.
