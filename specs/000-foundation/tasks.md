# Tasks: Foundation & Local CI Gate

**Input**: `specs/000-foundation/` (spec.md, plan.md, research.md, contracts/, quickstart.md)
**Tests**: required (Constitution III) — written with or before the code they prove.
**Format**: `- [ ] T### [P?] [US?] Description (file paths) — Source: doc §`
**Where commands run**: every `just …`/`uv`/`pnpm` command runs in the dev VM: `sudo hc-dev exec studio-malay-online-classes -- <cmd>`. Git runs on the host.

## Phase 1: Setup (repo skeleton)

- [x] T001 Create root workspace files: `package.json` (`packageManager: pnpm@12.16.1`, `engines.node >=24`, prettier devDeps), `pnpm-workspace.yaml` (`apps/web`, `packages/*`), `.npmrc`, `.prettierrc.json`, `.prettierignore`, `.editorconfig` — Source: plan Technical Context; ADR-0001
- [x] T002 [P] Create `.gitignore` (node_modules, .next, .venv, __pycache__, .gate/, .env, playwright-report, test-results) and `.dockerignore`; `.env.example` from contracts/env.md — Source: contracts/env.md
- [x] T003 [P] Scaffold `apps/api/pyproject.toml` (deps + dev group + ruff/mypy/pytest config mirroring the sibling, `requires-python ">=3.13,<3.14"`) and run `uv lock` → `apps/api/uv.lock` — Source: plan New Dependencies; `docs/guides/02-backend-playbook.md §1`
- [x] T004 [P] Scaffold `apps/web/package.json`, `tsconfig.json` (strict), `next.config.ts` (`output: "standalone"`), `postcss.config.mjs`, `eslint.config.mjs` (next + jsx-a11y), `vitest.config.ts`, `playwright.config.ts`; `packages/api-client/package.json` (`@studio/api-client`), `tsconfig.json`, `scripts/generate.mjs`; run `pnpm install` → `pnpm-lock.yaml` — Source: `docs/guides/03-frontend-playbook.md §1–§2`

## Phase 2: Foundational (blocks every story)

- [x] T005 Django project `apps/api/config/` (`settings/{base,dev,ci,prod}.py` with django-environ, `urls.py` mounting `api/v1/`, `celery.py`, `wsgi.py`, `asgi.py`, `gunicorn.py`) and `manage.py` — Source: plan Decision 6; contracts/env.md
- [x] T006 `core` app with the per-app file layout (`models.py`, `choices.py`, `services.py`, `selectors.py`, `serializers.py`, `views.py`, `urls.py`, `admin.py`, `tests/`) — Source: `docs/domain/00-conventions.md §2`
- [x] T007 Migration `core/migrations/0001_extensions.py` with `TrigramExtension()` and `UnaccentExtension()`; test `core/tests/test_extensions.py` asserts both exist in `pg_extension` — Source: `docs/domain/00-conventions.md §11`
- [x] T008 [P] Test `core/tests/test_settings.py`: prod settings refuse DEBUG, weak key, no `sslmode=require`, `*` host, non-SMTP email (each a separate test) — Source: research R7; `docs/09-ops.md §5`
- [x] T009 Implement the refusals in `config/settings/prod.py` until T008 passes — Source: research R7
- [x] T010 [P] `apps/api/conftest.py` (`api_client` fixture, settings override helpers) — Source: `docs/guides/02-backend-playbook.md §5`
- [x] T011 [P] `infra/docker/ci/init-extensions.sql` (`CREATE EXTENSION IF NOT EXISTS pg_trgm; … unaccent;`) for CI/dev Postgres — Source: `docs/domain/00-conventions.md §11`
- [x] T012 `apps/api/Dockerfile` (multi-stage, uv 0.11, Python 3.13, non-root user, gunicorn) and `apps/web/Dockerfile` (multi-stage, standalone output, non-root) — Source: ADR-0001; Constitution VII

## Phase 3: US1 — Developer starts the dev stack in the dev VM (P1) 🎯 MVP

**Independent test**: quickstart §1 in the dev VM; both health URLs answer.

