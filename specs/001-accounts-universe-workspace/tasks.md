# Tasks: Accounts, Auth & Universe Workspace

**Input**: `specs/001-accounts-universe-workspace/` (spec.md, plan.md, research.md, data-model.md, contracts/api.md, contracts/ui.md, contracts/env.md, quickstart.md)
**Tests**: required (Constitution III) — written with or before the code they prove. Every API test file follows `docs/guides/04-testing-and-golden-universe.md §1` (401, 404 non-member, allowed role, denied role, validation shape, query bound).
**Format**: `- [ ] T### [P?] [US?] Description (file paths) — Source: doc §`
**Where commands run**: every `just …`/`uv`/`pnpm` command runs in the dev VM (`sudo hc-dev exec studio-malay-online-classes -- <cmd>`). Git runs on the host.
**Owners**: API tasks → `backend-engineer`; `infra/`, `scripts/`, `justfile` → `ops-gate-engineer`; `apps/web/**` → `frontend-engineer` (plan §Delegation).

## Phase 1: Setup (dependencies & config)

- [x] T001 Add API deps to `apps/api/pyproject.toml`: `django-allauth[headless,headless-spec,mfa,socialaccount]~=65.21`, `django-filter`; dev group `pyotp>=2.9`; run `uv lock` → `apps/api/uv.lock` — Source: plan New Dependencies; research R1
- [x] T002 [P] Add web deps to `apps/web/package.json`: `@tanstack/react-query`, `react-hook-form`, `lucide-react`, `radix-ui`, `class-variance-authority`, `clsx`, `tailwind-merge`, `tw-animate-css`, `sonner`, `cmdk`, `uqr`; `pnpm install` → `pnpm-lock.yaml` — Source: plan New Dependencies; ADR-0014 decision 5; research R16
- [x] T003 [P] Write `apps/web/components.json` exactly as `docs/guides/03-frontend-playbook.md §2.1` step 1 (do **not** run `shadcn init`) and `apps/web/src/lib/utils.ts` (`cn()`) — Source: playbook §2.1 steps 1–2
- [x] T004 [P] (ops) `justfile`: new recipe `manage *args`; `seed-golden owner="owner@studio.test"` runs `seed_golden --owner {{owner}}`; `gen-client` also runs `export_auth_schema --file /packages/api-client/auth.json`; `web-e2e` runs `manage seed_e2e` first. Update `specs/000-foundation/contracts/just-recipes.md` with the two changed and one new recipe — Source: plan §Delegation 3
- [x] T005 [P] (ops) `infra/docker/compose.dev.yml` and `compose.ci.yml`: worker command `celery -A config worker -B -s /tmp/celerybeat-schedule -l INFO -c 1`; env `ALLOW_SIGNUPS=false`, `ENABLE_ADMIN=true` (dev only), `SITE_URL`; `scripts/gate/steps.sh`: `client-fresh` also exports `auth.json`; new `GATE_E2E_SEED` run by `scripts/gate/gate.sh` after `GATE_E2E_UP` — Source: research R11; contracts/env.md; plan §Delegation 3

## Phase 2: Foundational (blocks every story)

**⚠️ No story work starts before this phase passes `just api-test` and `just web-test`.**

