# Validation: 001 Accounts, Auth & Universe Workspace

**Date**: 2026-12-05 · **Branch**: `001-accounts-universe-workspace` · **Measured in**: the dev VM (`home-cloud` S22: 4 vCPU, 8 GiB) and GitHub's PR check.

## Success criteria

| ID | Criterion | Result | Evidence |
|---|---|---|---|
| SC-001 | Sign-in page → opened new universe in < 60 s | ✅ PASS: 3 runs 2375 / 2837 / 2071 ms (median 2.4 s, max 2.8 s), machine time; password + TOTP + dashboard + New universe + Create + Open → shell h1 | one-off Playwright measurement on a production build of 704b29a (script deleted after use) |
| SC-002 | 100% of project endpoints: 401 anonymous, 404 non-member | ✅ PASS: `core/tests/test_route_sweep.py` walks the URL resolver at test time. Anonymous → 401 on every route × method except `health/`. Non-member → identical 404 body for a real, a random and a trashed universe, including unmapped methods. Owner of a trashed universe → 404 except `restore/`/`purge/`. Unmapped methods → 405 in our shape | `just api-test` |
| SC-003 | Every role × resource row used here: one allowed + one denied test | ✅ PASS: `core/tests/test_permissions.py` (whole `ROLE_RULES` table), `projects/tests/test_permissions_projects.py` (4 roles × retrieve, PATCH, DELETE, archive, unarchive, members) | `just api-test` |
| SC-004 | Dashboard with 50 universes: first cards < 1 s, bounded queries | ✅ PASS: warm `goto("/")` → first card 312 / 353 / 228 ms (median 312 ms, max 353 ms); list = 6 queries for 50 universes (asserted, `test_list_query_count_is_bounded`); members list 3 + 3 session queries (asserted) | measurement as SC-001; `just api-test` |
| SC-005 | 0 axe violations on every new screen in 3 themes; keyboard-usable | ✅ PASS: axe in Light, Sepia and Dark on login, code, setup steps 0–2, reset, dashboard (3 views), dialogs, shell, settings, `/me`; 360 × 740 checks (no horizontal scroll, 44 px targets incl. icon-only width) on every screen; focus-return checks after dialogs and card removal | `just web-e2e` (50 passed) |
| SC-006 | Token text pairs ≥ 4.5:1, UI pairs ≥ 3:1 in 3 themes incl. `on-accent` | ✅ PASS: `tests/tokens-contrast.test.ts` | `just web-test` (228 passed) |
| SC-007 | `just gate` passes in the dev VM and in the PR's GitHub check | ✅ dev VM: `GATE 704b29a… PASS total 12m13s` (13/13 steps; e2e 9m38s); GitHub PR #4: first run (5558cde) **FAIL in e2e** with no detail (logs stayed on the runner); after `gate.sh` learned to print failed logs on GitHub, run 47443534049 (e30e1d2) **PASS 12m42s** | `.gate/logs/` |

## Test totals

- **API (pytest):** 1237 passed. ruff, ruff format, mypy (125 files) and `makemigrations --check` are clean, and `spectacular --validate --fail-on-warn` has 0 warnings.
- **Web (Vitest):** 228 passed in 13 files. ESLint (with jsx-a11y), `tsc --noEmit` and Prettier are clean.
- **E2E (Playwright):**
  - Dev server (twice) and a production build at the insecure `http://caddy` origin: 50 passed, 46 skipped by design (each test runs in only one project, desktop or 360 px; `headers.spec` runs only in the gate).
  - The gate: all passed.
- **First gate run (fdacbc9):** FAILED one E2E test. `crypto.randomUUID()` is missing on insecure origins, so "New universe" did nothing at `http://caddy`. The fix is `lib/ids.ts newId()` (704b29a); after it, the gate PASSED.

## Acceptance scenarios

| Story | Result |
|---|---|
| US1 sign-in (scenarios 1–7) | ✅ `e2e/001-us1-sign-in.spec.ts` covers:<ul><li>password + code</li><li>first-time setup with step 0 password</li><li>wrong code; a recovery code works once</li><li>no sign-up</li><li>reset gives the same answer for known/unknown emails</li><li>the 11th wrong password gives 429</li><li>sign-out</li></ul>API: `accounts/tests/test_auth_flows.py`, `test_mfa_required.py`, `test_adapters.py` (5 wrong codes / 5 min, counted before the check) |
| US2 universes | ✅ `e2e/001-us2-universes.spec.ts` covers:<ul><li>create</li><li>second "Aryavarta" → `/projects/aryavarta-2`</li><li>open by click and by URL</li><li>switcher, search</li><li>Devanagari title</li><li>unknown address → "Universe not found"</li></ul> |
| US3 privacy & settings | ✅ `e2e/001-us3-privacy.spec.ts` covers:<ul><li>non-member → not found</li><li>two tabs → "Changed elsewhere", Reload keeps edits, Overwrite with mine</li><li>every field</li><li>address change moves the page</li></ul> |
| US4 archive & trash | ✅ `e2e/001-us4-archive-trash.spec.ts` covers scenarios 1–5, 7 and 8 (reader on "Reader Check"), Undo, and focus after card removal. Nightly purge: `core/tests/test_purge_expired.py` (30 d + 1 s deleted, exactly 30 d kept) |
| US5 profile | ✅ `e2e/001-us5-profile.spec.ts` covers:<ul><li>Sepia follows the account into a new browser</li><li>time zone search and save</li><li>font size limits</li><li>recovery codes shown after a code and regenerated</li></ul> |
| US6 building blocks | ✅ `core/tests/test_jobs.py`, `test_trash.py`, the route sweep, and `core/tests/helpers.py::assert_archived_blocks_writes` for later slices |

