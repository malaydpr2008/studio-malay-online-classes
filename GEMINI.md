# Story Studio (`studio.malayonlineclasses.in`) — Agent Guide (Gemini / Antigravity)

Self-hosted, private studio for whole story **universes**: novels, novellas, short stories and anthologies with a deep Story Bible (built-in + custom kinds), media galleries and maps, a timeline that tracks where everyone is and what they know (world state + continuity engine), a two-way offline Project Folder, and later automatic comics from stories (then films). Repo `malaydpr2008/studio-malay-online-classes`, developed on the home Ubuntu 26.04 server alongside `home-cloud` and `malay-online-classes`.

The constitution `.specify/memory/constitution.md` (v1.4.0) wins over everything else. Keep `GEMINI.md` (strictly under 24 KB) and `CLAUDE.md` in sync.

## Implementing anything? Start here
1. `docs/guides/00-start-here.md` — authority order, how to start a slice, what never to do, when to stop and ask.
2. `bash scripts/slice-brief.sh NNN` — the slice brief **and its Read-first list** (the complete context pack). Read only those docs.
3. `docs/guides/01-glossary.md` and your layer's playbook (`02-backend-playbook.md` / `03-frontend-playbook.md`), plus `04-testing-and-golden-universe.md`.
Specs cite docs as `path §section`. Never build anything marked **Reserved**.

## Stack
- **Frontend (`apps/web`):** Next.js 16 (App Router, TS strict), Tailwind v4 tokens (Light/Sepia/Dark, WCAG 2.2 AA), shadcn/ui primitives on Radix restyled to our tokens (ADR-0014; no `next-themes`, no other component library), TipTap/ProseMirror, TanStack Query, SVG canvases (timeline, maps, comic pages). English UI; full Unicode + Devanagari content.
- **Backend (`apps/api`):** Python 3.13, Django 5.2 + DRF + `drf-spectacular` + `django-allauth` headless (Email, Google OAuth, TOTP; `ALLOW_SIGNUPS=false`) + Celery/Redis. Apps: `core`, `accounts`, `projects`, `manuscript`, `world`, `media_lib`, `timeline`, `knowledge`, `portability`, `comics` (+ reserved `screenplay`).
- **Client (`packages/api-client`):** generated from OpenAPI (`just gen-client`, `openapi-typescript` + `openapi-fetch`). Never hand-edit.
- **Data & storage:** host PostgreSQL 17 (`studio_db`, role `studio_user`); private media on `/srv/hdd/media/studio-malay-online-classes/` served only via Django auth + Caddy `X-Accel-Redirect`. Images + documents only.
- **Hosting:** Docker Compose stack `studio-prod` (≤ 1.5 GiB steady-state) in `home-cloud`'s `apps` VM, behind the existing Cloudflare Tunnel.

## Current status (2026-12-05)
- **Planning:** complete and implementer-ready — docs `00`–`15`, `docs/domain/00`–`10`, `docs/guides/00`–`04`, ADRs `0001`–`0014`, constitution v1.4.0, 7-agent team.
- **Order:** novel first (`000`–`013`), comics (`014`–`016`), film (`017`–`019`, deferred), AI node on a second PC (`020`, deferred), video/audio (`021`, blocked until static IP without Cloudflare).
- **Slice 000 ✅ (2026-11-22):** dev stack in the dev VM (`just dev-up`), `just gate` (13 steps, ~2.5 min warm), PR workflow (since 2026-12-03 on GitHub-hosted runners; the repo is public), `hc-gate` checks Story Studio too (`home-cloud` R24, D21). Dev VM rules: see `docs/09-ops.md` §3.A.
- **Slice 001 ✅ (2026-12-05):** sign-in with required TOTP (allauth headless), universes (create, open, settings, archive, Trash 30 days + nightly purge), `/me` preferences, roles table, route sweep, BackgroundJob + Trash registry building blocks, golden "Aryavarta". Gate ~12 min (e2e ~10 min). Known issue: fonts not self-hosted (follow-up, Slice 003). Go-live items in `docs/09-ops.md`. Details: `specs/001-accounts-universe-workspace/validation.md`.
- **Next slice:** `002` — Works & Manuscript Structure. Start with `/slice-kickoff 002`. Its PR may merge only after GitHub's `gate (just gate)` check passes (required on `main`).
- **Owner to confirm at Slice 011 kickoff:** Offline Project Folder layout (DRAFT v0 in `docs/14-offline-project-folder.md` §3).