### Core building blocks (`apps/api/core/`)
- [x] T006 [P] Tests `core/tests/test_base_models.py` (soft delete: `objects` hides, `all_objects` shows, FK traversal reaches trashed parent), `test_constraints.py` (`exactly_one("a","b","c")` rejects 0 and 2 targets at DB level using a test-only model in `core/tests/models.py`), `test_ordering.py` (end = max+1024, first = 1024, between = midpoint, start = first−1024, renumber when gap < 2 then retry), `test_revision.py` (match → +1 and `updated_at` changes; stale → `RevisionConflict` with current object) — Source: `docs/domain/00-conventions.md §3, §6, §7, §9`
- [x] T007 Implement `core/models.py` abstract bases copied exactly from `docs/domain/00-conventions.md §3`; `core/constraints.py::exactly_one(*fields)` returning the `Q` for `CheckConstraint(condition=…)`; `core/ordering.py` (`ORDER_GAP = 1024`, `place(model, siblings_qs, item, *, before_id=None, after_id=None)`, exactly one of before/after or neither = end); `core/revision.py` (`RevisionConflict`, `update_with_revision(obj, expected, **changes)`) until T006 passes — Source: conventions §3, §6, §7, §9
- [x] T008 [P] Tests `core/tests/test_errors.py`: handler output `{type, code, detail, fields}` for each row of contracts/api.md §1 (400 with `fields`, 400 `revision_required`, 401, 403, 404, 409 `revision_conflict` with `current`, 409/422 `DomainError`, 429 throttle, 500 without internals; `IntegrityError` never reaches the client) — Source: `docs/13-api.md §4, §5`; contracts/api.md §1
- [x] T009 Implement `core/errors.py` (`DomainError(code, detail, *, field=None, status=422)`, `MFASetupRequired`, `api_exception_handler`) and wire `REST_FRAMEWORK["EXCEPTION_HANDLER"]` in `config/settings/base.py` until T008 passes — Source: contracts/api.md §1
- [x] T010 [P] Tests `core/tests/test_richtext.py`: every node/mark of `docs/domain/03-richtext.md §1` accepted; unknown node, unknown mark, `authorComment`, bad attrs (`heading.level` 1, `link.href` `javascript:`) → `richtext_invalid` with JSON path in `detail`; `to_plain_text` rules of §2 (blocks `\n\n`, `hardBreak` `\n`, `sceneBreak`, mention label, footnote excluded, marks ignored, NFC) incl. a Devanagari fixture — Source: `docs/domain/03-richtext.md §1–§2`; research R13
- [x] T011 Implement `core/richtext.py` (`empty_doc()`, `validate_doc(doc)`, `to_plain_text(doc)`) and `core/tags.py::normalise_tags(values)` (strip, lowercase, 1–40 chars, max 30, dedupe keep order) with `core/tests/test_tags.py` — Source: research R13; `docs/domain/00-conventions.md §4` (`tags`)
- [x] T012 [P] `core/pagination.py::StudioCursorPagination` (default 50, max 200, `limit` param, `{results, next, previous}`) + `core/tests/test_pagination.py`; set as `DEFAULT_PAGINATION_CLASS` — Source: `docs/13-api.md §2`

### Accounts, auth and permissions
- [x] T013 `accounts` app: `models.py` (`User` per data-model.md §2: `email` "EmailField(unique=True)" lowercased; `display_name` "str(100)"; `timezone` "str(64) default Asia/Kolkata"; `preferred_theme` "enum(light|sepia|dark)" default `light`; `editor_prefs` "json (dict)" default from data-model.md §2; `is_active` default True; `date_joined`), `managers.py`, `choices.py` (`Theme`), `validators.py` (`validate_timezone`), `admin.py` (read-only), migration `accounts/0001`; set `AUTH_USER_MODEL = "accounts.User"` — Source: `docs/domain/01-accounts-projects.md §1`; data-model.md §2
- [x] T014 Settings in `config/settings/base.py` (+ `test.py`, `prod.py`, `guards.py`): apps, middleware, `AUTHENTICATION_BACKENDS`, allauth/headless/MFA/social settings, sessions, rate limits, `HEADLESS_FRONTEND_URLS` (reset link `/auth/reset?key={key}`), `ALLOW_SIGNUPS`, `ENABLE_ADMIN` (prod guard refuses true), Google provider only when `GOOGLE_CLIENT_ID` set, `dummy` provider in test, `CELERY_BEAT_SCHEDULE`, `CELERY_TIMEZONE`; `config/urls.py` mounts `_allauth/` headless, `api/v1/` routes and admin only if `ENABLE_ADMIN`; extend `core/tests/test_settings.py` for the new prod refusal — Source: research R1, R4, R6–R8, R11, R12; contracts/env.md
- [x] T015 [P] `core/authentication.py::BrowserSessionAuthentication` (`authenticate_header` → `'Session realm="api"'`), the only `DEFAULT_AUTHENTICATION_CLASSES` entry; test anonymous → 401 not 403 — Source: research R3
- [x] T016 [P] Tests `core/tests/test_permissions.py`: parametrized over **every** `ROLE_RULES` key × 4 roles × letters `rcudpx` (allowed vs denied as in contracts/api.md §2; `None` → 404 behaviour); `SignedInWithMFA` (no TOTP → 403 `mfa_setup_required`; TOTP → pass) — Source: `docs/13-api.md §6`; contracts/api.md §2; research R5
- [x] T017 Implement `core/permissions.py`: remove `DenyAll`; `ROLE_RULES` exactly as contracts/api.md §2; `role_allows(role, resource, letter)`; `SignedInWithMFA` as `DEFAULT_PERMISSION_CLASSES`; `ProjectRolePermission` reading `view.permission_resource` and the action's letter — Source: contracts/api.md §2
- [x] T018 `accounts/adapters.py`: `AccountAdapter.is_open_for_signup` → `settings.ALLOW_SIGNUPS`; `SocialAccountAdapter.is_open_for_signup` → same; `MFAAdapter.can_delete_authenticator` → False for TOTP; 2FA wrong-code throttle (5 per 5 min per user → 429) if allauth has no built-in key — Source: research R5, R6; spec FR-005a
- [x] T019 [P] Commands `accounts/management/commands/create_user.py` (`--email`, `--display-name`, password from prompt or `--password-from-stdin`; `--totp-secret` only when not prod settings), `reset_mfa.py` (`--email`, deletes authenticators), `export_auth_schema.py` (sorted JSON, as sibling) + tests `accounts/tests/test_commands.py` — Source: research R2, R5, R6

