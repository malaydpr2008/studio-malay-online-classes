# Implementation Plan: Accounts, Auth & Universe Workspace

**Branch**: `001-accounts-universe-workspace` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-accounts-universe-workspace/spec.md`

## Summary

Add sign-in (allauth headless: email + password, Google, **required** TOTP + recovery codes, sign-up closed), a custom `User`, universes (`Project` + `ProjectMember`) with create / open by slug / edit / archive (server-locked) / trash (30 days) / restore / purge, and every shared backend building block later slices reuse (base models, ordering, revision, error shape, scoped viewset with the full role table, cursor pagination, background jobs, factories, golden builder). On the web: auth screens, Universes dashboard, `/me`, the studio shell in its 001 state, Settings → General / Trash, and the shadcn/ui primitives restyled to our tokens (ADR-0014). Patterns for auth are copied from `malay-online-classes` (research R1–R8).

## Technical Context

**Language/Version**: Python 3.13 (uv); TypeScript 5.9 on Node 24 (pnpm)
**Primary Dependencies**: existing Slice 000 set + `django-allauth[headless,headless-spec,mfa,socialaccount]~=65.21`, `django-filter`; web: `@tanstack/react-query`, `react-hook-form`, shadcn/ui set (ADR-0014), `uqr`
**Storage**: PostgreSQL 17 (`pg_trgm` already enabled in `core/0001`); Redis (cache, sessions cache, Celery)
**Testing**: pytest + pytest-django + factory-boy (+ `pyotp`); Vitest + Testing Library; Playwright + `@axe-core/playwright`
**Target Platform**: Linux containers (dev VM; GitHub-hosted gate runner)
**Project Type**: Web application (monorepo `apps/api`, `apps/web`, `packages/api-client`)
**Performance Goals**: dashboard with 50 universes: list endpoint ≤ 6 queries, first cards < 1 s in the dev VM (SC-004)
**Constraints**: ≤ 1.5 GiB steady-state RAM (no new container: beat runs inside the worker, R11); no secrets in CI; non-members 404; anonymous 401
**Scale/Scope**: 3 Django apps touched (`core`, `accounts`, `projects`), 4 models, 18 endpoints, 8 web routes, ~12 shadcn primitives

## Constitution Check

*GATE: passes before Phase 0; re-checked after Phase 1 (no change).*

| Principle | Check | Status |
|---|---|---|
| I API-first | All rules (slug, archive lock, MFA requirement, role table, trash/purge, revision) in Django services/permissions; web calls `/api/v1/` through `createStudioClient` and allauth through the **generated** `createAuthClient` (R2) | ✅ |
| II Vertical slices | Spec Kit flow; `validation.md` at wrap-up | ✅ |
| III Test-first | Helper unit tests (ordering, exactly_one, revision, richtext), role-table tests per role × resource, 401/404 sweep over all routes, one Playwright spec per story | ✅ |
| IV Text-first | `core.richtext` built to `docs/domain/03-richtext.md §1–§2` (single schema), used by `Project.description` | ✅ |
| V Unicode | Devanagari universe title test (slug fallback, NFC text, display on card); description `_text` NFC | ✅ |
| VI Private & secure | `ProjectMember` scoping, 404 for non-members/trashed, 401 anonymous, TOTP required for all, sign-up closed, no auto-link of Google, admin off outside dev (R12), session cookie HttpOnly + Secure in prod | ✅ |
| VII Lean | No new containers; beat embedded in worker; allauth adds ~20 MiB | ✅ |
| VIII Gate is law | `client-fresh` covers `auth.json`/`auth.d.ts`; new guard tests run in `web-test` | ✅ |
| IX Boring tech | allauth, DRF, django-filter (all pre-approved); only new packages `uqr` (web), `pyotp` (test) | ✅ |
| X Docs are the contract | Spec cites sources; Doc issues D1–D9 fixed in this PR (list in "Doc updates" below) | ✅ |

## Data Model *(Story Studio: copy exact fields from `docs/domain/*`)*

Full rules, JSON shapes, state transitions and indexes: [data-model.md](data-model.md).

| Model | Field | Type (conventions §4) | Rules | Source |
|---|---|---|---|---|
| *(abstract)* `UUIDModel`, `TimestampedModel`, `SoftDeleteModel`, `RevisionedModel`, `ProjectScopedModel` | — | exactly as written | `SoftDeleteModel.objects` hides trashed, `all_objects` all, `base_manager_name="all_objects"` | `docs/domain/00-conventions.md §3` |
| `accounts.User` (`AbstractBaseUser`, `PermissionsMixin`, `UUIDModel`) | `email` | `EmailField(unique=True)` | lowercased by the manager/service; `USERNAME_FIELD` | `docs/domain/01 §1` |
| | `display_name` | `str(100)` | required; `REQUIRED_FIELDS = ["display_name"]` | `01 §1` |
| | `timezone` | `str(64)` default `"Asia/Kolkata"` | `zoneinfo.ZoneInfo(name)` must load | `01 §1` |
| | `preferred_theme` | `enum(light\|sepia\|dark)` | default `light` | `01 §1` |
| | `editor_prefs` | `json` (dict) | exact shape, ranges, unknown keys rejected; defaults D8 | `01 §1` |
| | `is_active`, `is_staff`, `is_superuser` | `bool` | `is_active` default `True` | `01 §1` |
| | `date_joined` | `ts` | default `timezone.now` | `01 §1` |
| `projects.Project` (`UUIDModel`, `TimestampedModel`, `SoftDeleteModel`, `RevisionedModel`) | `owner` | `fk(User)` PROTECT | owner `ProjectMember` kept in sync | `01 §2` |
| | `slug` | `str(64)` | `UniqueConstraint(owner, slug)`; `^[a-z0-9]+(?:-[a-z0-9]+)*$` | `01 §2` |
| | `title` | `str(300)` | | `01 §2` |
| | `subtitle` | `str?(300)` | | `01 §2` |
| | `description` | `rich` → `description_json`, `description_text` | `_text` computed by service | `01 §2`; `00 §4` |
| | `genres` | `tags` | lowercase, 1–40 chars, ≤ 30, dedup | `01 §2`; `00 §4` |
| | `enabled_modules` | `json` (list) default `["novel"]` | subset of `novel, comic, film`; non-empty; `film` → 422 `module_not_available` | `01 §2` |
| | `default_language` | `str(16)` default `"en"` | BCP-47 regex (data-model.md) | `01 §2` |
| | `settings` | `json` (dict) | default shape from doc; read-only in this slice | `01 §2` |
| | `archived_at` | `ts?` | | `01 §2` |
| | *(not added)* `cover_asset` | — | Slice 006 | `01 §2` |
| `projects.ProjectMember` (`UUIDModel`) | `project` | `fk(Project)` CASCADE | `UniqueConstraint(project, user)` | `01 §3` |
| | `user` | `fk(User)` CASCADE | | `01 §3` |
| | `role` | `enum(owner\|editor\|illustrator\|reader)` | partial unique `(project) WHERE role='owner'` | `01 §3` |
| | `invited_by` | `fk?(User)` | | `01 §3` |
| | `created_at` | `ts` | `auto_now_add` | `01 §3` |
| `core.BackgroundJob` (`UUIDModel`) | `project` | `fk?(Project)` CASCADE | | `docs/domain/08 §1` |
| | `requested_by` | `fk?(User)` | SET_NULL | `08 §1` |
| | `job_kind` | `enum(search_replace\|export\|manuscript_import\|folder_export\|folder_import_analyze\|folder_import_apply\|entity_merge\|entity_purge_mentions\|continuity_full\|label_recompute\|comic_render)` | no default (required) | `08 §1` |
| | `status` | `enum(queued\|running\|succeeded\|failed\|cancelled)` | default `queued` | `08 §1` |
| | `progress` | `int` 0–100 | check constraint | `08 §1` |
| | `params`, `result` | `json` dict | | `08 §1` |
| | `error_code`, `error_message` | `str?(64)`, `text` | | `08 §1` |
| | `output_filename` | `str?(255)` | | `08 §1` |
| | `output_size_bytes` | `bigint?` | | `08 §1` |
| | `created_at`, `started_at`, `finished_at` | `ts`, `ts?`, `ts?` | | `08 §1` |
| | `expires_at` | `ts?` | | `08 §1` |

## Endpoints Owned by This Slice *(from `docs/13-api.md` §7)*

Request/response shapes: [contracts/api.md](contracts/api.md). All under `/api/v1/`.

| Method & path | operation_id | Permission resource | Source |
|---|---|---|---|
| `GET /me/` | `me_retrieve` | signed in (MFA exempt) | `docs/13-api.md §7.1` |
| `PATCH /me/` | `me_partial_update` | signed in + MFA | `§7.1` |
| `GET /projects/` | `projects_list` | signed in + MFA; rows = memberships (`trashed=true`: owned only) | `§7.1`; D5 |
| `POST /projects/` | `projects_create` | signed in + MFA | `§7.1` |
| `GET /projects/by-slug/{slug}/` | `projects_by_slug_retrieve` | member (else 404) | `§7.1`; D4 |
| `GET /projects/{p}/` | `projects_retrieve` | `projects.project` r | `§7.1` |
| `PATCH /projects/{p}/` | `projects_partial_update` | `projects.project` u | `§7.1` |
| `DELETE /projects/{p}/` | `projects_destroy` | `projects.project` d | `§7.1` |
| `POST /projects/{p}/archive/` | `projects_archive` | `projects.project` u | `§7.1` |
| `POST /projects/{p}/unarchive/` | `projects_unarchive` | `projects.project` u | `§7.1` |
| `POST /projects/{p}/restore/` | `projects_restore` | owner of the trashed project (else 404) | `§7.1` |
| `POST /projects/{p}/purge/` | `projects_purge` | owner of the trashed project (else 404) | D5 (new) |
| `GET /projects/{p}/members/` | `project_members_list` | `projects.member` r | `§7.1` |
| `GET /projects/{p}/trash/` | `trash_list` | `core.trash` r | `§7.1` |
| `POST /projects/{p}/trash/restore/` | `trash_restore` | kind's resource d | `§7.1` |
| `POST /projects/{p}/trash/purge/` | `trash_purge` | kind's resource p | `§7.1` |
| `GET /projects/{p}/jobs/{id}/` | `jobs_retrieve` | `core.job` r | `§7.1`; `08 §1` |
| `GET /projects/{p}/jobs/{id}/download/` | `jobs_download` | `core.job` r | `§7.1`; `08 §1` |
| `POST /projects/{p}/jobs/{id}/cancel/` | `jobs_cancel` | `core.job` x | `§7.1`; D9 |
| allauth `/_allauth/browser/v1/…` | allauth's own | allauth | `docs/13-api.md §1`; R2 |

## New Dependencies

| Package | Layer | Why | Pre-approved? (`docs/guides/02`/`03` §1) |
|---|---|---|---|
| `django-allauth[headless,headless-spec,mfa,socialaccount]~=65.21` | API | Sign-in, Google, TOTP; `headless-spec` for the typed auth client (R1, R2) | Yes (`headless-spec` extra is new; same package) |
| `django-filter` | API | List filters (`archived`, `trashed`, `q`) | Yes |
| `pyotp` | API dev | TOTP codes in pytest | **No — new**, test-only, sibling uses it |
| `@tanstack/react-query`, `react-hook-form`, `lucide-react` | Web | Data fetching, forms, icons | Yes |
| `radix-ui`, `class-variance-authority`, `clsx`, `tailwind-merge`, `tw-animate-css`, `sonner`, `cmdk` | Web | shadcn/ui primitives (ADR-0014) | Yes (ADR-0014) |
| `uqr` | Web | TOTP QR code as SVG (R16) | **No — new**, ~5 KB, zero deps, sibling uses it |

## Project Structure

### Documentation (this feature)

```text
specs/001-accounts-universe-workspace/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/api.md      # /api/v1 shapes, errors, role table, trash registry
├── contracts/ui.md       # screens, copy, states, keyboard, ARIA (ux-architect)
├── contracts/env.md      # new settings / env vars
├── checklists/
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
apps/api/
├── config/settings/{base,dev,ci,test,prod,guards}.py   # allauth, sessions, DRF defaults, beat, ENABLE_ADMIN
├── config/urls.py                                    # + allauth headless, accounts, projects, core routes; admin if ENABLE_ADMIN
├── core/
│   ├── models.py          # abstract bases + BackgroundJob
│   ├── choices.py         # JobKind, JobStatus
│   ├── constraints.py     # exactly_one()
│   ├── ordering.py        # ORDER_GAP, place()
│   ├── revision.py        # update_with_revision(), RevisionConflict
│   ├── errors.py          # DomainError, MFASetupRequired, api_exception_handler
│   ├── authentication.py  # BrowserSessionAuthentication (401)
│   ├── permissions.py     # ROLE_RULES, SignedInWithMFA, ProjectRolePermission (DenyAll removed)
│   ├── pagination.py      # StudioCursorPagination
│   ├── views.py           # HealthView, ProjectScopedViewSet, IdempotentCreateMixin, job views, trash views
│   ├── trash.py           # TrashKind registry
│   ├── richtext.py        # EMPTY_DOC, validate_doc, to_plain_text
│   ├── jobs.py · tasks.py # job helpers; purge_expired_trash
│   ├── management/commands/seed_golden.py
│   └── tests/{factories,golden}.py + test_*.py
├── accounts/  models · managers · adapters · serializers · services · views (me) · urls · admin
│              management/commands/{create_user,reset_mfa,export_auth_schema}.py · tests/
├── projects/  models · choices · slugs · services · selectors · serializers · views · urls · filters · tasks · admin · tests/
└── conftest.py            # api_client_for, project_factory, member, mfa_user
apps/web/src/
├── app/(auth)/auth/{login,mfa,reset}/page.tsx           # reset handles ?key= (contracts/ui.md §3)
├── app/(studio)/layout.tsx · page.tsx (dashboard) · me/page.tsx
├── app/(studio)/projects/[slug]/{layout,page}.tsx · settings/{layout,general/page,trash/page}.tsx
├── features/{auth,universes,me}/  api.ts · components/ · lib/ · index.ts
├── components/ui/          # shadcn primitives (kebab-case) + EmptyState, ErrorState, OfflineBanner, ReadOnlyNotice, ThemeSwitcher
├── components/shell/       # StudioShell, TopBar, UniverseSwitcher, AccountMenu
├── lib/{api,auth,errors,utils,query}.ts
└── styles/tokens.{css,ts}  # + on-accent, scrim
apps/web/tests/             # + ui-classes.test.ts, tokens contrast additions, unit tests
apps/web/e2e/               # 001-us1…us6 specs, pages/, support/totp.ts
packages/api-client/        # schema.yml, auth.json, src/{schema,auth}.d.ts, index.ts (+ createAuthClient)
infra/docker/compose.dev.yml · compose.ci.yml   # worker `-B`; new env vars
justfile · scripts/gate/steps.sh                # gen-client exports auth.json
```

**Structure Decision**: existing monorepo; Django apps per `docs/domain/00-conventions.md §1–§2`; web folders per `docs/guides/03-frontend-playbook.md §2`.

## Delegation (docs/10-agent-team.md)
1. `ux-architect` → `contracts/ui.md` (done at plan time).
2. `backend-engineer` → `apps/api/**`, `schema.yml`, `auth.json` (US3 core first, then US1, US2, US4, US5, US6 API parts).
3. `ops-gate-engineer` → `justfile`, `scripts/gate/steps.sh`, `infra/docker/*`, `specs/000-foundation/contracts/just-recipes.md`:
   - `gen-client` and gate `client-fresh` also export `auth.json` (prettier-formatted, the `web-format` step checks it);
   - worker command gets `-B` (dev + ci compose); new env vars in compose files (contracts/env.md);
   - new recipe `manage *args` (`{{dc}} exec api python manage.py {{args}}`); `seed-golden owner="owner@studio.test"` now runs `seed_golden --owner {{owner}}`;
   - E2E seeding: management command `seed_e2e` (refuses to run with prod settings) creates `e2e-owner@studio.test` and `e2e-second@studio.test` with fixed test passwords and TOTP secrets (constants in `apps/web/e2e/support/users.ts` and `core/management/commands/seed_e2e.py`, test-only values) and the golden universe for the owner; `just web-e2e` runs it first, and gate.sh runs `GATE_E2E_SEED` (`docker compose … exec -T api python manage.py seed_e2e`) after `GATE_E2E_UP`.
4. `frontend-engineer` → `apps/web/**`, regenerated client.
5. `qa-security-reviewer` → audit before wrap-up.

## Test Plan (every acceptance item → automated test)

| Acceptance | Test |
|---|---|
| Anonymous 401 on every project API (SC-002) | `core/tests/test_route_sweep.py`: walks the URL resolver for every `/api/v1/` route except `health/`, calls each method anonymously → 401 `not_authenticated`; as a signed-in non-member → 404 for every `/projects/{p}/…` route |
| MFA required (Q1) | `accounts/tests/test_mfa_required.py`: user without TOTP → 403 `mfa_setup_required` on `/projects/`, 200 on `GET /me/`; after activating TOTP → 200; TOTP cannot be deactivated; Google (dummy provider) sign-in asks for the code |
| Sign-in, sign-up closed, reset, throttle | `accounts/tests/test_auth_flows.py` (headless endpoints: login → `mfa_authenticate` flow → session; signup 403; reset email sent / same answer for unknown email; 11th failed login → 429); E2E `001-us1-sign-in.spec.ts` (password + TOTP via `support/totp.ts`, first-time setup with recovery codes, sign-out) |
| Owner creates "Aryavarta", sees it, opens by slug | `projects/tests/test_api_projects.py` (create 201, slug, owner member, by-slug, idempotent id 200 / 409); E2E `001-us2-universes.spec.ts` |
| Second user 404 | sweep test + `test_permissions.py` non-member cases; E2E second browser context sees "not found" |
| Archive / restore | `test_services_projects.py` (archive, unarchive, trash, restore, purge with title, nightly purge 30 vs 29 days, archived lock 409 on PATCH and on a dummy scoped viewset); E2E `001-us4-archive-trash.spec.ts` |
| Error shape | `core/tests/test_errors.py`: 400 with `fields`, 401, 403, 404, 409 `revision_conflict` with `current`, 422 domain, 429 throttle shape, 500 hides details |
| Revision conflict | `test_api_projects.py::test_projects_patch_stale_revision_409`; Vitest for the conflict banner; E2E two tabs |
| Permission table, every role | `core/tests/test_permissions.py`: parametrized over `ROLE_RULES` (all keys) × 4 roles × letters; API-level allowed/denied for `projects.project`, `projects.member`, `core.trash`, `core.job` |
| Building blocks | `test_ordering.py` (end, between, start, renumber at gap < 2), `test_constraints.py`, `test_revision.py`, `test_richtext.py` (each node/mark, unknown → `richtext_invalid`, projection rules, NFC), `test_pagination.py`, `test_jobs.py`, `test_golden.py` + `seed_golden` command |
| Devanagari | title "आर्यावर्त" → slug `universe`; card shows the title; description NFC |
| Tokens / primitives | `tokens-contrast.test.ts` (+ `FILL_PAIRS`), `ui-classes.test.ts`, `no-raw-hex.test.ts`; `checkA11y()` on every new screen in 3 themes (SC-005) |
| Query bounds | `django_assert_max_num_queries(6)` on `projects_list` with 50 rows; members list ≤ 3 |

## Performance & Security Notes
- Project list: `select_related("owner")`, annotate `my_role` with a subquery; GIN trigram index on `title` for `q`.
- Never `Project.objects.get(id=…)` outside the membership filter (playbook §4). Restore/purge look up `Project.all_objects.filter(id=p, owner=request.user)`.
- Logging never includes passwords, TOTP secrets, recovery codes, or descriptions.
- `MFA` secrets are stored by allauth; recovery codes shown once in the UI.

## `home-cloud` / Ops Impact
- No production change in this slice (go-live is Slice 012). Recorded for 012 in `docs/09-ops.md`: worker runs with `-B`; new env vars `ALLOW_SIGNUPS` (false), `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` (owner creates a free Google OAuth client; no card), `ENABLE_ADMIN` (false). See [contracts/env.md](contracts/env.md). No `home-cloud` coordination entry needed now.

## Doc Updates in This PR (Constitution X)
D1–D6 from the spec, plus:
- **D7** — `docs/13-api.md §5`: note that `/_allauth/` endpoints use allauth's own error shape; the 429 row covers both.
- **D8** — `docs/domain/01 §1`: `editor_prefs` defaults `{"font": "literata", "font_size": 18, "line_height": 1.8, "page_width": "medium", "typewriter_scroll": false}`; PATCH merges keys into the current dict, then validates the whole dict.
- **D9** — `docs/13-api.md §6`: add a "Background jobs" row (all roles R; cancel X for owner, editor and the job's requester) and note "Trash: restore needs D on the item's resource, purge needs P".
- `docs/09-ops.md`: env vars + worker `-B` (for Slice 012).
- `docs/08-slice-roadmap.md`: 001 Read-first adds `docs/domain/08-jobs-exports-imports.md §1`, `docs/domain/03-richtext.md §1–§2`; status 🟨.

## Complexity Tracking

No constitution violations.
