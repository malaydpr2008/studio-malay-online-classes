# Implementation Plan: Foundation & Local CI Gate

**Branch**: `000-foundation` | **Date**: 2026-11-22 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/000-foundation/spec.md`

## Summary

Build the empty-but-working monorepo (Django API with `core` + health, Next.js web with tokens + `/healthz`, generated API client), the dev stack that runs inside the S22 dev VM, and `just gate`, the single CI definition. Run it on PRs through a one-job GitHub workflow on the first PC's runner `dev-pc`, and teach the server's `hc-gate` (separate `home-cloud` PR, owner-authorised) to test Story Studio's `main` commits. Mirror `malay-online-classes` wherever the two overlap, but with Story-Studio-specific names and ports so both gates can share a machine.

## Technical Context

**Language/Version**: Python 3.13 (uv 0.11.33); TypeScript 5.9 on Node 24.18.0 (pnpm 12.16.1)
**Primary Dependencies**: Django ~5.2, djangorestframework ~3.16, drf-spectacular ≥0.28, django-environ ≥0.12, celery[redis] ~5.5, django-redis ≥5.4, psycopg[binary] ~3.2, regex; Next.js ^16.4.3, React ^19.3.1, Tailwind ^4.3.3, @tanstack/react-query ^5, openapi-fetch ^0.17, openapi-typescript ^7.13
**Storage**: PostgreSQL 17 (`postgres:17-alpine` in dev/CI; host PostgreSQL in production per ADR-0002) with `pg_trgm`, `unaccent`; Redis 7
**Testing**: pytest + pytest-django; Vitest + Testing Library; Playwright + @axe-core/playwright
**Target Platform**: Linux containers (dev VM: rootless Docker; `dev-pc`: WSL Docker; `hc-gate`: `ci-base` Incus VM)
**Project Type**: Web application (monorepo: `apps/api`, `apps/web`, `packages/api-client`)
**Performance Goals**: dev stack healthy < 2 min on warm start; gate on a warm cache < 20 min in the dev VM
**Constraints**: nothing installed on the server host (Constitution VII); dev stack < 3 GiB idle; 0 billed GitHub minutes; first PC holds no secrets (D16)
**Scale/Scope**: 1 health endpoint, 2 web routes, ~15 just recipes, ~13 gate steps, 1 workflow, 1 `home-cloud` change

## Constitution Check

| Principle | Check | Status |
|---|---|---|
| I API-first | Health endpoint in OpenAPI; web calls it only through the generated client (smoke page) | ✅ |
| II Vertical slices | Spec Kit flow; `validation.md` at wrap-up | ✅ |
| III Test-first | Health tests (ok, db down, redis down), contrast tests, gate failure proof | ✅ |
| IV Text-first | n/a (no editor yet) | ✅ n/a |
| V Unicode | Toolbox installs `libraqm0` + Noto fonts now so later PDF/lettering tests can require them (`REQUIRE_RAQM=true` step added in 011/015) | ✅ |
| VI Private & secure | Strict CSP + headers in `Caddyfile.prod`; `/internal-media/` internal only; workflow read-only, no secrets; separate read-only deploy key for `hc-gate` | ✅ |
| VII Lean & self-hosted | Dev stack memory limits (< 3 GiB); no host toolchains; no video, no AI services | ✅ |
| VIII Local gate is law | `just gate` single definition; `dev-pc` PR job; `hc-gate` for `main` | ✅ |
| IX Boring tech | Same tools as sibling; no new frameworks | ✅ |
| X Docs are the contract | Spec cites sources; doc issues fixed in this slice (constitution 1.3.1 wording, `docs/09` §3.B) | ✅ |

## Data Model *(Story Studio: copy exact fields from `docs/domain/*`)*

No models. One migration:

| Model | Field | Type | Rules | Source |
|---|---|---|---|---|
| — (`core` migration `0001_extensions`) | — | `TrigramExtension()`, `UnaccentExtension()` from `django.contrib.postgres.operations` | Reversible | `docs/domain/00-conventions.md §11` |

## Endpoints Owned by This Slice *(from `docs/13-api.md` §7)*

| Method & path | operation_id | Permission resource | Source |
|---|---|---|---|
| `GET /api/v1/health/` | `health_retrieve` | public (no auth) | `docs/13-api.md §7.1`; `home-cloud` Contract "Health checks" |
| `GET /api/schema/` (dev/ci only, not prod) | `schema_retrieve` | public in dev | `docs/guides/02-backend-playbook.md §6` |
| Web `GET /healthz` | — | public | Contract "Health checks" |

Contract details: [contracts/health.openapi.yaml](contracts/health.openapi.yaml), [contracts/just-recipes.md](contracts/just-recipes.md), [contracts/env.md](contracts/env.md), [contracts/hc-gate-repos.md](contracts/hc-gate-repos.md).

## New Dependencies

| Package | Layer | Why | Pre-approved? |
|---|---|---|---|
| Base API set (Django, DRF, drf-spectacular, django-environ, django-redis, celery[redis], psycopg[binary], gunicorn, regex) | API | Foundation (`django-filter` and `django-allauth` wait for Slice 001) | Yes (`docs/guides/02` §1) |
| pytest, pytest-django, factory-boy, ruff, mypy, django-stubs, djangorestframework-stubs, watchfiles | API dev | Tests, lint, types, polling reload | Yes (`02` §1) |
| next, react, react-dom, tailwindcss, @tailwindcss/postcss, @tanstack/react-query, lucide-react, openapi-fetch | Web | Foundation | Yes (`03` §1) |
| typescript, eslint, eslint-config-next, eslint-plugin-jsx-a11y, prettier, prettier-plugin-tailwindcss, vitest, @vitejs/plugin-react, jsdom, @testing-library/react, @testing-library/jest-dom, @playwright/test, @axe-core/playwright | Web dev | Lint, tests, E2E | Yes (`03` §1) |
| openapi-typescript | api-client dev | Codegen | Yes (`03` §1) |

## Project Structure

### Documentation (this feature)

```text
specs/000-foundation/
├── spec.md  plan.md  research.md  quickstart.md  tasks.md  validation.md (wrap-up)
├── contracts/ health.openapi.yaml  just-recipes.md  env.md  hc-gate-repos.md
└── checklists/ requirements.md  ops-security.md
```

### Source Code (repository root)

```text
package.json  pnpm-workspace.yaml  pnpm-lock.yaml  .npmrc  .prettierrc.json  .prettierignore  .editorconfig
.gitignore  .dockerignore  justfile  README.md  .env.example
.github/workflows/ci.yml                     # one job: just gate on dev-pc
apps/api/
├── pyproject.toml  uv.lock  manage.py  Dockerfile  conftest.py
├── config/ __init__.py (celery app import)  celery.py  urls.py  wsgi.py  asgi.py  gunicorn.py
│   └── settings/ __init__.py  base.py  dev.py  ci.py  prod.py
└── core/ __init__.py apps.py models.py choices.py services.py selectors.py serializers.py views.py urls.py
    ├── health.py                            # check_database(), check_redis()
    ├── migrations/0001_extensions.py
    └── tests/ test_health.py  test_settings.py  test_extensions.py
apps/web/
├── package.json  tsconfig.json  next.config.ts  postcss.config.mjs  eslint.config.mjs
├── vitest.config.ts  playwright.config.ts  Dockerfile
├── src/app/ layout.tsx  page.tsx  globals.css  healthz/route.ts
├── src/components/ui/ ThemeSwitcher.tsx
├── src/lib/ api.ts  errors.ts
├── src/styles/ tokens.css  tokens.ts (pair list for the test)
├── tests/ tokens-contrast.test.ts  no-raw-hex.test.ts  api.test.ts
└── e2e/ smoke.spec.ts  headers.spec.ts
packages/api-client/
├── package.json  tsconfig.json  scripts/generate.mjs  schema.yml  src/schema.d.ts (generated)  src/index.ts
infra/docker/
├── compose.dev.yml  compose.ci.yml
├── caddy/ Caddyfile.dev  Caddyfile.prod
├── ci/ init-extensions.sql
└── gate/ Dockerfile
scripts/gate/ gate.sh  steps.sh
scripts/check-router.sh                      # caddy validate on both Caddyfiles
```

`home-cloud` (separate PR, owner-authorised): `infra/gate/bin/hc-gate`, `infra/gate/repos.json` (new), `infra/gate/apply.sh`, `infra/gate/README.md`, `docs/07-coordination.md` (R24 row + Log), `docs/06-slice-map.md` note if the server agent keeps one per change.

**Structure Decision**: Web-application monorepo as fixed by `docs/01-architecture.md`; only `core` exists in `apps/api` in this slice.

## Key Design Decisions (details in [research.md](research.md))

1. **Gate = sibling's proven design** (clone `HEAD` → pinned toolbox → throwaway Postgres/Redis → steps → summary → cleanup), with Story Studio names: Compose projects `studio-gate-svc`, `studio-gate-e2e`; image `studio-gate:<sha12>`; cache volumes `studio-gate-uv`, `studio-gate-pnpm`. Check containers join the stacks' Docker networks (research R2, changed during implementation); the clone lives on local disk (`~/.cache/studio-gate/work`).
2. **Gate steps** (in order): `router-config`, `api-lint`, `api-types`, `api-migrations`, `api-tests`, `api-schema`, `web-lint`, `web-format`, `web-types`, `web-unit`, `web-build`, `client-fresh`, `e2e`. No parity script (the workflow has one job that runs `just gate`, so they cannot drift).
3. **Toolbox** = sibling's Dockerfile minus ffmpeg/Chrome/search model; plus `libraqm0`, `fonts-noto-core` (Devanagari) for later slices; Playwright Chromium only.
4. **Workflow**: `on: pull_request` + `push: main` + `workflow_dispatch`; `runs-on: [self-hosted, linux, x64, dev-pc]`; `permissions: contents: read`; `concurrency` per ref; `timeout-minutes: 60`; steps: checkout → `just gate` with `GATE_HTTP_PORT` etc. defaults → upload nothing (logs stay on the runner).
5. **Health endpoint**: plain DRF `APIView`, `AllowAny`, no auth classes, `@extend_schema(operation_id="health_retrieve", tags=["core"])`; database check = `SELECT 1` with 2 s timeout; Redis check = `PING` with 2 s timeout; `version` from `APP_VERSION` env (default `dev`). Never includes exception text.
6. **Settings**: `django-environ`; `prod.py` refuses `DEBUG=True`, a short/default `SECRET_KEY`, missing `sslmode=require` in `DATABASE_URL`, and `ALLOWED_HOSTS` with `*` (tests prove each refusal). `ci.py` = prod-like but local DB without SSL.
7. **Web**: tokens as CSS custom properties per theme (`:root[data-theme=light|sepia|dark]`); `tokens.ts` lists the token values + the pairs to check; contrast test computes WCAG relative luminance. Theme switcher stores the choice in `localStorage` (UI preference only — allowed; auth never uses it). `/healthz` is a route handler returning `{status:"ok"}`.
8. **Generated client**: `openapi-typescript schema.yml -o src/schema.d.ts`; `src/index.ts` exports `createClient` wrapper types; web `lib/api.ts` builds one client with `credentials: "include"` and CSRF header hook (no-op until 001).
9. **Dev stack** in the dev VM: services `caddy`, `web` (next dev, polling `WATCHPACK_POLLING=true`), `api` (runserver with `watchfiles` polling), `worker` (celery, autoreload off), `postgres:17-alpine`, `redis:7-alpine`, `mailpit`; memory limits total ≈ 2.6 GiB; ports bound to `0.0.0.0` inside the VM (only reachable from the host; `br-dev` is internet-only).
10. **`hc-gate` multi-repo** (see [contracts/hc-gate-repos.md](contracts/hc-gate-repos.md)): a `repos.json` read by `hc-gate`; per-repo mirror, state file, deployable file and deploy key; `--repo` option (default `app`, so the main site's commands, timer and S11 deploy stay unchanged); `poll` tests the app first, then Studio, in one lock; run IDs and `gate.log` entries carry `repo`; Studio's deployable file is written but **nothing reads it** until Slice 012.

## Test Plan (proves every acceptance scenario)

| Spec item | Test |
|---|---|
| US1-1..3 | `quickstart.md` run in the dev VM; `curl` both health URLs; recorded in `validation.md` |
| US1-2, 4 | `core/tests/test_health.py`: ok → 200; DB down (patched cursor raises) → 503 `database: error`; Redis down → 503 `redis: error`; no exception text in body; no auth needed |
| US1-5 | Manual: edit `core/views.py` docstring + `page.tsx` text → visible after reload; recorded |
| US2-1, 2 | `just gate` on clean HEAD → PASS; throwaway commit adding `core/tests/test_gate_trial_must_fail.py` → FAIL, exit 1, other steps ran |
| US2-3 | Gate run with a dirty working tree prints the tested SHA and ignores the change |
| US2-4, SC-004 | After PASS, FAIL and Ctrl+C runs: `docker ps -a --filter name=studio-gate`, volumes, networks empty |
| US2-5 | Run Studio gate while sibling gate's ports are taken (`nc -l 15432`) → Studio unaffected |
| US3 | `qa-security-reviewer` reviews `ci.yml` (labels, permissions, no secrets, no `pull_request_target`); real PR run on `dev-pc` after the owner registers the runner (follow-up, before Slice 001 merges) |
| US4 | `home-cloud`: `sudo hc-gate run --repo studio --quick pass`, then `sudo hc-gate run --repo studio`, then `--trial-failing` → FAIL; main site `sudo hc-gate status` unchanged; follow-up real `main` commit before Slice 012 |
| US5 | Gate `client-fresh` step; manual drift test (edit serializer description without regenerating → FAIL) |
| US6 | `tests/tokens-contrast.test.ts` (each pair × 3 themes); `tests/no-raw-hex.test.ts` scans `src/**/*.{ts,tsx,css}` except `styles/tokens.css` |
| FR-010, FR-014 | `e2e/headers.spec.ts`: CSP without `unsafe-eval`, `nosniff`, `Referrer-Policy`; `/internal-media/x` → 404 from outside; `e2e/smoke.spec.ts`: home page in 3 themes + axe |
| FR-017, SC-005 | `docker stats --no-stream` in the dev VM after 5 min idle; recorded |

## Performance & Security Considerations

- Workflow: read-only token, no secrets, no `pull_request_target`; runner is on the untrusted first PC, so nothing it produces is used for deploys (D17).
- Gate toolbox runs as root inside a container only on throwaway clones; cleanup removes root-owned build output via a container (sibling lesson).
- `hc-gate`: Studio gets its **own** read-only deploy key (`/etc/home-cloud/gate-deploy-key-studio`), added via `gh repo deploy-key add --repo malaydpr2008/studio-malay-online-classes` (read-only by default); the VM still receives only a plain checkout.
- Health endpoint leaks no internals; `/api/schema/` disabled in `prod` settings.
- Memory: dev stack limits; gate keeps the S22 rule (waits for 8 GiB available).

## `home-cloud` Impact

Separate PR in `home-cloud` (owner-authorised; Clarifications): multi-repo `hc-gate`, new deploy key, `apply.sh` update, README, coordination log (new R24 row Done + Log row; R23 Studio part (2) acknowledged as "workflow written; runner registration is the owner's"). Main site's gate must behave exactly as before: same paths, state and deployable formats, deploy trigger, `last-error` alerting and `status` exit code (proven by comparing `sudo hc-gate status` before/after: only a new `repo` column in the results and a Studio block were added; nothing parses that output) and the website's poll result unchanged.

## Complexity Tracking

None. (The only extra moving part, multi-repo `hc-gate`, is required by ADR-0003.)