### Scoped views & projects base
- [x] T020 `projects` app skeleton: `choices.py` (`ProjectRole`, `ProjectModule`), `models.py` (`Project` and `ProjectMember` exactly per data-model.md §3–§4: `slug` "str(64)" + `UniqueConstraint(owner, slug)` + `project_slug_format` check; `title` "str(300)"; `subtitle` "str?(300)"; `description_json`/`description_text`; `genres` tags; `enabled_modules` default `["novel"]`; `default_language` "str(16) default en"; `settings` default shape; `archived_at` "ts?"; member constraints `member_project_user_uniq`, `member_one_owner`; indexes incl. trigram on title), migration `projects/0001` — Source: `docs/domain/01 §2–§3`; data-model.md §3–§4
- [x] T021 `core/views.py`: `ProjectScopedViewSet` (load `self.project` via `Project.objects.filter(id=…, members__user=request.user)` → 404; `get_queryset` filters by project; archived lock: unsafe methods → 409 `project_archived` unless the action sets `allowed_when_archived = True`; `IdempotentCreateMixin` per research R15) + `core/tests/test_scoped_viewset.py` using a test-only scoped model/viewset (`core/tests/models.py`, `core/tests/urls.py`) — Source: `docs/13-api.md §1, §6`; research R14, R15
- [x] T022 [P] `apps/api/conftest.py` fixtures: `user_factory`, `mfa_user` (TOTP authenticator via allauth + secret), `api_client_for(user)` (session login incl. MFA), `project_factory` (via `create_project`), `member(project, role)`; `core/tests/factories.py`, `accounts/tests/factories.py`, `projects/tests/factories.py`; `accounts/tests/totp.py::fresh_code(secret)` — Source: `docs/guides/02-backend-playbook.md §3, §5`