**Quickstart §3 walk.** It was done by the automated E2E suite, not by hand. The one step not automated is step 10: the real reset email in Mailpit. The E2E stubs the new-password answer so no real password changes. **Owner:** try "Forgot password?" once in the dev VM and check that the Mailpit link works.

## Devanagari (T066)

"आर्यावर्त" / "भारतवर्ष की कथाएँ" were checked at 360 × 740 in Light, Sepia and Dark on the dashboard card, the shell h1 and Settings → General. Screenshots are in `screenshots/`.
- **With Noto installed:** no clipping and no tofu. The reph, the र्त conjunct, the vowel signs and the chandrabindu are all complete. Rendered fonts: Noto Serif Devanagari (title) and Noto Sans Devanagari (inputs, subtitle).
- **Without a Devanagari font** (`*-no-devanagari-font.png`): Chrome falls back to FreeSans. The text is readable and nothing is clipped, but it renders in a sans font rather than the serif one the CSS asks for.

## Reviews

- **qa-security-reviewer:** BLOCK, then **APPROVE**. The blocker was that an unmapped method gave a 500 for members; it now gives 405, with sweep tests. Follow-ups fixed:
  - wrong codes are counted atomically;
  - an allow-list (plus Secure-cookie and `sslmode` checks) for dev/test-only commands;
  - purge re-reads the row under a lock, and a restore that loses the race gets 404;
  - an unreadable TOTP secret gives 503 `mfa_unavailable`;
  - one email per account;
  - a shared archived-lock helper.
- **ux-architect:** FAIL (5 must-fix), then all fixed:
  - long titles in the switcher;
  - 44 px recovery-codes row;
  - focus after "Unlink Google";
  - inline clipboard errors;
  - time-zone query.

  Its 8 deviations were accepted and recorded in `contracts/ui.md`.
- **Converge:** converged. There were 0 missing or contradicting items. The one unrequested item, the `core/environment.py` production guard, is justified by Constitution VI.

## Constitution re-check

| Principle | Result |
|---|---|
| I. API-first | ✅ All rules (roles, archive lock, purge, revisions, MFA) live in Django services and permissions. The web app calls only the generated clients, except for one documented server-side session `fetch` (research R17). |
| II. Spec Kit slices | ✅ specify → clarify → plan → checklist → tasks → analyze → implement → converge |
| III. Test-first integrity | ✅ revision conflicts, state table, NFC purge, purge boundary, route sweep |
| IV. Text-first craft | ✅ n/a beyond the universe description (rich-text validated server-side) |
| V. Devanagari fidelity | ✅ with device fonts (see the known issue on self-hosting) |
| VI. Private & secure | ✅ ProjectMember scoping, identical 404s, TOTP required, encrypted secrets, throttles, no secrets in logs |
| VII. Lean operations | ✅ no prod infra change; dev web `mem_limit` raised to 2048m (dev only) |
| VIII. The gate is law | ✅ dev VM PASS; GitHub check on the PR |
| IX. Boring technology | ✅ allauth headless, shadcn on Radix (ADR-0014), `uqr`, `cryptography` |
| X. Docs are the contract | ✅ `docs/13-api.md`, `docs/domain/01`, `docs/domain/03`, `docs/07`, `docs/09-ops.md`, `docs/08` and `contracts/ui.md` updated |

## Known issues & follow-ups

1. **Fonts are not self-hosted.** Inter, Literata and Noto Serif/Sans Devanagari are only named in CSS, so the look depends on the device, and a device with no Devanagari font would show boxes. Follow-up: ship subset `woff2` files with `@font-face`. Suggested for Slice 003 (editor), where the Editor "Font" setting must also be real.
2. **Slice 012 go-live items** (in `docs/09-ops.md`):
   - Caddy `handle_response` for `X-Accel-Redirect` (job downloads);
   - narrow `trusted_proxies`;
   - `DJANGO_ALLOWED_HOSTS` must include `api`;
   - back up `MFA_ENCRYPTION_KEY` with the database;
   - sign in right after `create_user`.
3. **Role notes for later slices** (`docs/13-api.md §6`):
   - the illustrator can restore maps through the trash rules (decide at 009);
   - readers must not download exports with secrets, and illustrator exports are comics only (011/012/016).
4. **Dev only:**
   - after hours of hot reload the dev `web` container can still reach its 2 GiB limit; restart it before long E2E runs (`docs/09-ops.md`);
   - API hot reloads during an E2E run cause brief 502s;
   - the local E2E runs at `127.0.0.1` (a secure origin), while the gate uses `http://caddy`. A non-localhost local run would catch secure-origin-only bugs earlier.
5. **E2E flakiness on GitHub, explained and fixed.** GitHub runs of PR #4 failed axe `color-contrast` on 3 tests with blended colours (for example `#e5736b` on a button, `#5c5a58` on a fading-in alert-dialog). axe was reading colours in the middle of theme transitions and dialog animations, and the slower runners caught them. `checkA11y` now waits for finite animations to finish (`waitAnimationsSettled` in `e2e/support/a11y.ts`). The gate now prints the failed step's full log on GitHub (`scripts/gate/gate.sh`).
6. **Google sign-in** is tested with a dummy provider only. It needs real OAuth credentials at go-live (callback `/_allauth/accounts/google/login/callback/`).
