# Quickstart & Validation: Slice 001

All commands run **inside the dev VM** (`sudo hc-dev exec studio-malay-online-classes -- just <recipe>`), never on the server host (`docs/09-ops.md §3.A`).

## 1. Start and migrate
```bash
just dev-up                  # stack incl. worker with embedded beat (-B)
just migrate                 # accounts/0001, projects/0001, core/0002 (BackgroundJob)
```

## 2. Create the owner and a second user
```bash
just manage create_user --email owner@studio.test --display-name "Owner"      # new recipe; asks for a password
just manage create_user --email second@studio.test --display-name "Second"
just seed-golden owner@studio.test             # universe "Aryavarta" (slug aryavarta)
```
(`--totp-secret <base32>` is accepted in dev/test only, for scripted sign-in.)

## 3. Walk the acceptance (browser at the dev VM URL)
1. `/` → redirected to `/auth/login`. No sign-up link anywhere.
2. Sign in as owner → forced to `/auth/mfa?setup=1` → scan QR → enter code → save recovery codes → dashboard.
3. Sign out, sign in again → asked for a code → dashboard shows "Aryavarta".
4. New universe "Aryavarta" → second card, URL `/projects/aryavarta-2`.
5. Card menu → Archive → gone from Active, shown under Archived with badge; open it → read-only notice; Unarchive.
6. Settings → General: change subtitle in two tabs → second save shows "Changed elsewhere".
7. Move to Trash → Trash view shows "Deletes forever on <date>" → Restore.
8. In a private window sign in as `second@studio.test` (set up TOTP) → `/projects/aryavarta` shows "not found".
9. `/me` → Sepia → applies at once; sign in from another browser → Sepia.
10. Mailpit (`:8125`): "Forgot password?" sends a reset link that works.

## 4. Automated checks
```bash
just api-test                         # pytest (route sweep, roles, services, helpers, auth flows)
just api-lint && just migrations-check
just gen-client                       # schema.yml + auth.json + .d.ts; commit any change
just web-test                         # Vitest incl. tokens contrast, ui-classes, no-raw-hex
just web-e2e                          # Playwright 001-us1 … 001-us6 with axe in 3 themes
just gate                             # everything, clean copy of HEAD
```
Expected: all green; record numbers in `validation.md` (query counts, timings, axe results).