### Web foundations
- [x] T023 [P] Tokens: add `--on-accent` and `--scrim` with the exact values of playbook §2.1 step 3 to `apps/web/src/styles/tokens.css` and `tokens.ts` (`TOKEN_NAMES`, `TOKENS`, `FILL_PAIRS`, `QR_COLORS`); extend `tests/tokens-contrast.test.ts` (FILL_PAIRS ≥ 4.5:1 in all themes); `globals.css`: `@import "tw-animate-css";`, `--color-on-accent`, `--color-scrim`, reduced-motion rule — Source: playbook §2.1 steps 3–4; ADR-0014 decision 3
- [x] T024 [P] Guard test `apps/web/tests/ui-classes.test.ts` with the exact banned-class list and whole-class matching of playbook §2.1 step 5 — Source: playbook §2.1 step 5
- [x] T025 Add the primitives listed in contracts/ui.md §0 with `pnpm dlx shadcn@latest add …`, revert any `globals.css` change, restyle each file by hand with the mapping table (playbook §2.1), `sonner.tsx` without `next-themes`; our components `EmptyState`, `ErrorState`, `OfflineBanner`, `ReadOnlyNotice` in `apps/web/src/components/ui/`; export `applyTheme` from `ThemeSwitcher.tsx` — Source: ADR-0014; playbook §2.1; contracts/ui.md §0
- [x] T026 `packages/api-client`: `scripts/generate.mjs` also builds `src/auth.d.ts` from `auth.json` (prettier-formatted output); `src/index.ts` exports `createAuthClient()` with the CSRF middleware — Source: research R2
- [x] T027 `apps/web/src/lib/api.ts` (browser client with `csrfToken: readCookie("csrftoken")`; one `onApiError` handler: 401 → `/auth/login?next=`, 403 `mfa_setup_required` → `/auth/mfa?setup=1&next=`), `lib/auth.ts` (allauth calls via `createAuthClient`, `getConfig()` first), `lib/query.ts` (`QueryClient` with Query/Mutation cache `onError`), `lib/errors.ts` additions; Vitest for `next` sanitising and the error handler — Source: contracts/ui.md §0; research R4, R17

**Checkpoint**: `just api-test`, `just api-lint`, `just migrations-check`, `just web-test` green.

## Phase 3: US1 — The owner signs in securely (P1) 🎯 MVP

**Independent test**: create an owner with `create_user`, sign in with password + TOTP in the browser, reach the empty dashboard, sign out.

- [x] T028 [P] [US1] Tests `accounts/tests/test_auth_flows.py` (allauth headless browser endpoints): login with TOTP user → pending `mfa_authenticate` → code → session; recovery code works once; wrong code ×6 → 429 (FR-005a); signup endpoint refused; reset request sends 1 mail for a known email and 0 for unknown with the same response; reset ends other sessions (FR-005b); 11th failed password → 429; logout ends session; Google via `dummy` provider: unknown email refused, linked account asked for TOTP — Source: spec US1, FR-002–FR-005c; research R5–R7
- [x] T029 [P] [US1] Tests `accounts/tests/test_mfa_required.py`: user without TOTP → 403 `mfa_setup_required` on `/api/v1/projects/`, 200 on `GET /api/v1/me/`; after TOTP activation → 200; TOTP deactivation refused — Source: spec FR-003; Clarification Q1
- [x] T030 [US1] `accounts` `GET /me/` read path: `serializers.py::MeSerializer` (contracts/api.md §3 `Me`, `mfa_enabled` computed), `views.py::MeView` (`GET` permission `IsAuthenticated` only), `urls.py`; `@extend_schema(operation_id="me_retrieve", tags=["accounts"])` — Source: `docs/13-api.md §7.1`; contracts/api.md §3
- [x] T031 [US1] Web auth screens per contracts/ui.md §1–§3: `app/(auth)/layout.tsx`, `auth/login/page.tsx`, `auth/mfa/page.tsx` (code mode, recovery mode, required setup with `uqr` QR, key copy, recovery codes step), `auth/reset/page.tsx` (request + `?key=` set); components in `features/auth/` — Source: contracts/ui.md §1–§3
- [x] T032 [US1] Session gate: `app/(studio)/layout.tsx` (server allauth session check → redirect to login), `components/shell/SessionGate.tsx` (loads `/me/`, `mfa_enabled === false` → setup, applies theme), `AppHeader` + `MeMenu` (Profile, Sign out); empty dashboard placeholder page until US2 — Source: contracts/ui.md §0, §4; research R17
- [x] T033 [P] [US1] E2E `apps/web/e2e/001-us1-sign-in.spec.ts` + `e2e/support/totp.ts` (RFC 6238 with Node `crypto`) + `e2e/support/users.ts`; scenarios US1 1–7 except email delivery (reset covered up to the status message); `checkA11y()` on login, mfa, reset in 3 themes; no "sign up" text — Source: spec US1; contracts/ui.md §8
- [x] T034 [US1] `core/management/commands/seed_e2e.py` (refuses prod settings; creates `e2e-owner@studio.test` and `e2e-second@studio.test` with fixed test passwords/TOTP secrets; plus `e2e-fresh@studio.test` without TOTP for the setup test; in US4 it also creates universe "Reader Check" owned by `e2e-owner` with `e2e-second` as `reader` through `projects/services.py::add_member` (service only — the invite UI is Slice 013); `e2e-second` is never a member of "Aryavarta") — Source: plan §Delegation 3

