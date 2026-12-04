# Research: Slice 001 — Accounts, Auth & Universe Workspace

Each decision names what was chosen, why, and what was rejected. "Sibling" = `malay-online-classes` (same owner, same stack, allauth headless + TOTP in production since its Slice 001/014).

## R1 · allauth version and extras
- **Decision:** `django-allauth[headless,headless-spec,mfa,socialaccount]~=65.21` (the version the sibling runs). Apps: `allauth`, `allauth.account`, `allauth.socialaccount`, `allauth.socialaccount.providers.google`, `allauth.mfa`, `allauth.headless`; in `test` settings also `allauth.socialaccount.providers.dummy` (fake provider for tests). `HEADLESS_ONLY = True`, `HEADLESS_SERVE_SPECIFICATION = True` only when `SERVE_API_SCHEMA` (dev/ci).
- **Why:** pre-approved in `docs/guides/02 §1`; `headless-spec` gives allauth's own OpenAPI document so the web app calls auth through a **generated** client (Constitution I).
- **Rejected:** hand-written fetch calls for auth (untyped, breaks Constitution I); `dj-rest-auth` (not approved, no TOTP).

## R2 · Auth endpoints and the typed auth client
- **Decision:** allauth's browser endpoints stay at `/_allauth/browser/v1/…` (already routed by Caddy in dev and prod). Management command `accounts/management/commands/export_auth_schema.py` writes allauth's spec (sorted JSON) to `packages/api-client/auth.json`; `pnpm --filter @studio/api-client generate` also builds `src/auth.d.ts`; `index.ts` exports `createAuthClient()` (same CSRF middleware as `createStudioClient`). `just gen-client` and the gate's `client-fresh` step include both files.
- **Why:** sibling pattern, proven; drift is caught by `git diff --exit-code -- packages/api-client`.
- **Note:** allauth responses keep allauth's own shape `{status, data, meta, errors:[{code, message, param}]}`; our `{type, code, detail, fields}` shape applies to `/api/v1/` only (Doc issue D7).

## R3 · 401 vs 403 for anonymous callers
- **Decision:** `core/authentication.py::BrowserSessionAuthentication(SessionAuthentication)` overriding `authenticate_header()` → `'Session realm="api"'`. It is the only class in `DEFAULT_AUTHENTICATION_CLASSES`.
- **Why:** plain DRF `SessionAuthentication` has no auth header, so DRF answers anonymous calls with **403**; the spec requires **401** (`docs/13-api.md §5`). Sibling does exactly this.

## R4 · CSRF cookie
- **Decision:** the web app calls `GET /_allauth/browser/v1/config` once on auth pages and before the first unsafe call; it sets the `csrftoken` cookie. Clients read the cookie and send `X-CSRFToken` on non-GET requests (`csrfMiddleware` already exists in `@studio/api-client`). `CSRF_COOKIE_HTTPONLY = False` (Django default), `SESSION_COOKIE_HTTPONLY = True`, `SameSite=Lax`.
- **Why:** sibling pattern; no extra endpoint.

## R5 · Two-step required for every account (Clarification Q1)
- **Decision:**
  - allauth MFA: `MFA_SUPPORTED_TYPES = ["totp", "recovery_codes"]`, `MFA_TOTP_ISSUER = "Story Studio"`, `MFA_RECOVERY_CODE_COUNT = 10`. allauth then asks for a code on **every** sign-in of a user with TOTP, including Google sign-in.
  - Enforcement: DRF default permission `core.permissions.SignedInWithMFA` = authenticated **and** `allauth.mfa.utils.is_mfa_enabled(user, [Authenticator.Type.TOTP])`; otherwise raises `MFASetupRequired` → 403 `{type: "permission_denied", code: "mfa_setup_required"}`. Exempt: `health/` (AllowAny) and `GET /me/` (`IsAuthenticated` only, so the web app can show who is signed in).
  - Turning TOTP off is refused: `accounts/adapters.py::MFAAdapter.can_delete_authenticator(authenticator)` returns `False` for TOTP. There is no self-service "replace authenticator" in this slice (it would need TOTP off for a moment).
  - Lost device: management command `reset_mfa --email` (server only) deletes the user's authenticators.
