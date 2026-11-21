# Feature Specification: Foundation & Local CI Gate

**Feature Branch**: `000-foundation`

**Created**: 2026-11-22

**Status**: Draft

**Input**: User description: "Slice 000 — Foundation & Local CI Gate: a working monorepo skeleton, dev VM workflow, and `just gate` as the PR check on `dev-pc` and the go-live check in `hc-gate`, before any feature code." (`bash scripts/slice-brief.sh 000`)

## Source Documents *(mandatory — Story Studio Constitution X)*

| Document | Sections implemented in this slice |
|---|---|
| `docs/08-slice-roadmap.md` | §000 (goal, scope, out, acceptance) |
| `.specify/memory/constitution.md` | VII (lean, self-hosted), VIII (local gate is law), IX (boring tech), X (docs are the contract) |
| `docs/01-architecture.md` | Monorepo Layout; Key Decisions §2 (private media route shape, reserved), §5 (RAM budget) |
| `docs/09-ops.md` | §3 (dev VM, `just gate` steps, `hc-gate`, PR checks on `dev-pc`), §5 (no video, no AI, upload limits) |
| `docs/adr/0001-nextjs-django-drf-stack.md` | Decision |
| `docs/adr/0002-shared-apps-vm-and-host-postgres.md` | Decision (production placement; informs CI parity) |
| `docs/adr/0003-local-hc-gate-ci-zero-github-minutes.md` | Decision + Amendment (D20) |
| `docs/domain/00-conventions.md` | §1 (Django apps, only `core` in this slice), §2 (app file layout), §11 (`pg_trgm`, `unaccent`) |
| `docs/guides/02-backend-playbook.md` | §1 (tooling), §6 (fixed command names) |
| `docs/guides/03-frontend-playbook.md` | §1 (tooling), §2 (folder layout), §10 (commands) |
| `/home/malay-dixit/AI_Lab/home-cloud/docs/07-coordination.md` | Rules 1–12; Contract (CI two kinds, First PC, PostgreSQL, Health checks); R23; S22 log |

## Clarifications

### Session 2026-11-22
- Q: When may Slice 000 merge, given the runner registration (owner) and the `hc-gate` extension are outside this repo? → A: Merge when `just gate` passes and refuses a failing test inside the dev VM, with the PR workflow written. Follow-ups: the `dev-pc` runner must check a real PR before **Slice 001 merges**; `hc-gate` must pass a real Story Studio `main` commit before **Slice 012 goes live**. Both tracked in `validation.md`.
- Q: Who extends `hc-gate`? → A: **The owner authorised this (app) agent to do it** in a separate `home-cloud` PR, logged in `home-cloud/docs/07-coordination.md` (Rule 9) with a new request row marked Done, instead of waiting for the server agent. The change must keep the main site's gate behaviour identical.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Developer starts the dev stack in the dev VM (Priority: P1)

The owner (or an implementing agent) starts the memory-limited dev VM, brings up the Story Studio dev stack inside it with one command, and opens the API health page and the web health page from the server's browser. Nothing is installed on the server host itself.

**Why this priority**: Every later slice is developed this way; without it no code can be written or tried.

**Independent Test**: On a fresh clone, `sudo hc-dev start` then `sudo hc-dev exec studio-malay-online-classes -- just dev-up` brings the stack up; both health URLs answer from the server's browser.

**Acceptance Scenarios**:

1. **Given** the dev VM is running and the repo is freshly cloned, **When** the developer runs `just dev-up` inside the VM, **Then** the stack (web, api, worker, Postgres 17, Redis, Mailpit, Caddy) becomes healthy and the command prints the URLs. *(Source: `docs/09-ops.md` §3.A)*
2. **Given** the stack is up, **When** the developer opens `/api/v1/health/`, **Then** it answers `200` with `{"status": "ok"}` and per-check results for the database and Redis. *(Source: `home-cloud` Contract "Health checks")*
3. **Given** the stack is up, **When** the developer opens `/healthz`, **Then** the web app answers `200`. *(Source: same)*
4. **Given** the database is stopped, **When** `/api/v1/health/` is called, **Then** it answers `503` with the failing check named. *(Source: `docs/09-ops.md` §4 monitoring relies on it)*
5. **Given** the developer edits a Python or TypeScript file on the host, **When** they reload, **Then** the change is visible without restarting the stack (polling watchers). *(Source: `home-cloud/infra/dev/README.md` "dev servers must poll")*