**Checkpoint**: US1 API tests + E2E green; commit `feat: sign-in with required two-step codes (001 US1)`.

## Phase 4: US2 — The owner creates and opens a universe (P1)

**Independent test**: create "Aryavarta", see the card, open `/projects/aryavarta`, reload.

- [x] T035 [P] [US2] Tests `projects/tests/test_slugs.py`: "Aryavarta" → `aryavarta`; clash with own active **or trashed** → `aryavarta-2`, `-3`; "आर्यावर्त" → `universe`; long title cut ≤ 64 at a hyphen; other owners' slugs ignored — Source: research R10; spec US2-2, Edge Cases
- [x] T036 [P] [US2] Tests `projects/tests/test_services_projects.py` (create part): `create_project` makes Project + owner member in one transaction (rollback if member insert fails); invariant owner FK == owner member; `enabled_modules` `film` → 422 `module_not_available`, unknown/empty → 400; genres normalised; `default_language` regex — Source: `docs/domain/01 §2–§3`; spec FR-011, FR-012, FR-015
- [x] T037 [US2] Implement `projects/slugs.py` and `projects/services.py::create_project` until T035–T036 pass — Source: data-model.md §3
- [x] T038 [P] [US2] Tests `projects/tests/test_api_projects.py` (list/create/by-slug/detail): 201 create with `my_role=owner`; idempotent same `id` → 200, different content → 409 `id_conflict`; list filters `archived`, `q`; ordering allow-list; cursor shape; `django_assert_max_num_queries(6)` with 50 universes; by-slug 404 for non-member and for trashed; list never includes `description_json` — Source: `docs/13-api.md §2, §7.1`; contracts/api.md §3–§4; spec SC-004
- [x] T039 [US2] Implement `projects/selectors.py` (`projects_for_user(user, archived, trashed, q)` with `my_role` subquery + `select_related`), `serializers.py` (`ProjectListItem`, `Project`, `ProjectCreate`), `filters.py` (django-filter `FilterSet`), `views.py::ProjectViewSet` list/create/retrieve + `by_slug` action, `urls.py`; `@extend_schema` operation_ids from plan — Source: plan Endpoints; contracts/api.md §3–§4
- [x] T040 [US2] Golden builder `core/tests/golden.py::build_golden_universe(owner) -> GoldenRefs` (creates "Aryavarta", slug `aryavarta`, language `en`, via `create_project`) + `core/management/commands/seed_golden.py` (`--owner`) + `core/tests/test_golden.py`; `seed_e2e` calls the builder for `e2e-owner` — Source: `docs/guides/04-testing-and-golden-universe.md §2, §3.1`
- [x] T041 [US2] `just gen-client`; commit `schema.yml`, `auth.json`, generated `.d.ts` — Source: `docs/13-api.md §1`
- [ ] T042 [US2] Web dashboard `app/(studio)/page.tsx` per contracts/ui.md §4 (toolbar, search, Active/Archived/Trash tabs synced to URL — Archived/Trash list views only, actions come in US4; card grid, Load more, New universe dialog with client `id`, states table); `features/universes/{api.ts,components/UniverseCard.tsx,components/NewUniverseDialog.tsx,lib/format.ts}` + Vitest for `format.ts` — Source: contracts/ui.md §4
- [ ] T043 [US2] Universe shell per contracts/ui.md §6: `app/(studio)/projects/[slug]/layout.tsx` (by-slug, `not-found.tsx`), `page.tsx` overview, `components/shell/{StudioShell,TopBar,UniverseSwitcher,Binder,Inspector}.tsx`, drawers below 1024 px, pane state in `localStorage["studio-panes"]` — Source: contracts/ui.md §6; `docs/07 §3`
- [ ] T044 [P] [US2] E2E `e2e/001-us2-universes.spec.ts`: create "Aryavarta" → card; second "Aryavarta" → `/projects/aryavarta-2`; open by click and by URL; search; switcher; Devanagari title card renders; `checkA11y()` dashboard + shell in 3 themes and at 360 px — Source: spec US2; contracts/ui.md §8