## Read before touching
| Area | Doc |
|---|---|
| Rules, authority order, forbidden patterns | `.specify/memory/constitution.md`, `docs/guides/00-start-here.md` |
| Words and their meaning | `docs/guides/01-glossary.md` |
| Vision, scope, personas | `docs/00-vision.md` |
| Architecture, apps, RAM budget | `docs/01-architecture.md` |
| Exact models, fields, algorithms | `docs/03-domain-model.md` (index) → `docs/domain/00`–`10` |
| API URLs, errors, permissions, endpoint list | `docs/13-api.md` |
| Novel writing (works, outliner, editor) | `docs/02-novel-writing-and-outliner.md` |
| Story Bible & galleries | `docs/04-story-bible-and-galleries.md` |
| Universe scale, facts over time, world state, knowledge, threads, maps | `docs/12-universe-and-world.md` |
| Timeline & continuity | `docs/05-timeline-and-continuity-engine.md` |
| Comics (014–016) | `docs/06-comic-creator.md` |
| UI routes, shell, wireframes, a11y | `docs/07-ui-and-information-architecture.md` |
| Slices, Read-first lists, acceptance | `docs/08-slice-roadmap.md` (`bash scripts/slice-brief.sh NNN`) |
| Ops, `home-cloud`, local CI | `docs/09-ops.md`, `/home/malay-dixit/AI_Lab/home-cloud/docs/07-coordination.md` |
| Agent team & delegation | `docs/10-agent-team.md` |
| Film (reserved) | `docs/domain/10-film-reserved.md` first, then `docs/11-film-and-screenplay.md` |
| Offline Project Folder & hardcopies | `docs/14-offline-project-folder.md` |
| Media scope & AI policy | `docs/15-media-and-ai-policy.md` |
| Tests & golden universe "Aryavarta" | `docs/guides/04-testing-and-golden-universe.md` |
| Decisions | `docs/adr/` (`0001`–`0014`) |
| Measured results / known issues | `specs/*/validation.md` |

## Agent Team Delegation (`.agents/plugins/novel-team/`)
| Specialist | Mode | Owns / When to Invoke |
|---|---|---|
| `story-domain-expert` | Read-only | Novel/comic craft review on `002`–`011`, `014`–`016` |
| `film-domain-expert` | Read-only | Screenplay, breakdown, stripboard, storyboard review on `017`–`019` only |
| `ux-architect` | Read-only | UI/UX specs at kickoff; pass/fail visual/a11y audit before wrap-up |
| `backend-engineer` | Read/Write | `apps/api/**`, `packages/api-client/schema.yml` |
| `frontend-engineer` | Read/Write | `apps/web/**`, regenerated `packages/api-client/**` |
| `ops-gate-engineer` | Read/Write | `infra/**`, `scripts/**`, `justfile`, coordinated `home-cloud` infra |
| `qa-security-reviewer` | Read-only | Adversarial audit (Constitution I–X, permissions, hostile imports) `APPROVE`/`BLOCK` before every `hc-gate` run |

*(Reuse built-in `browser` for live visual checks and `research` for broad lookups. Default to `invoke_subagent`; use `/teamwork` with `workspace:"share"` on heavy parallel slices.)*

## Workflow & Skills (automatic, don't wait to be asked)
1. One slice at a time with **GitHub Spec Kit**: specs in `specs/NNN-name/`, branch `NNN-name`. Specs list their source docs (`path §section`). PR to `main`; merge only after `just gate` passes.
2. Skills in `.agents/skills/` (mirrored in `.claude/skills/`):
   - `/slice-kickoff NNN`: `specify → clarify → plan → checklist → tasks → analyze`, wait for approval, then implement story by story.
   - `/slice-wrapup`: `converge` → gate (`just gate` in the dev VM, then the PR's GitHub check) → `validation.md` → docs → PR → merge.
   - `/speckit-constitution`, `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-checklist`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-implement`, `/speckit-converge`.

## Core Guardrails
- **API-first:** domain rules (permissions, time math, world state, continuity, exports, imports, comic extraction/layout/lettering) live in Django services, never in React.
- **One source of truth:** lifecycle, item holders, scene cast, story time are never stored twice (`docs/03-domain-model.md`, last table). Real FKs only; no generic string links.
- **No video/audio, no AI on this server** (ADR-0011). AI only on a second PC the owner approves; paid AI only with the owner's yes.
- **CI (`home-cloud` D21, 2026-12-03):** the repo is public; `.github/workflows/ci.yml` runs `just gate` on GitHub-hosted runners (free for public repos) on every PR and every push to `main`, and `main` requires that check. The go-live check is the server's `hc-gate` reading the push run on `main` (no token, no VM); `ci-base` is gone. The workflow never gets secrets.
- **Keep the Ubuntu host clean:** dev toolchains run in the memory-limited dev VM (`home-cloud` S22), never on the production host. **One dev VM for all projects** (owner, 2026-12-03), kept only while development needs it; otherwise it is removed.
- **Privacy & security:** everything private behind `ProjectMember` scoping (non-members get 404); no public media URLs; imported files are hostile input; never commit `.env` files or secrets.
- **Unicode / Devanagari:** verify shaping (Noto + HarfBuzz/Pango/Raqm) in editor, exports, and comic lettering.
- **Simple words** in every report to the owner. Ask before anything that costs money, needs a card, exposes a public endpoint, or deletes data.