---

### User Story 2 - One command checks a commit: `just gate` (Priority: P1)

Running `just gate` on any machine with only Docker, git and `just` tests the committed `HEAD` in a clean copy: lint, types, migration check, API tests, OpenAPI validation, client freshness, web lint/format/types/unit tests (incl. contrast), production build, and browser end-to-end smoke tests against a production-like stack. It prints one summary table, keeps per-step logs, and exits non-zero if anything fails.

**Why this priority**: Constitution VIII — the gate is the only CI definition; every later PR depends on it.

**Independent Test**: Run `just gate` on a clean commit → `GATE <sha> PASS`. Commit a deliberately failing test on a throwaway branch → `GATE <sha> FAIL` naming the failing step, exit code 1.

**Acceptance Scenarios**:

1. **Given** a clean commit, **When** `just gate` runs, **Then** every step passes and the summary shows each step with PASS and its duration. *(Source: `docs/09-ops.md` §3.B)*
2. **Given** a commit with one failing API test, **When** `just gate` runs, **Then** the `api-tests` step is FAIL, the other steps still run, the log path is printed, and the exit code is 1. *(Source: `docs/08-slice-roadmap.md` §000 Acceptance)*
3. **Given** uncommitted changes in the working folder, **When** `just gate` runs, **Then** they are not tested (only `HEAD` is) and the output says which commit was tested. *(Source: ADR-0003)*
4. **Given** a gate run ends (pass, fail, or interrupted), **When** it exits, **Then** every container, volume and network it started is removed. *(Source: `docs/09-ops.md` §3.B "throwaway")*
5. **Given** the main site's gate runs on the same machine, **When** Story Studio's gate runs, **Then** neither collides (different Compose project names and ports). *(Source: R23; first PC runs both repos' PR checks)*

---

### User Story 3 - Every PR is checked on the first PC with zero billed minutes (Priority: P2)

Opening or updating a pull request runs one GitHub Actions job on the self-hosted runner `dev-pc` (the first PC) that runs `just gate`. GitHub shows the result on the PR. No GitHub-hosted runner is ever used.

**Why this priority**: Gives fast feedback on PRs without spending money; needed before merging Slice 001.

**Independent Test**: Open a PR → a `gate` check appears, runs on `dev-pc`, and reports pass/fail; the workflow file contains no GitHub-hosted runner label.

**Acceptance Scenarios**:

1. **Given** a runner registered for this repo on the first PC, **When** a PR is opened or updated, **Then** the `CI / gate` check runs `just gate` there and reports the result. *(Source: ADR-0003 Amendment)*
2. **Given** the first PC is off, **When** a PR is opened, **Then** the check waits in the queue (it never falls back to a GitHub-hosted runner). *(Source: Constitution VIII, 0 billed minutes)*
3. **Given** the workflow runs, **When** it executes, **Then** it uses no repository secrets and has read-only repository permissions. *(Source: `home-cloud` D16 — the first PC holds no secrets)*

---

### User Story 4 - The server's go-live gate tests Story Studio's `main` (Priority: P2)

Each new commit on Story Studio's `main` is tested by the server's `hc-gate` in a throwaway `ci-base` VM, sharing the single-run lock with the main site, and the result is recorded. This is the only check that may ever decide a deploy.

**Why this priority**: Required before anything goes live (Slice 012). Built in this slice as a separate `home-cloud` PR (owner's decision, see Clarifications).

**Independent Test**: After the `home-cloud` change is merged and applied, push a commit to `main` → `sudo hc-gate status` (or its log) shows a Story Studio run for that commit with PASS; a commit with a failing test shows FAIL.

**Acceptance Scenarios**:

1. **Given** `hc-gate` has been extended for this repo (separate `home-cloud` PR, owner-authorised; logged in `home-cloud/docs/07-coordination.md`), **When** a new commit lands on `main`, **Then** `hc-gate` runs `just gate` for it in a fresh VM, under the shared lock, and records PASS/FAIL. *(Source: ADR-0003, `docs/09-ops.md` §3.B)*
2. **Given** both repos get new `main` commits at the same time, **When** the gate runs, **Then** runs happen one at a time (shared lock) and neither repo's result is lost. *(Source: same)*

---

### User Story 5 - API contract → typed client, never stale (Priority: P2)

The API's OpenAPI schema is exported to `packages/api-client/schema.yml`, and a typed TypeScript client is generated from it. The gate fails if the committed schema or client differs from what the code generates.

**Why this priority**: Constitution I — the frontend only talks to the API through the generated client; staleness must be impossible from Slice 001 on.

**Independent Test**: Change a serializer without regenerating → `client-fresh` step FAIL; run `just schema && just gen-client`, commit → PASS.

**Acceptance Scenarios**:

1. **Given** the API code, **When** `just schema` runs, **Then** `packages/api-client/schema.yml` is written and validates with zero warnings. *(Source: `docs/guides/02-backend-playbook.md` §6)*
2. **Given** a fresh schema, **When** `just gen-client` runs, **Then** the typed client is regenerated and `GET /api/v1/health/` is callable from TypeScript with typed responses. *(Source: `docs/guides/03-frontend-playbook.md` §1, §3)*
3. **Given** a stale committed client, **When** the gate runs, **Then** `client-fresh` fails and names the drifted files. *(Source: `docs/09-ops.md` §3.B step 5)*

---

### User Story 6 - Theme tokens that are readable in all three themes (Priority: P3)

The web app ships Light, Warm Sepia and Dark design tokens. A unit test checks every text/background token pair meets WCAG 2.2 AA contrast in all three themes.

**Why this priority**: Every later screen uses these tokens; a contrast bug would spread everywhere.

**Independent Test**: Change a token to a low-contrast colour → `web-unit` fails naming the pair and theme.

**Acceptance Scenarios**:

1. **Given** the token file, **When** unit tests run, **Then** each listed pair (normal text ≥ 4.5:1, large text/UI ≥ 3:1) passes in all three themes. *(Source: `docs/07-ui-and-information-architecture.md` §5)*
2. **Given** a component, **When** it needs a colour, **Then** it uses a token; a lint/test rule refuses raw hex colours in `apps/web/src` outside the token file. *(Source: same)*

### Edge Cases

- Gate started with Docker missing or the compose plugin missing → exit code 2 with a plain message (setup error, not a test failure).
- Toolbox image build fails (network down) → exit 2, log path printed; nothing left running.
- A step hangs (e.g. E2E) → the step has a timeout and is reported FAIL; cleanup still runs.
- Gate interrupted with Ctrl+C → cleanup still removes containers/volumes.
- Dev VM low on memory → the documented answer is `sudo hc-dev stop`; the dev stack's containers have memory limits so it cannot starve the site.
- Two gates on one machine (main site + Studio on `dev-pc`) → no port or project-name collision (US2 scenario 5).
- `/api/v1/health/` must not leak versions of internal services or secrets; it reports only `ok`/`error` per check and the app version string.
- Lockfiles missing or out of date → install step fails with `--frozen` (no silent dependency changes).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The repo MUST have the monorepo layout `apps/web`, `apps/api`, `packages/api-client`, `infra/docker`, `scripts`, managed with pnpm (Node) and uv (Python), pinned versions recorded in lockfiles. *(Source: `docs/01-architecture.md` Monorepo Layout; ADR-0001)*
- **FR-002**: `apps/api` MUST be a Django 5.2 + DRF + drf-spectacular + Celery project with settings `base`, `dev`, `ci`, `prod`, a `core` app following the per-app file layout, and no other domain apps. *(Source: `docs/domain/00-conventions.md` §1–§2; brief Out)*
- **FR-003**: The first `core` migration MUST enable the PostgreSQL extensions `pg_trgm` and `unaccent`. *(Source: `docs/domain/00-conventions.md` §11)*
- **FR-004**: `GET /api/v1/health/` MUST return `200 {"status":"ok","checks":{"database":"ok","redis":"ok"},"version":"<app version>"}` when healthy and `503` with the failing check marked `error` otherwise; it MUST need no login and be documented in the OpenAPI schema. *(Source: `home-cloud` Contract "Health checks")*
- **FR-005**: `apps/web` MUST be a Next.js 16 App Router app (TypeScript strict, Tailwind v4) with `/healthz` returning `200`, the folder layout of the frontend playbook, and a home page placeholder that uses the tokens. *(Source: `docs/guides/03-frontend-playbook.md` §1–§2)*
- **FR-006**: The web app MUST define Light/Sepia/Dark tokens in `apps/web/src/styles/tokens.css` and a unit test MUST enforce WCAG 2.2 AA contrast for the listed pairs in all three themes. *(Source: `docs/07-ui-and-information-architecture.md` §5)*
- **FR-007**: `packages/api-client` MUST hold the exported OpenAPI schema and a client generated with `openapi-typescript` + `openapi-fetch`; generated files are never hand-edited. *(Source: `docs/guides/03-frontend-playbook.md` §1; Constitution I)*
- **FR-008**: The `justfile` MUST provide at least these recipes with these exact names: `dev-up`, `dev-down`, `dev-restart`, `logs`, `migrate`, `api-test`, `api-lint`, `migrations-check`, `schema`, `gen-client`, `web-test`, `web-e2e`, `seed-golden`, `gate`. `seed-golden` may print "nothing to seed until Slice 001" in this slice. *(Source: `docs/08-slice-roadmap.md` §000 Scope; `docs/guides/02-backend-playbook.md` §6)*
- **FR-009**: `infra/docker` MUST contain `compose.dev.yml` (hot reload, local Postgres 17, Redis, Mailpit, memory limits), `compose.ci.yml` (production-like stack using `Caddyfile.prod`), `Caddyfile.dev`, `Caddyfile.prod`, and a pinned gate toolbox image definition. *(Source: `docs/09-ops.md` §3)*
- **FR-010**: `Caddyfile.prod` MUST send a strict Content-Security-Policy (no `unsafe-eval`), `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and limit request bodies to 50 MB; it MUST route `/api/*`, `/_allauth/*`, `/admin/*` to the API and everything else to the web app, and reserve an internal-only `/internal-media/*` route. *(Source: `docs/01-architecture.md` diagram; `docs/09-ops.md` §5)*
- **FR-011**: `just gate` MUST: test only the committed `HEAD` in a clean clone; build the toolbox; start throwaway Postgres + Redis; run every step listed in `docs/09-ops.md` §3.B (lint, types, migrations check, API tests, schema validation, client freshness, web lint/format/types/unit, build, E2E on `compose.ci.yml`); print a summary table; keep logs per step; exit 0/1/2 (pass / a step failed / setup error); and always clean up. *(Source: `docs/09-ops.md` §3.B; ADR-0003)*
- **FR-012**: The gate MUST use Compose project names and host ports that differ from the main site's gate, so both can run on the same machine. *(Source: R23)*
- **FR-013**: `.github/workflows/ci.yml` MUST define one job that runs `just gate` on runner labels `[self-hosted, linux, x64, dev-pc]`, triggered by pull requests (and `main` pushes), with `permissions: contents: read`, no secrets, and a timeout. *(Source: ADR-0003 Amendment)*
- **FR-014**: The E2E step MUST include at least: the home page renders in each theme and passes an `axe` check; `/healthz` and `/api/v1/health/` answer through Caddy with the security headers present. *(Source: `docs/07-ui-and-information-architecture.md` §8; FR-010)*
- **FR-015**: `hc-gate` MUST be extended to test Story Studio's new `main` commits (config-driven repo list; one shared lock; same `ci-base` image, `br-ci` firewall, memory wait and priority; per-repo state, logs and results; the main site's behaviour and deploy trigger unchanged; Story Studio results never trigger a deploy until Slice 012). Delivered as a separate, owner-authorised `home-cloud` PR, logged in `home-cloud/docs/07-coordination.md` with an R-row (Done) and a Log row, and R23's Studio part acknowledged. *(Source: ADR-0003; `home-cloud` Rules 5, 9, 11; Clarifications)*
- **FR-016**: Development commands MUST run inside the dev VM (`sudo hc-dev exec studio-malay-online-classes -- …`); nothing is installed on the server host. `docs/09-ops.md` and a `README.md` MUST describe the daily workflow. *(Source: Constitution VII; `docs/09-ops.md` §3.A)*
- **FR-017**: The dev stack's containers MUST have memory limits so the whole dev stack stays under 3 GiB inside the 8 GiB dev VM. *(Source: `home-cloud` S22 memory guards; Constitution VII)*

### Key Entities

No domain data in this slice. The only persisted artefact is the empty database with the two extensions enabled.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From a fresh clone, the dev stack is healthy inside the dev VM in under 10 minutes on first build and under 2 minutes on later starts.
- **SC-002**: `just gate` on a clean commit ends `PASS`; with one deliberately failing test it ends `FAIL` with exit code 1 — proven in the dev VM (merge condition), on `dev-pc` (before Slice 001 merges) and in `hc-gate` (before Slice 012).
- **SC-003**: 0 billed GitHub Actions minutes: the workflow references only the self-hosted `dev-pc` labels.
- **SC-004**: After a gate run (pass, fail, or Ctrl+C), `docker ps -a`, `docker volume ls` and `docker network ls` show nothing left from that run.
- **SC-005**: The dev stack uses less than 3 GiB of memory at idle inside the dev VM (measured with `docker stats`).
- **SC-006**: Changing an API response without regenerating the client makes the gate fail at `client-fresh` 100% of the time.
- **SC-007**: All token pairs pass AA contrast in Light, Sepia and Dark.

## Assumptions

- The dev VM from `home-cloud` S22 exists (`sudo hc-dev …`), with rootless Docker, Node 24.18.0, pnpm 12.16.1, uv 0.11.33 and `just` — measured on 2026-11-21. Versions in this repo match those.
- Tool versions mirror `malay-online-classes` where they overlap (Next.js 16.4.x, React 19, Django 5.2, Python 3.13, Postgres 17, Redis 7, Playwright same major).
- Registering the GitHub runner for this repo on the first PC is the **owner's** task at that PC's keyboard (R23); the workflow is written in this slice.
- Production compose (`compose.prod.yml`), `.env.prod.example` and deploy scripts belong to Slice 012; `Caddyfile.prod` is written now because `compose.ci.yml` must be production-like.
- `seed-golden` becomes real in Slice 001.

## Open Questions & Doc Issues *(Story Studio)*

- **Doc issue 1:** Constitution "Development Workflow & Quality Gates" item 3 still says a PR must pass `hc-gate` before merging, but after D20 `hc-gate` tests only `main` commits after the merge, and PRs are checked on `dev-pc`. Fix the wording in this slice (constitution 1.3.1, PATCH). 
- **Doc issue 2:** `docs/09-ops.md` §3.B: keep "extended in Slice 000" but note it is a `home-cloud` PR authorised by the owner, and describe the per-repo config once built.
- **Q1, Q2:** resolved, see Clarifications.