**Checkpoint**: commit `feat: create and open universes (001 US2)`.

## Phase 5: US3 — Private by default: roles, errors, conflicts (P1)

**Independent test**: API tests only.

- [ ] T045 [P] [US3] Route sweep `core/tests/test_route_sweep.py`: walk the URL resolver for every `/api/v1/` route (except `health/`) × its methods: anonymous → 401 `not_authenticated`; signed-in non-member → 404 identical body for every `/projects/{p}/…` route; also for a random UUID and a trashed universe (FR-027a) — Source: spec SC-002, US3-1/2, FR-027a
- [ ] T046 [P] [US3] `projects/tests/test_permissions_projects.py`: per role (owner, editor, illustrator, reader) allowed/denied on retrieve, PATCH, DELETE, archive, unarchive, members list (contracts/api.md §2 rows `projects.project`, `projects.member`) — Source: `docs/13-api.md §6`; spec US3-3, SC-003
- [ ] T047 [US3] PATCH `/projects/{p}/` (`ProjectUpdate`, `revision` required → 400 `revision_required`; stale → 409 `revision_conflict` with full `Project` as `current`; slug rename clash → 409 `slug_taken` `fields.slug`; `description_json` validated → 422 `richtext_invalid`, `description_text` recomputed) in `projects/services.py::update_project` + view; tests in `test_api_projects.py` — Source: `docs/13-api.md §3–§4`; contracts/api.md §1; research R10, R13
- [ ] T048 [US3] `GET /projects/{p}/members/` (array, `Member` shape, ≤ 3 queries) in `projects/views.py`; test — Source: `docs/13-api.md §7.1`; spec FR-027a
- [ ] T049 [US3] Web: Settings → General form per contracts/ui.md §7 (`app/(studio)/projects/[slug]/settings/{layout,general/page}.tsx`, `features/universes/components/{ProjectGeneralForm,GenresInput}.tsx`, `lib/description.ts` + Vitest), revision conflict alert ("Changed elsewhere", Reload / Overwrite with mine), read-only `<dl>` for non-editors — Source: contracts/ui.md §7; playbook §4
- [ ] T050 [P] [US3] E2E `e2e/001-us3-privacy.spec.ts`: second user sees "Universe not found" for `/projects/aryavarta`; two tabs edit subtitle → "Changed elsewhere" → Reload keeps edits → save — Source: spec US3-2/4

**Checkpoint**: commit `feat: role table, error shape and revision conflicts (001 US3)`.

## Phase 6: US4 — Edit, archive, restore, trash (P2)

**Independent test**: archive → Archived list + read-only; unarchive; trash → Trash view → restore; delete forever with typed title.

