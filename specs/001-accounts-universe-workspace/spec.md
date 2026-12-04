# Feature Specification: Accounts, Auth & Universe Workspace

**Feature Branch**: `001-accounts-universe-workspace`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Slice 001 · Accounts, Auth & Universe Workspace (+ core building blocks): the owner signs in securely and creates, opens, edits, archives and trashes universes; all shared backend building blocks exist." (`bash scripts/slice-brief.sh 001`)

## Source Documents *(mandatory — Story Studio Constitution X)*

| Document | Sections implemented in this slice |
|---|---|
| `docs/08-slice-roadmap.md` | §001 (goal, scope, out, acceptance) |
| `.specify/memory/constitution.md` | I (API-first), III (test-first), VI (private by default), X (docs are the contract) |
| `docs/domain/00-conventions.md` | §1 (apps `core`, `accounts`, `projects`), §2 (app file layout), §3 (base models), §4 (field vocabulary), §5 (soft delete, trash, restore, purge), §6 (ordering), §7 (revision), §9 (exactly-one-of), §10 (validation layers), §11 (indexes), §12 (not allowed) |
| `docs/domain/01-accounts-projects.md` | §1 `User`, §2 `Project`, §3 `ProjectMember`, §4 access rules, §5 delete rules |
| `docs/domain/08-jobs-exports-imports.md` | §1 `BackgroundJob` (model + job endpoints only) — see Doc issue D1 |
| `docs/domain/03-richtext.md` | §1 allowed schema, §2 plain-text projection (for `Project.description`) — see Doc issue D2 |
| `docs/13-api.md` | §1 basics, §2 lists & pagination, §3 writes, §4 concurrency, §5 errors, §6 permission matrix, §7.1 endpoints |
| `docs/07-ui-and-information-architecture.md` | §2 (rows for 001: `/auth/*`, `/`, `/me`, `/projects/[slug]/settings/*`), §3 (shell), §5 (tokens), §7 (screen states), §8 (accessibility) |
| `docs/guides/02-backend-playbook.md` | §1 (allowed packages), §3 (shared pieces), §4 (rules of thumb), §5 (test recipe) |
| `docs/guides/03-frontend-playbook.md` | §2 (folder layout), §2.1 (shadcn primitives), §3 (API access), §4 (revision in forms), §8 (UI states), §9 (tests) |
| `docs/guides/04-testing-and-golden-universe.md` | §1 (what every slice tests), §2 (builder + `seed_golden`), §3.1 first bullet (universe "Aryavarta", slug `aryavarta`, language `en`) |
| `docs/adr/0014-shadcn-ui-primitives.md` | Decisions 1–5 |

## Clarifications

### Session 2026-12-04
- Q: Must every account use authenticator (TOTP) codes to sign in? → A: Required for all accounts; a user without an authenticator is sent to set one up at first sign-in and can use nothing else until done.
- Q: Where do deleted universes go? → A: To a Trash view on the dashboard for 30 days (restore, or delete forever by typing the title); after 30 days they are deleted forever automatically.
- Q: Is an archived universe locked by the server, not just the UI? → A: Yes. The server refuses every change inside an archived universe (409 `project_archived`) except unarchive and move to Trash.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The owner signs in securely (Priority: P1)

The owner opens the studio, signs in with email and password (or with Google), enters a code from their authenticator app, and lands on their Universes dashboard. They can sign out, and reset a forgotten password by email. Nobody can create an account from the sign-in page; accounts are created by the owner on the server.

**Why this priority**: Nothing in the studio is reachable without it, and every universe is private.

**Independent Test**: Create an owner account with the server command, sign in with password + authenticator code in the browser, see the (empty) dashboard, sign out, and confirm the dashboard now sends you back to sign-in.

**Acceptance Scenarios**:

1. **Given** an owner account with two-step codes set up, **When** they enter the right email and password, **Then** they are asked for a 6-digit code, and after a correct code they see the Universes dashboard.
2. **Given** a new account with no authenticator yet, **When** it signs in with the right password, **Then** it is sent to set up an authenticator (QR code + first code + recovery codes shown once) and every other page and project API answers "set up two-step sign-in first" (403 `mfa_setup_required`) until that is done.
3. **Given** the code step, **When** they enter a wrong code, **Then** they see a plain error and stay on the code step; a recovery code also works once.
4. **Given** the sign-in page, **When** anyone looks for a "create account" option or calls the sign-up API, **Then** there is none and the API refuses (signups closed).
5. **Given** a forgotten password, **When** the owner asks for a reset, **Then** an email with a reset link arrives (dev: Mailpit) and the link sets a new password; asking for an unknown email shows the same message (no account fishing).
6. **Given** repeated wrong passwords, **When** the limit is hit, **Then** further tries get "Too many attempts, try again later" (HTTP 429, `rate_limited`).
7. **Given** a signed-in owner, **When** they sign out, **Then** the session ends and any studio page sends them to `/auth/login`.

---

### User Story 2 - The owner creates and opens a universe (Priority: P1)

From the dashboard the owner clicks **New universe**, types "Aryavarta", and the universe appears as a card. Clicking the card opens the universe at its own address (`/projects/aryavarta`), inside the studio shell.

**Why this priority**: It is the first thing a writer does and the container for every later slice.

**Independent Test**: Signed-in owner creates "Aryavarta", sees the card, opens it by URL and by click, and reloads the page at that URL.

**Acceptance Scenarios**:

1. **Given** an empty dashboard, **When** the owner creates "Aryavarta", **Then** a card "Aryavarta" appears, the universe address is `/projects/aryavarta`, and the owner is its only member with role `owner`.
2. **Given** the owner already has a universe with slug `aryavarta` (also a trashed one), **When** they create another "Aryavarta", **Then** the new one gets slug `aryavarta-2`.
3. **Given** a universe, **When** the owner opens `/projects/aryavarta` directly, **Then** the studio shell loads that universe (nav items for unbuilt slices are hidden).
4. **Given** the dashboard, **When** the owner types in the search box, **Then** only universes whose title matches are shown.
5. **Given** a create request sent twice with the same client `id` (network retry), **Then** only one universe exists and the second call returns 200 with it.

---

### User Story 3 - Private by default: roles, errors and conflicts (Priority: P1)

Every universe is visible only to its members. People who are not signed in get "please sign in"; signed-in people who are not members are told the universe does not exist; members can do only what their role allows. Errors always come back in one shape, and two tabs editing the same universe never silently overwrite each other.

**Why this priority**: Constitution VI — privacy is enforced from this slice on; every later slice reuses these rules.

**Independent Test**: API tests only: anonymous, non-member, and each role (owner, editor, illustrator, reader) against every project endpoint; error-shape tests; a stale-revision update.

**Acceptance Scenarios**:

1. **Given** no session, **When** any `/api/v1/` endpoint except `health/` is called, **Then** the answer is 401 `not_authenticated`.
2. **Given** a second user who is not a member of "Aryavarta", **When** they call its detail, by-slug, members, trash or jobs endpoints, **Then** every answer is 404 `not_found` (same as a random id).
3. **Given** each role, **When** it tries each action in the permission matrix rows built in this slice, **Then** allowed actions succeed and denied ones get 403 `permission_denied` (one allowed + one denied test per role per resource key).
4. **Given** two tabs that loaded "Aryavarta" at revision 3, **When** tab A saves a new subtitle and tab B then saves a new title with revision 3, **Then** tab B gets 409 `revision_conflict` with the current universe, and the UI offers "Reload (your edits are kept in the form)" or "Overwrite with mine".
5. **Given** any bad input, **When** the API rejects it, **Then** the body has `type`, `code`, `detail` and (for field problems) `fields`.

---

### User Story 4 - The owner edits, archives, restores and trashes a universe (Priority: P2)

In the universe's Settings → General the owner edits title, subtitle, description, genres, address (slug) and default language. They can archive a finished universe (it leaves the main dashboard list and becomes read-only), bring it back, move it to Trash, and restore it from Trash.

**Why this priority**: Part of the slice acceptance (archive + restore), but the studio is usable without it.

**Independent Test**: Edit fields, archive "Aryavarta" (gone from the main list, shown under "Archived", read-only), unarchive, trash it, restore it.

**Acceptance Scenarios**:

1. **Given** "Aryavarta", **When** the owner changes the subtitle and saves, **Then** the new subtitle shows on the card and the revision goes up by 1.
2. **Given** "Aryavarta", **When** the owner archives it, **Then** it disappears from the main list, appears under the "Archived" filter with an "Archived" badge, and its pages show a read-only notice with edit controls hidden.
3. **Given** an archived universe, **When** the owner chooses "Unarchive", **Then** it is back in the main list and editable.
4. **Given** "Aryavarta", **When** the owner moves it to Trash (confirm dialog), **Then** it vanishes from the main list and its URL shows "not found", and it appears in the dashboard's **Trash** view with the date it will be deleted forever (30 days later); **When** they restore it, **Then** it returns unchanged (same slug, same data).
5. **Given** a trashed universe, **When** the owner deletes it forever by typing its exact title, **Then** it and everything in it are gone for good; a wrong title is refused (`purge_confirmation_mismatch`).
6. **Given** a universe trashed more than 30 days ago, **When** the nightly clean-up runs, **Then** it is deleted forever; one trashed 29 days ago stays.
7. **Given** an archived universe, **When** anyone (even the owner, even from an old open tab) tries to change it, **Then** the server refuses with 409 `project_archived`; unarchive and move-to-Trash still work.
8. **Given** an editor/illustrator/reader, **Then** they never see archive, trash, restore or delete-forever controls, and the API returns 403 if called.
9. **Given** the per-universe Trash page, **Then** it lists trashed items of the kinds registered so far (none in this slice) with an empty state.

---

### User Story 5 - Profile and preferences (Priority: P3)