- **Why:** allauth has no built-in "MFA required" switch; a single permission class enforces it everywhere (including every later slice's viewsets) with one test.
- **Rejected:** Django middleware (would also block allauth's own setup endpoints).

## R6 · Sign-up closed, accounts from the command line
- **Decision:** `ACCOUNT_ADAPTER = "accounts.adapters.AccountAdapter"` with `is_open_for_signup()` → `settings.ALLOW_SIGNUPS` (env, default `False`); `SOCIALACCOUNT_ADAPTER.is_open_for_signup()` → same. `SOCIALACCOUNT_EMAIL_AUTHENTICATION = False` and `…_AUTO_CONNECT = False` (Google only signs into an account that already linked Google; spec edge case). Command `create_user --email --display-name [--password-from-stdin]` creates users; in non-prod settings it also accepts `--totp-secret <base32>` (registers a TOTP authenticator, for E2E and `seed_golden`). `ACCOUNT_LOGIN_METHODS = {"email"}`, `ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*"]`, `ACCOUNT_USER_MODEL_USERNAME_FIELD = None`, `ACCOUNT_EMAIL_VERIFICATION = "none"` (accounts are made by the owner).
- **Rejected:** Django `createsuperuser` (no display name/TOTP, creates staff).

## R7 · Password reset and throttles
- **Decision:** `ACCOUNT_PASSWORD_RESET_BY_CODE_ENABLED = False` (link-based); `HEADLESS_FRONTEND_URLS = {"account_reset_password_from_key": f"{SITE_URL}/auth/reset?key={{key}}", "account_reset_password": f"{SITE_URL}/auth/reset", "socialaccount_login_error": f"{SITE_URL}/auth/login?error=social"}`. `ACCOUNT_PREVENT_ENUMERATION = True`, `ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS = False`. `ACCOUNT_RATE_LIMITS = {"login_failed": "10/15m/key,30/15m/ip", "reset_password": "5/15m/ip,3/15m/key", "reset_password_from_key": "20/15m/ip", "reauthenticate": "10/15m/user"}`; `ALLAUTH_TRUSTED_PROXY_COUNT = 1` (Caddy). allauth answers a throttled call with HTTP 429.
- **Why:** sibling values, tuned for one owner.

## R8 · Sessions
- **Decision:** `SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"`, `SESSION_COOKIE_AGE = 14 days`, `SESSION_SAVE_EVERY_REQUEST = True` (14 days of inactivity), cookie names default. Apps added: `django.contrib.contenttypes`, `django.contrib.auth`, `django.contrib.sessions` (+ `django.contrib.admin`, `django.contrib.messages` only when `ENABLE_ADMIN` is true — dev only; see R12). Middleware: `SessionMiddleware`, `AuthenticationMiddleware`, `allauth.account.middleware.AccountMiddleware` in Django's documented order.

## R9 · Theme sync
- **Decision:** the existing pre-paint script + `localStorage` stays (no flash). After sign-in, the web app reads `preferred_theme` from `GET /me/` and applies it (and writes `localStorage`); `ThemeSwitcher` PATCHes `/me/` when signed in. `User` has no `revision` (not in `docs/domain/01 §1`): `PATCH /me/` is last-write-wins.

## R10 · Slugs
- **Decision:** `projects/slugs.py::slug_from_title(title)` = `django.utils.text.slugify(title)` (ASCII), cut to 60 chars at a hyphen, fallback `"universe"` when empty (e.g. pure Devanagari titles); `unique_slug(owner, base)` appends `-2`, `-3`, … checking `Project.all_objects` (trashed included). Rename: same regex `^[a-z0-9]+(?:-[a-z0-9]+)*$`, max 64, clash → 409 `slug_taken` (`fields.slug`).
- **Rejected:** transliterating Devanagari (needs a new package; slugs are only URLs).

## R11 · Nightly purge and the scheduler
- **Decision:** Celery beat **embedded in the worker** (`celery -A config worker -B …`), schedule in `CELERY_BEAT_SCHEDULE` (`core.tasks.purge_expired_trash` daily 03:30 Asia/Kolkata; `CELERY_TIMEZONE = "Asia/Kolkata"`), schedule file under `/tmp`. The task walks the trash registry (projects in this slice) and purges rows with `deleted_at < now - trash_days` via the same service as manual purge. Purge of a project queues `projects.tasks.delete_project_media(project_id)` with `transaction.on_commit`, which removes `MEDIA_ROOT/<project_id>/` if it exists (path built from the UUID only).
- **Why:** no new container, no new package (`django-celery-beat` rejected), RAM unchanged. Production compose (Slice 012) copies the `-B` flag (noted in `docs/09-ops.md`).

## R12 · Django admin
- **Decision:** `ENABLE_ADMIN` setting: `True` in dev only. Admin login is a password-only Django form that would bypass two-step, so it never runs in CI-built production images (prod settings refuse `ENABLE_ADMIN=True`, added to `guards.py`). Models are registered read-only for debugging (`docs/domain/00 §2`).
- **Rejected:** securing admin through allauth (needs allauth's HTML views, which `HEADLESS_ONLY` turns off).

## R13 · Rich text for `Project.description` (Doc issue D2)
- **Decision:** build `core/richtext.py` now: `EMPTY_DOC`, `validate_doc(doc) -> None` (whole schema of `docs/domain/03-richtext.md §1`, `authorComment` rejected, errors → 422 `richtext_invalid` with the JSON path in `detail`), `to_plain_text(doc) -> str` (§2 rules, NFC). Word count (§3) and Markdown (§4) wait for Slice 003. The settings form sends a doc of `paragraph` nodes built from the text box (blank line = new paragraph; single newline = `hardBreak`); this is shape conversion, not a domain rule.

## R14 · Archived lock (Clarification Q3)
- **Decision:** `ProjectScopedViewSet.initial()` raises `DomainError("project_archived", …, status=409)` for unsafe methods when `self.project.archived_at` is set. The project viewset itself allows only `unarchive`, `DELETE` (trash) and owner `restore`/`purge` on an archived project; `PATCH` → 409 `project_archived`. One shared test helper `assert_archived_blocks_writes(viewset_routes)` for later slices.

## R15 · Idempotent create by client `id`
- **Decision:** `core/views.py::IdempotentCreateMixin.create()`: if `id` in the body and a row with that id exists **in this scope** (project, or owner for `/projects/`), compare the incoming fields with the stored ones (serializer output for the same keys); equal → 200 + object, different → 409 `id_conflict`. Rows outside the scope with that id → 409 `id_conflict` too (never 200, never reveal). Used by `/projects/` now and every scoped create later.

## R16 · Web dependencies
- **Decision:** add `@tanstack/react-query`, `react-hook-form` (pre-approved), the ADR-0014 set (`radix-ui`, `class-variance-authority`, `clsx`, `tailwind-merge`, `tw-animate-css`, `sonner`, `cmdk`), `lucide-react` (pre-approved), and **`uqr`** (new: makes the TOTP QR code as SVG; tiny, no dependencies; sibling uses it). E2E computes TOTP codes with Node's `crypto` in a ~20-line helper `e2e/support/totp.ts` (RFC 6238), so no test package is added.
- API test-only: **`pyotp`** (new dev dependency; computes codes in pytest, sibling uses it).

## R17 · Auth guard in the web app
- **Decision:** `(studio)/layout.tsx` is a server component that fetches `GET /_allauth/browser/v1/auth/session` from the API container with the incoming `cookie` header; 401 → `redirect('/auth/login?next=…')`. Client side, `lib/api.ts` handles 401 (→ login with `next`) and 403 `mfa_setup_required` (→ `/auth/mfa?setup=1`) in one `onResponse` middleware. No Next.js `proxy.ts` (middleware) needed.