- [ ] T051 [P] [US4] Tests in `projects/tests/test_services_projects.py`: archive/unarchive/trash/restore state table of data-model.md §3 (each bumps `revision`; restore keeps `archived_at`); archived → PATCH 409 `project_archived`, archive actions still allowed; purge needs exact NFC title (case/space sensitive) else 422 `purge_confirmation_mismatch`; purge cascades and queues `delete_project_media` on commit; nightly purge removes `deleted_at` strictly older than 30 days, keeps 29 days — Source: data-model.md §3; spec US4, FR-016, FR-017, FR-017a
- [ ] T052 [US4] Implement `archive_project`, `unarchive_project`, `trash_project`, `restore_project`, `purge_project` in `projects/services.py`; actions `archive/`, `unarchive/`, `restore/`, `purge/` and `DELETE` in `projects/views.py` (restore/purge look up `Project.all_objects.filter(id=…, owner=request.user)` else 404); `trashed=true` list with `purge_after`; `projects/tasks.py::delete_project_media` (UUID-built path, 3 retries, logs) — Source: plan Endpoints; research R11, R14; data-model.md §3
- [ ] T053 [US4] `core/tasks.py::purge_expired_trash` (projects + trash registry) wired in `CELERY_BEAT_SCHEDULE`; test with frozen time — Source: research R11; spec FR-017a
- [ ] T054 [US4] Web: card menus and Trash view actions on the dashboard (Archive/Unarchive with Undo toast, Move to Trash alert-dialog, Restore, Delete forever with typed title), Danger zone in Settings → General, `ReadOnlyNotice` + Unarchive in the shell, 409 `project_archived` handling — Source: contracts/ui.md §4, §6, §7
- [ ] T055 [P] [US4] E2E `e2e/001-us4-archive-trash.spec.ts`: spec US4 scenarios 1–5, 8 (reader controls hidden: `e2e-second` opens "Reader Check"), focus after card removal; `checkA11y()` on alert-dialogs — Source: spec US4; contracts/ui.md §8

**Checkpoint**: commit `feat: archive, trash and restore universes (001 US4)`.

## Phase 7: US6 — Shared building blocks for later slices (P2)

**Independent test**: unit tests for each helper; job endpoints scoped; trash endpoints empty.

- [ ] T056 [P] [US6] `core/models.py::BackgroundJob` exactly per data-model.md §5 (`job_kind` 11 values, `status` default `queued`, `progress` 0–100 check, `error_code` "str?(64)", `output_filename` "str?(255)", `output_size_bytes` "bigint?", timestamps), `core/choices.py`, migration `core/0002`; `core/jobs.py` helpers + `core/tests/test_jobs.py` — Source: `docs/domain/08-jobs-exports-imports.md §1`; data-model.md §5
- [ ] T057 [US6] Job endpoints `GET /projects/{p}/jobs/{id}/`, `GET …/download/` (`X-Accel-Redirect: /internal-media/<project_id>/jobs/<job_id>/<file>`, `Content-Disposition` RFC 6266; 404 unless succeeded, has output, not expired), `POST …/cancel/` (owner, editor, requester; finished job unchanged, 200) in `core/views.py` + tests incl. other-project job → 404 — Source: `docs/13-api.md §7.1`; data-model.md §5; spec D9
- [ ] T058 [P] [US6] `core/trash.py` registry (data-model.md §6) + `GET/POST /projects/{p}/trash/`, `trash/restore/`, `trash/purge/` views (empty list; unknown kind → 400 `fields.kind`; reader 403) + tests with a test-only registered kind proving restore needs `d`, purge needs `p` — Source: `docs/13-api.md §7.1`; contracts/api.md §2; data-model.md §6
- [ ] T059 [US6] Web: Settings → Trash page per contracts/ui.md §7 (empty state) — Source: contracts/ui.md §7
- [ ] T060 [US6] `just gen-client` again; commit client changes — Source: `docs/13-api.md §1`

**Checkpoint**: commit `feat: background jobs and trash registry (001 US6)`.

## Phase 8: US5 — Profile and preferences (P3)

**Independent test**: Sepia on `/me` follows the user to another browser; bad timezone refused.