On `/me` the owner sets their display name, theme (Light/Sepia/Dark), timezone and writing-editor preferences, manages two-step sign-in (see/regenerate recovery codes; it cannot be turned off; a lost phone is fixed with a recovery code or the server's `reset_mfa` command) and links or unlinks Google.

**Why this priority**: Comfort and security settings; defaults work without it.

**Independent Test**: Change theme to Sepia on `/me`, sign out, sign in on a fresh browser: Sepia is applied; set an invalid timezone: refused with a field error.

**Acceptance Scenarios**:

1. **Given** `/me`, **When** the owner picks Sepia, **Then** the page switches at once and the choice is saved to their profile (it follows them to another browser).
2. **Given** `/me`, **When** they set timezone "Mars/Olympus", **Then** they get a field error; "Asia/Kolkata" is accepted.
3. **Given** editor preferences, **When** font size 40 or an unknown key is sent, **Then** it is refused with a field error; 18 is accepted.
4. **Given** a signed-in owner, **When** they view recovery codes, **Then** they can see and regenerate them after re-entering a code.

---

### User Story 6 - Shared building blocks for every later slice (Priority: P2)

Implementers of later slices find ready, tested building blocks: base models (ids, timestamps, soft delete, revision, project scope), the exactly-one-of constraint helper, gap ordering, the revision-checked update, the one error shape, the project-scoped view base with role table, cursor pagination, background jobs, factories and test fixtures, a golden-universe builder that creates "Aryavarta", and the shared UI primitives restyled to our tokens.

**Why this priority**: Slices 002–016 depend on these; building them once avoids drift.

**Independent Test**: Unit tests for each helper; `seed_golden` creates "Aryavarta"; the token contrast and `ui-classes` guard tests pass.

**Acceptance Scenarios**:

1. **Given** siblings at 1024 and 1025, **When** an item is placed between them, **Then** all siblings are renumbered to 1024, 2048, … and the move succeeds.
2. **Given** `exactly_one("a","b","c")`, **Then** a row with zero or two targets is rejected by the database.
3. **Given** `build_golden_universe(owner)`, **Then** universe "Aryavarta" (slug `aryavarta`, language `en`) exists, created through the service, and `just seed-golden` does the same from the command line.
4. **Given** a background job of another universe, **When** a member of this universe asks for it by id, **Then** 404.
5. **Given** any component under `components/ui/`, **Then** it uses only token colours (no shadcn default colour classes, no `dark:`), and every new screen passes the `axe` check.

### Edge Cases

- Slug clash on create or rename (including with trashed universes of the same owner): create auto-suffixes (`-2`, `-3`, …); a rename to a taken slug is refused with a field error on `slug`.
- Title with only Devanagari (e.g. "आर्यावर्त"): slug generation yields an empty ASCII slug → fallback `universe`, `universe-2`, … (slug stays `[a-z0-9-]`).
- `enabled_modules` containing `film` → 422 `module_not_available`; unknown module → 400 field error; empty list → 400.
- PATCH without `revision` → 400 `revision_required`.
- Archived universe: every change is refused with 409 `project_archived` (also for nested resources in later slices); unarchive and trash still allowed for the owner. Restoring a trashed universe that was archived keeps it archived.
- Trashed universe: not in any list except the owner's trashed view; detail, by-slug and nested endpoints → 404; only restore/purge reach it.
- Purge with the wrong typed title → refused, nothing deleted.
- Session expires mid-form: next API call gets 401 → UI sends the user to sign-in and returns them to the same page after.
- Theme flash: the saved theme is applied before the first paint (existing pre-paint script), then synced from the profile after sign-in.
- The owner `ProjectMember` row and `Project.owner` never disagree (service-enforced, tested); removing the last owner → `last_owner`.
- Same client `id` re-sent with different content → 409 `id_conflict`.
- Google sign-in also asks for the authenticator code (two-step applies to every sign-in method).
- Lost authenticator: the owner signs in with a recovery code; if those are lost too, a server command resets two-step for that account (it must then set up again).
- Google sign-in for an email that has no account → refused (signups closed); for an existing account's email → signs into that account only after the account has linked Google (no silent auto-link).

## Requirements *(mandatory)*

### Functional Requirements

**Accounts & sign-in**
- **FR-001**: The system MUST use a custom `User` (UUID id, `email` unique and stored lowercase as login, `display_name`, `timezone` default `Asia/Kolkata` validated as an IANA name, `preferred_theme` light/sepia/dark, `editor_prefs` with the exact documented shape and ranges, unknown keys rejected). *(Source: `docs/domain/01-accounts-projects.md §1`)*
- **FR-002**: Sign-in MUST use the allauth headless **browser** session (cookie + CSRF header); no tokens in browser storage. *(Source: `docs/13-api.md §1`; `docs/domain/01-accounts-projects.md §1`)*
- **FR-003**: Sign-in methods: email + password, Google, and authenticator-app codes (TOTP) with recovery codes. Two-step codes are **required for every account and every sign-in method**: until a user has an authenticator, all `/api/v1/` endpoints except `/me/` (read) and `health/` answer 403 `mfa_setup_required` and the web app sends them to setup. Public sign-up MUST be closed (`ALLOW_SIGNUPS=false`); accounts are created with a server management command. *(Source: `docs/08-slice-roadmap.md §001`; constitution VI)*
- **FR-004**: Password reset by email MUST work and MUST NOT reveal whether an email has an account. *(Source: `docs/07-ui-and-information-architecture.md §2` (`/auth/reset`))*
- **FR-005**: Repeated failed sign-ins MUST be throttled and answered with 429 `rate_limited` in the standard error shape. *(Source: `docs/13-api.md §5`)*
- **FR-005a**: Wrong two-step codes (authenticator or recovery) MUST be throttled per account: at most 5 wrong codes in 5 minutes, then 429 until the window passes (allauth's built-in limit if it has one for 2FA, otherwise our own counter in the MFA adapter). *(Source: `docs/13-api.md §5` (429 login throttles); checklist security CHK003)*
- **FR-005b**: A password reset ends every other session of that account (Django's session-hash check). Signing in with a recovery code uses it up; `/me` shows "{n} of 10 recovery codes left" and warns when 2 or fewer remain. *(Source: constitution VI; checklist CHK004–CHK005)*
- **FR-005c**: Every account has a password (accounts are made by `create_user`, which requires one), so unlinking Google never locks anyone out. *(Source: checklist CHK011)*
- **FR-006**: `GET/PATCH /me/` MUST return/update display name, theme, timezone and `editor_prefs`; the web app applies the saved theme on sign-in. *(Source: `docs/13-api.md §7.1`; `docs/domain/01-accounts-projects.md §1`)*

**Universes**
- **FR-010**: `Project` MUST have exactly the documented fields (owner, slug unique per owner, title, subtitle, `description` rich, genres tags, `enabled_modules` default `["novel"]`, `default_language` default `en`, `settings` with the documented shape and defaults, `archived_at`, `deleted_at`, timestamps, `revision`). `cover_asset` is NOT added (Slice 006). *(Source: `docs/domain/01-accounts-projects.md §2`)*
- **FR-011**: `create_project` MUST create the Project and its `owner` ProjectMember in one transaction; it is the only way to create a universe (API, golden builder, tests). Later slices add their seeding steps to it. *(Source: `docs/domain/01-accounts-projects.md §2`)*
- **FR-012**: Slug: generated from the title as lowercase `[a-z0-9-]`, max 64, auto-suffixed on clash with any of the owner's universes (trashed included); editable; a taken slug on rename is refused. *(Source: `docs/domain/01-accounts-projects.md §2`)*
- **FR-013**: `ProjectMember` MUST have project, user, role (owner/editor/illustrator/reader), `invited_by`, `created_at`, unique (project, user), and at most one `owner` per project (partial unique constraint). *(Source: `docs/domain/01-accounts-projects.md §3`)*
- **FR-014**: Endpoints of `docs/13-api.md §7.1`: `GET/POST /projects/` (filters `archived`, `q`; cursor-paginated), `GET /projects/by-slug/{slug}/`, `GET/PATCH/DELETE /projects/{p}/`, `POST …/archive/`, `…/unarchive/`, `…/restore/`, `GET …/members/` (array), `GET …/trash/`, `POST …/trash/restore/`, `POST …/trash/purge/`, `GET …/jobs/{id}/`, `GET …/jobs/{id}/download/`, `POST …/jobs/{id}/cancel/`. *(Source: `docs/13-api.md §7.1`)*
- **FR-015**: `enabled_modules` accepts only `novel`, `comic`, `film`; `film` is refused with 422 `module_not_available`. *(Source: `docs/domain/01-accounts-projects.md §2`; `docs/13-api.md §5`)*
- **FR-016**: Archive sets `archived_at`; archived universes are hidden from the default list, listed with `archived=true`, and shown read-only. The server refuses every write inside an archived universe with 409 `project_archived`, except `unarchive/` and DELETE (trash); `ProjectScopedViewSet` enforces this for every later slice too. *(Source: `docs/domain/01-accounts-projects.md §2`; `docs/07-ui-and-information-architecture.md §7`; Clarification 2026-12-04)*
- **FR-017**: DELETE = soft delete (`deleted_at`), children untouched; restore clears it; purge (owner only, typed exact title) hard-deletes with cascade and queues removal of the universe's media folder; universes trashed longer than `settings.trash_days` (30) are purged nightly. The owner's trashed universes are listed with `GET /projects/?trashed=true` (shown in a dashboard Trash view with their purge date); purge is `POST /projects/{p}/purge/` `{confirm_title}`. *(Source: `docs/domain/00-conventions.md §5`; `docs/domain/01-accounts-projects.md §5`; Clarification 2026-12-04)*
- **FR-017a**: Purge boundaries: nightly purge removes universes with `deleted_at` **strictly earlier** than now minus `trash_days` days (UTC). Typed-title check compares NFC-normalised strings exactly (case- and space-sensitive, no trimming). Media-folder deletion runs after the database commit, retries 3 times, logs failures, and never blocks the purge (the rows are already gone, so nothing stays reachable). *(Source: `docs/domain/01-accounts-projects.md §5`; checklist CHK026–CHK028)*
- **FR-018**: Per-universe Trash endpoints MUST use a registry of trashable kinds that later slices add to; in this slice the registry is empty and the list returns `[]`. *(Source: `docs/08-slice-roadmap.md §001`; `docs/13-api.md §7.1`)*

**Shared rules (core)**
- **FR-020**: Abstract base models exactly as documented (`UUIDModel`, `TimestampedModel`, `SoftDeleteModel` with `objects`/`all_objects`, `RevisionedModel`, `ProjectScopedModel`). *(Source: `docs/domain/00-conventions.md §3`)*
- **FR-021**: `core.constraints.exactly_one()`, `core.ordering.place()` with `ORDER_GAP = 1024` and renumber-and-retry, and `core.revision.update_with_revision()` raising `RevisionConflict`, each unit-tested. *(Source: `docs/domain/00-conventions.md §6, §7, §9`)*
- **FR-022**: One error handler producing `{type, code, detail, fields}` for 400/401/403/404/409/413/422/429/500, with 409 `revision_conflict` carrying `current`; `DomainError(code, detail, field)` for service rules; `IntegrityError` never reaches the client. *(Source: `docs/13-api.md §4, §5`; `docs/domain/00-conventions.md §10`)*
- **FR-023**: `ProjectScopedViewSet` loads the project from the URL, returns 404 for non-members and trashed universes, filters querysets by project, supports idempotent create by client `id` (200 same / 409 `id_conflict`), and checks `ROLE_RULES` via `ProjectRolePermission` with a `permission_resource` key per viewset. *(Source: `docs/13-api.md §1, §6`; `docs/domain/01-accounts-projects.md §4`; `docs/guides/02-backend-playbook.md §3`)*
- **FR-024**: `ROLE_RULES` MUST encode the full permission matrix of `docs/13-api.md §6` (all rows, so later slices only register viewsets), with parametrized tests for the rows used in this slice. *(Source: `docs/13-api.md §6`)*
- **FR-025**: Cursor pagination default 50, max 200, `{results, next, previous}`. *(Source: `docs/13-api.md §2`)*
- **FR-026**: `BackgroundJob` model with the documented fields and statuses, plus get/cancel/download endpoints scoped to the project (download streams via the private internal route only). No job kinds run in this slice. *(Source: `docs/domain/08-jobs-exports-imports.md §1`; `docs/13-api.md §7.1`)*
- **FR-027**: All `/api/v1/` endpoints except `health/` require sign-in; every view has `@extend_schema` with `operation_id` `<resource>_<action>` and the app tag; the generated client is regenerated. *(Source: `docs/13-api.md §1`)*
- **FR-027a**: Not-found answers are identical (same status, same body) for "does not exist", "not a member" and "trashed". Member lists show each member's display name and email to every member of that universe (collaborators need to recognise each other; non-members see nothing). *(Source: `docs/13-api.md §6`; `docs/domain/01 §4`; checklist CHK015, CHK019)*
- **FR-028**: Factories for every model, fixtures `api_client_for(user)`, `project_factory`, `member(project, role)`, golden builder `build_golden_universe(owner)` creating "Aryavarta" via `create_project`, and `seed_golden` command. *(Source: `docs/guides/02-backend-playbook.md §3, §5`; `docs/guides/04-testing-and-golden-universe.md §2, §3.1`)*

**Web app**
- **FR-030**: Screens: `/auth/login`, `/auth/mfa`, `/auth/reset`, Universes dashboard `/` (cards: title, subtitle, genres, last edited; "New universe"; archived filter; search), `/me`, `/projects/[slug]` shell, `/projects/[slug]/settings/general` and `/settings/trash`. Card fields and nav items of unbuilt slices are hidden. *(Source: `docs/07-ui-and-information-architecture.md §2, §3`)*
- **FR-031**: Every screen handles loading (skeletons), empty, error (API `detail` + retry), offline banner, and read-only (archived universe or reader role: controls hidden). *(Source: `docs/07-ui-and-information-architecture.md §7`; `docs/guides/03-frontend-playbook.md §8`)*
- **FR-032**: Edit forms send the loaded `revision`; on 409 show "Changed elsewhere — [Reload] (your edits are kept in the form) [Overwrite with mine]". *(Source: `docs/guides/03-frontend-playbook.md §4`)*
- **FR-033**: Shared primitives from shadcn/ui restyled per playbook §2.1: `components.json`, `cn()`, tokens `--on-accent` and `--scrim` with the documented values and contrast tests, `tw-animate-css`, reduced-motion rule, `ui-classes` guard test. *(Source: `docs/adr/0014-shadcn-ui-primitives.md`; `docs/guides/03-frontend-playbook.md §2.1`)*
- **FR-034**: WCAG 2.2 AA: keyboard-only use of every screen, visible focus, `axe` check in Playwright for each new screen; tap targets ≥ 44 px below 1024 px. *(Source: `docs/07-ui-and-information-architecture.md §3, §8`)*

### Key Entities

- **User**: a person who can sign in; holds display name, theme, timezone, editor preferences. Sign-in secrets (password, TOTP, Google link) live in the auth library's own tables.
- **Universe (Project)**: one creative world owned by one user; has slug, title, subtitle, description, genres, enabled modules, default language, settings, archived/trashed state and a revision.
- **Member (ProjectMember)**: a user's role in a universe (owner/editor/illustrator/reader); exactly one owner.
- **Background job**: a long task's record (kind, status, progress, params, result, output file, expiry), scoped to a universe.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The owner goes from the sign-in page to an opened new universe "Aryavarta" (password + code + create + open) in under 60 seconds on first try.
- **SC-002**: 100% of project endpoints answer 401 to anonymous callers and 404 to signed-in non-members (enumerated test over every route).
- **SC-003**: Every role × resource row used in this slice has one allowed and one denied automated test; all pass.
- **SC-004**: Dashboard with 50 universes shows its first cards in under 1 second on the dev VM, with a bounded number of database queries (asserted).
- **SC-005**: Zero `axe` violations on every new screen in Light, Sepia and Dark; every screen fully usable by keyboard.
- **SC-006**: All token text pairs ≥ 4.5:1 and UI pairs ≥ 3:1 in all three themes, including the new `on-accent` pairs.
- **SC-007**: `just gate` passes in the dev VM and in the PR's GitHub check.

## Assumptions

- **Accounts are made on the server**: a management command (`create_user --email … --display-name …`) creates the owner and any test users; no invite flow until Slice 013.
- **Google sign-in** is built and tested against a fake provider in tests. It needs a free Google OAuth client (no card) that the owner creates before go-live (Slice 012); until its keys are set, the Google button is hidden.
- **Email**: dev uses Mailpit; the production mail sender is chosen at go-live (Slice 012).
- **Sessions** last 14 days of inactivity; signing out ends them.
- **Login throttling** uses allauth's built-in rate limits, mapped to 429 `rate_limited`.
- **Description editing**: in this slice the universe description is edited as plain paragraphs (a multi-line box); the rich editor arrives with Slice 003 (see D2).
- **Settings tabs** in this slice: General and Trash only; Modules, Calendars, Entity types and Members tabs appear with their slices (002+, 007, 004, 013).
- **Nightly purge** runs as a scheduled task inside the existing worker container (no new container; RAM budget unchanged).

## Open Questions & Doc Issues *(Story Studio)*

### Questions for the owner
- Q1–Q3 resolved 2026-12-04 (see Clarifications): two-step required for all; universe Trash for 30 days; archived universes locked by the server.

### Doc issues (planner fixes the docs in this PR)
- **D1** — `BackgroundJob` is in Slice 001 scope (`docs/08 §001`) and its endpoints in `docs/13-api.md §7.1`, but `docs/domain/08-jobs-exports-imports.md §1` is not in the Read-first list. Fix: add `docs/domain/08-jobs-exports-imports.md §1` to the 001 Read-first list.
- **D2** — `Project.description` is `rich` (`docs/domain/01 §2`), which needs `core.richtext` (schema check + `to_plain_text`, `docs/domain/03-richtext.md §1–§2`) — listed as a 000/001 shared piece in `docs/guides/02-backend-playbook.md §3` but not in the 001 Read-first list. Fix (recommended): build `core.richtext.validate_doc()` and `to_plain_text()` now per `03-richtext.md §1–§2`, add those sections to the 001 Read-first list; the web app sends a document of plain paragraphs until the editor exists (Slice 003). Word count (§3) stays in Slice 003.
- **D3** — New stable error codes for `docs/13-api.md §5`: `slug_taken` (rename to a used slug), `purge_confirmation_mismatch` (typed title wrong), `project_archived` (409, write inside an archived universe), `mfa_setup_required` (403, account without an authenticator). Also add the rule "writes inside an archived universe → 409 `project_archived`" to `docs/domain/01-accounts-projects.md §2` and `docs/13-api.md §6`.
- **D4** — `GET /projects/by-slug/{slug}/`: slugs are unique per owner, so once invites exist (Slice 013) a member could see two universes with the same slug. In this slice only owners exist, so it resolves among universes where the user is a member, preferring one they own. Slice 013 must revisit (note added to `docs/13-api.md §7.1`).
- **D5** — Add to `docs/13-api.md §7.1`: `trashed=true` filter on `GET /projects/` (only universes the user owns) and `POST /projects/{p}/purge/` `{confirm_title}` (owner). Add the dashboard Trash view to `docs/07 §2` (`/` row) and the two-step setup step to the `/auth/mfa` row.
- **D6** — Two-step required for all (Clarification): add to `docs/domain/01-accounts-projects.md §1` and `docs/13-api.md §1` the rule "no authenticator → 403 `mfa_setup_required` everywhere except `/me/` read, `health/` and allauth setup endpoints".