- [x] T013 [P] [US1] Tests `core/tests/test_health.py`: 200 ok; DB down → 503 `database:error`; Redis down → 503 `redis:error`; no auth needed; body never contains exception text; `version` from `APP_VERSION` — Source: spec US1-2/4, FR-004
- [x] T014 [US1] Implement `core/health.py` (`check_database`, `check_redis`, 2 s timeouts) and `HealthView` in `core/views.py` with `@extend_schema(operation_id="health_retrieve", tags=["core"])`, route `api/v1/health/` — Source: contracts/health.openapi.yaml
- [x] T015 [P] [US1] Web: `src/app/layout.tsx`, `page.tsx` (placeholder "Story Studio" page using tokens), `globals.css` (Tailwind v4 import + tokens), `src/app/healthz/route.ts` returning `{status:"ok"}` — Source: FR-005
- [x] T016 [US1] `infra/docker/compose.dev.yml` (project `studio-dev`; caddy :8180, web next dev with `WATCHPACK_POLLING=true`, api runserver + watchfiles polling, worker, postgres:17-alpine + init SQL, redis:7-alpine, mailpit :8125; memory limits ≤ 2.6 GiB total; healthchecks) and `infra/docker/caddy/Caddyfile.dev` — Source: plan Decision 9; FR-009, FR-017
- [x] T017 [US1] `justfile` with every recipe in contracts/just-recipes.md (dev ones call `docker compose -p studio-dev -f infra/docker/compose.dev.yml`) — Source: contracts/just-recipes.md; FR-008
- [x] T018 [US1] Bring the stack up in the dev VM, verify quickstart §1, hot reload (US1-5), `docker stats` idle memory; note numbers for validation.md — Source: SC-001, SC-005

## Phase 4: US6 — Theme tokens readable in all three themes (P3, but needed by US2's E2E)

**Independent test**: lower a token's contrast → `web-unit` fails naming pair + theme.

- [x] T019 [P] [US6] Tests `apps/web/tests/tokens-contrast.test.ts` (WCAG luminance; pairs from research R8; 3 themes) and `tests/no-raw-hex.test.ts` (no `#rgb/#rrggbb` in `src/**` except `styles/tokens.css`), plus a test that `tokens.ts` matches `tokens.css` — Source: FR-006; `docs/07 §5`
- [x] T020 [US6] `apps/web/src/styles/tokens.css` (Light, Warm Sepia, Dark blocks on `:root[data-theme=…]`, all tokens from `docs/07 §5`), `tokens.ts` mirror, `src/components/ui/ThemeSwitcher.tsx` (localStorage preference, `prefers-color-scheme` default) — Source: `docs/07 §5`

## Phase 5: US5 — API contract → typed client, never stale (P2)

**Independent test**: edit the health serializer description without regenerating → `client-fresh` FAIL.

- [x] T021 [US5] `just schema` writes `packages/api-client/schema.yml` via `spectacular --validate --fail-on-warn`; `/api/schema/` only in dev/ci settings — Source: FR-007; `docs/guides/02 §6`
- [x] T022 [US5] `packages/api-client/scripts/generate.mjs` (openapi-typescript → `src/schema.d.ts`), `src/index.ts` (typed `createClient` re-export + `paths` type), generated files committed — Source: `docs/guides/03 §1, §3`
- [x] T023 [P] [US5] `apps/web/src/lib/api.ts` (one openapi-fetch client, `credentials: "include"`, CSRF header middleware stub, `unwrap()`), `src/lib/errors.ts` (`ApiError` per `docs/13-api.md §5`); test `tests/api.test.ts` (unwrap success, error mapping) — Source: `docs/guides/03 §3`; `docs/13-api.md §5`
- [x] T024 [US5] Home page shows API status by calling `health_retrieve` through the client (server component, `API_INTERNAL_URL`) — Source: Constitution I

## Phase 6: US2 — One command checks a commit: `just gate` (P1)

**Independent test**: clean commit → PASS; trial failing test → FAIL exit 1; nothing left running.