- [ ] T061 [P] [US5] Tests `accounts/tests/test_api_me.py`: PATCH `display_name` (≤ 100), `timezone` (`Mars/Olympus` → 400, `Asia/Kolkata` ok), `preferred_theme`, `editor_prefs` partial merge, `font_size` 40 → 400, unknown key → 400, `email`/`mfa_enabled` read-only; user without TOTP → 403 on PATCH — Source: `docs/domain/01 §1`; data-model.md §2; spec US5
- [ ] T062 [US5] `accounts/services.py::update_me` + `PATCH /me/` (`me_partial_update`) — Source: contracts/api.md §3
- [ ] T063 [US5] Web `/me` per contracts/ui.md §5 (Profile, Appearance with live preview, Time zone combobox, Editor with preview, Security with recovery-code count/show/regenerate, Connected accounts) in `app/(studio)/me/page.tsx` + `features/me/`; `ThemeSwitcher` PATCHes `/me/` when signed in — Source: contracts/ui.md §5; research R9
- [ ] T064 [P] [US5] E2E `e2e/001-us5-profile.spec.ts`: Sepia persists across a new browser context; invalid time zone search shows "No time zone matches."; recovery codes shown after code; `checkA11y()` in 3 themes and 360 px — Source: spec US5; contracts/ui.md §8

**Checkpoint**: commit `feat: profile and preferences (001 US5)`.

## Phase 9: Polish & cross-cutting

- [ ] T065 [P] Doc updates (Constitution X, same PR): `docs/13-api.md` §1 (MFA rule), §5 (codes `slug_taken`, `purge_confirmation_mismatch`, `project_archived`, `mfa_setup_required`; allauth shape note), §6 (jobs row; trash letters; archived lock), §7.1 (`trashed` filter, `purge/`, by-slug note); `docs/domain/01-accounts-projects.md` §1 (`editor_prefs` defaults + merge; MFA required) and §2 (archived lock); `docs/07` §2 (`/` Trash view, `/auth/mfa` setup); `docs/09-ops.md` (env vars, worker `-B`); `docs/08-slice-roadmap.md` 001 Read-first (+ `domain/08 §1`, `domain/03 §1–§2`) ; also: `docs/13-api.md §5` other 4xx (405/406/415/malformed JSON) use `validation_error` with DRF's code; `docs/09-ops.md` Google callback URL `/_allauth/accounts/google/login/callback/`; `docs/domain/03-richtext.md §1` note that TipTap's `link` must not send `target`/`rel` (Slice 003) — Source: spec D1–D6; plan D7–D9; Phase 2 report
- [ ] T066 [P] Devanagari pass: universe "आर्यावर्त" on card, shell h1, settings form — no clipped matras at 360 px (screenshot in validation.md) — Source: constitution V; contracts/ui.md §0
- [ ] T067 Run `qa-security-reviewer` on the diff against Constitution I–X and `checklists/security.md`; fix every BLOCK — Source: `docs/10-agent-team.md`
- [ ] T068 Run `ux-architect` pass/fail audit against contracts/ui.md; fix failures — Source: `docs/10-agent-team.md`
- [ ] T069 Quickstart walk (quickstart.md §3) in the dev VM, timing SC-001 (sign-in → opened new universe < 60 s) and SC-004 (dashboard with 50 universes, first cards < 1 s) for `validation.md`; `just gate` green; then `/slice-wrapup` — Source: quickstart.md; spec SC-001, SC-004; constitution VIII

## Dependencies & order

- Phase 1 → Phase 2 (T013 `User` must exist before any migration that references users; T014 before T015–T019).
- US1 → US2 (dashboard needs the session gate) → US3 (PATCH builds on the project viewset) → US4 → US6 → US5 → Polish. US6's T056–T058 depend only on Phase 2 and may run in parallel with US2–US4 if staffed.
- Within a story: tests → models/services → views → `gen-client` → web → E2E.

## Parallel examples

- Phase 2: T006, T008, T010, T012 (different test files) together; T015, T016 after T014; T023, T024 (web) alongside the API work.
- US2: T035, T036, T038 together; T044 after T042–T043.
- US4: T051 alongside T054's UI skeleton once T052's API shape is in `schema.yml`.

## Implementation strategy

MVP = Phases 1–3 (owner can sign in with two-step codes). Then US2 + US3 make the slice's core acceptance; US4 finishes the acceptance (archive + restore); US6 and US5 complete scope. Commit after each story (`feat: … (001 USx)`), run fast checks (`just api-test`, `just api-lint`, `just web-test`) before each commit.