- [x] T025 [US2] `infra/docker/caddy/Caddyfile.prod` (routes `/api/*`, `/_allauth/*`, `/admin/*` → api; `/internal-media/*` internal-only; rest → web; CSP without `unsafe-eval`, nosniff, Referrer-Policy `strict-origin-when-cross-origin`, Permissions-Policy, `request_body max_size 50MB`) — Source: FR-010
- [x] T026 [US2] `infra/docker/compose.ci.yml` (production-like: built images, gunicorn, `Caddyfile.prod`, postgres/redis/mailpit, port `${CI_HTTP_PORT:-8090}`), ~~`compose.gate.yml`~~ (dropped: the gate joins the stacks' networks, research R2) — Source: plan Decision 1; FR-009
- [x] T027 [P] [US2] `scripts/check-router.sh` (`caddy validate` on both Caddyfiles with the adapter) — Source: research R3
- [x] T028 [P] [US2] E2E `apps/web/e2e/smoke.spec.ts` (home in light/sepia/dark + axe, API status visible, `/healthz` 200) and `e2e/headers.spec.ts` (CSP no `unsafe-eval`, nosniff, Referrer-Policy; `/internal-media/x` 404; `/api/v1/health/` 200 via Caddy) — Source: FR-014
- [x] T029 [US2] `infra/docker/gate/Dockerfile` (research R4) — Source: research R4
- [x] T030 [US2] `scripts/gate/steps.sh` (13 steps, research R3) and `scripts/gate/gate.sh` (sibling flow with Studio names/ports, research R2; summary `GATE <sha> PASS|FAIL`; exit 0/1/2; trap cleanup) — Source: FR-011, FR-012
- [x] T031 [US2] Prove in the dev VM: clean HEAD PASS; trial branch with `apps/api/core/tests/test_gate_trial_must_fail.py` → FAIL exit 1 with other steps run; dirty tree ignored; Ctrl+C cleanup; port collision test; record timings — Source: US2-1..5, SC-002, SC-004

## Phase 7: US3 — PR checks on the first PC (P2)

- [x] T032 [US3] `.github/workflows/ci.yml` (research R5: one `gate` job, `[self-hosted, linux, x64, dev-pc]`, `permissions: contents: read`, concurrency, timeout 60, `just gate`) — Source: FR-013; ADR-0003 Amendment
- [x] T033 [US3] Owner instructions in quickstart §4 and README (runner registration) — Source: R23
- [ ] T034 [US3] **OWNER follow-up (before Slice 001 merges):** a real PR runs on `dev-pc`, PASS + one FAIL proof — recorded in validation.md

## Phase 8: US4 — `hc-gate` tests Story Studio's `main` (P2) — `home-cloud` PR

- [x] T035 [US4] In `home-cloud` (branch `s06-multi-repo-gate`): `infra/gate/repos.json`; refactor `infra/gate/bin/hc-gate` to per-repo config (contracts/hc-gate-repos.md), app paths/forms unchanged; `--repo` on `run`; `poll` loops repos; `status` per repo; `gate.log` `repo` field — Source: contracts/hc-gate-repos.md
- [x] T036 [US4] `infra/gate/apply.sh`: install `repos.json`; create `/etc/home-cloud/gate-deploy-key-studio` if missing (never overwrite); README "Gate key" section for Studio — Source: same
- [x] T037 [US4] Add the Studio public key as a **read-only** deploy key: `gh repo deploy-key add … --repo malaydpr2008/studio-malay-online-classes --title "home-cloud hc-gate (read-only)"` — Source: plan Security
- [ ] T038 [US4] *(partly done: applied, website unchanged, Studio fetched and tested; remaining: PASS on Slice 000's merge commit + `--trial-failing`)* Apply on the server (`sudo infra/gate/apply.sh`), prove: `hc-gate status` (app unchanged), `run --quick pass` (app), `run --repo studio` on Studio's `main` once Slice 000 is merged, `run --repo studio --trial-failing` → FAIL — Source: US4; SC-002
- [x] T039 [US4] `home-cloud/docs/07-coordination.md`: new R24 row (App → Server, owner-authorised, Done), Log row, R23 Studio part (2) acknowledged; open and merge the `home-cloud` PR (Rule 6) — Source: `home-cloud` Rules 5, 6, 9

## Phase 9: Polish & docs

- [x] T040 [P] `README.md` (what this is, start here link, daily workflow, never install on host) — Source: FR-016
- [x] T041 [P] Doc issue 1: constitution 1.3.1 (PATCH) — workflow item 3 says PRs pass `just gate` on `dev-pc` and `hc-gate` tests `main` after merge; sync impact report — Source: spec Doc issues
- [x] T042 [P] Doc issue 2: `docs/09-ops.md §3.B` describes the multi-repo `hc-gate` as built (owner-authorised `home-cloud` PR, repos.json) and Studio's ports/names — Source: spec Doc issues
- [x] T043 `qa-security-reviewer` audit of the whole diff (both repos) → APPROVE — Source: `docs/10-agent-team.md`
- [x] T044 `validation.md` with measured results (SC-001…SC-007, follow-ups T034/T038 status) — Source: Constitution II

## Dependencies & Order
Setup (T001–T004) → Foundational (T005–T012) → US1 (T013–T018) → US6 (T019–T020) → US5 (T021–T024) → US2 (T025–T031) → US3 (T032–T034) → US4 (T035–T039, can start after T030 in parallel) → Polish (T040–T044).
US2 needs US1 (stack), US6 (pages to test) and US5 (`client-fresh`). US4's real run needs Slice 000 merged to `main`.

## Parallel examples
- T002, T003, T004 together. T008, T010, T011 together. T013 with T015. T019 with T021. T027 with T028. T040–T042 together.

## Implementation Strategy
MVP = US1 (dev stack + health) → then the gate (US2) as the real merge condition → PR workflow (US3) → `hc-gate` (US4). Commit after each story: `feat: … (000 USx)`.
