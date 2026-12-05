# UI Contract: Slice 001 (written by `ux-architect`, reconciled with plan/research)

> Sources: `docs/07-ui-and-information-architecture.md` §1–§3, §5, §7, §8 · `docs/guides/03-frontend-playbook.md` §2, §2.1, §4, §8 · `docs/adr/0014-shadcn-ui-primitives.md` · `spec.md` (incl. Clarifications 2026-12-04). Follow literally; if anything here clashes with those docs, stop and ask. Copy is final (exact strings, sentence case).

## 0. Global rules (all screens)

**Primitives to add in 001** (`pnpm dlx shadcn@latest add …`, then restyle by hand per playbook §2.1): `button`, `input`, `label`, `textarea`, `checkbox`, `switch`, `radio-group`, `select`, `dialog`, `alert-dialog`, `dropdown-menu`, `popover`, `command`, `tabs`, `sonner`, `skeleton`, `separator`, `badge`. Not in 001: `tooltip`, `context-menu`, `scroll-area`.
**Our components** (`components/ui/`, PascalCase): `EmptyState({message, action?})`; `ErrorState({error, onRetry})` (a `role="alert"` paragraph showing `error.detail` + button "Try again"); `OfflineBanner`; `ReadOnlyNotice({message, action?})`; `ThemeSwitcher` (export its `applyTheme(theme)` for reuse by `/me` and the session sync). `ThemeSwitcher` appears on auth pages only; it applies at once, saves to `localStorage` and, when a session exists, also PATCHes `preferred_theme` ignoring failure; after sign-in the profile's saved theme wins.
**Feature components:** `features/auth/*`, `features/universes/*` (`UniverseCard`, `NewUniverseDialog`, `GenresInput`, `ProjectGeneralForm`), `features/me/*`, `components/shell/*` (`AppHeader`, `StudioShell`, `TopBar`, `UniverseSwitcher`, `MeMenu`, `Binder`, `Inspector`).

**QR code:** `uqr` (plan "New Dependencies"): `renderSVG(totp_url, { border: 2, blackColor: QR_COLORS.dark, whiteColor: QR_COLORS.light })`. QR codes must be black on white in every theme or phone scanners fail: add `export const QR_COLORS = { dark: "#000000", light: "#ffffff" }` to `src/styles/tokens.ts` (a token file, so the no-raw-hex guard still passes).

**Sizing:** controls `min-h-11` (44 px) below 1024 px, `lg:min-h-9` from 1024 px. Icon-only buttons `size-11 lg:size-9`, always with `aria-label`. Focus ring = the global `:focus-visible` rule; never remove it. Switches keep the small painted track and reach 44 px with transparent padding (`box-content p-[13px] bg-clip-content`).

**Typography:** UI text `font-sans`. User content (universe title, subtitle, description, genres) gets `lang={project.default_language}`. Headings `leading-normal` (1.5) or more; description paragraphs `leading-[1.75]`. No fixed height on any element holding content; use `break-words`. `line-clamp-2` only on card subtitles (≥ 1.5 line height). Test with title "आर्यावर्त": no clipped matras.

**Forms:** `react-hook-form`.
- Every field has a `<Label htmlFor>`; help text and errors linked with `aria-describedby`; invalid fields `aria-invalid="true"`.
- Field errors come from `ApiError.fields[name]` (first message), shown under the field in `text-conflict-error`.
- Non-field errors: inline `role="alert"` block above the buttons, text = API `detail`.
- After a failed submit, focus the first invalid field.
- The submit button reads "Saving…" while pending and is not disabled.

**Network failure** (no response), inline: "Could not reach the server. Check your connection and try again."

**Toasts:** `<Toaster position="bottom-right" />` from `components/ui/sonner.tsx`, mounted once in `src/app/layout.tsx`. Toasts are for success and Undo only — never the only place an error appears (a failed clipboard copy also shows an inline `role="alert"` next to its button). Duration 5 s; 8 s with an Undo action.

**Global 401:** one handler in `lib/api.ts` (used by the `QueryCache` and `MutationCache` `onError`): on `status === 401` → `router.replace("/auth/login?next=" + encodeURIComponent(pathname + search))`. Unsaved form values are lost (accepted in 001). The login page uses `next` only if it starts with `/`, not `//` and not `/auth/`; otherwise `/`.

**Global 403 `mfa_setup_required`:** same handler → `router.replace("/auth/mfa?setup=1&next=…")`.

**Session gate:** `(studio)/layout.tsx` (server: allauth session check, research R17) renders client `SessionGate`, which loads `GET /api/v1/me/` (full-page skeleton meanwhile), then:
1. If `me.mfa_enabled === false` → `router.replace("/auth/mfa?setup=1&next=…")`.
2. Applies `me.preferred_theme` with `applyTheme` if it differs from `<html data-theme>`.
3. Provides `me.timezone` for date formatting.

**Dates** (`features/universes/lib/format.ts`, unit-tested): relative = `Intl.RelativeTimeFormat("en", {numeric: "auto"})`: "Edited just now" (< 60 s), "Edited 5 minutes ago", "Edited yesterday". Absolute = `Intl.DateTimeFormat("en-IN", {dateStyle: "medium", timeZone: me.timezone})`, e.g. "3 Jan 2027". Always `<time dateTime=ISO title={absolute date and time}>`.

**Offline:** `OfflineBanner` listens to `online`/`offline`, renders as the first child of `<main>`: `role="status"` strip, `bg-panel text-primary border-b border-subtle`, text "You're offline. Changes can't be saved until you're back online." Hidden when online.

**Skip link:** "Skip to main content" is the first focusable element on every page (sr-only until focused), target `<main id="main" tabIndex={-1}>`.

**Shortcuts in 001:** none global (no command palette, focus mode or `?` help yet). In dialogs: Enter submits, Escape closes (Radix). `Ctrl/Cmd+S` in Settings → General calls Save (`preventDefault`).

**Backend fields the UI relies on** (contracts/api.md): `my_role` on every project payload (the UI never guesses roles); `purge_after` on `trashed=true` list items; `mfa_enabled` on `Me`; Google shown only when `GET /_allauth/browser/v1/config` lists a provider with id `google`; reset link = `/auth/reset?key={key}` (`HEADLESS_FRONTEND_URLS`).

## 1. `/auth/login` — `app/(auth)/auth/login/page.tsx`

Purpose: sign in. No sign-up link, text or route anywhere in the app.

```text
            Story Studio
   ┌ Sign in to Story Studio ───────────┐
   │ [status: Your session ended. …]    │
   │ Email     [________________]       │
   │ Password  [____________] [Show]    │
   │ [            Sign in            ]  │
   │ ──────────────── or ────────────── │   (only when Google is enabled)
   │ [      Continue with Google     ]  │
   │ Forgot password?                   │
   └────────────────────────────────────┘
          [Light] [Sepia] [Dark]
```

- **Components:** `input`, `label`, `button`, `separator`, `ThemeSwitcher`. Centred `bg-paper border border-subtle rounded` card, `max-w-sm w-full`; `<main>` has one `h1`.
- **Fields:** Email `type="email"`, `autoComplete="username"`, required. Password `type="password"`, `autoComplete="current-password"`, required; toggle button after it with `aria-pressed`, label "Show password" / "Hide password".
- **Status banners** (`role="status"`, above the fields): with `next`: "Your session ended. Sign in to continue."; after reset (`?reset=1`): "Password changed. Sign in with your new password."
- **Errors** (`role="alert"`; fixed copy so nothing leaks): bad credentials "Email or password is wrong."; 429 "Too many attempts. Try again later."; Google with no linked account (`?error=social`): "No Story Studio account is linked to this Google address. Sign in with your password, then link Google on your profile."
- **Flow:** on submit, if allauth returns the pending `mfa_authenticate` flow → `/auth/mfa?next=…`; if signed in fully → `next`. "Continue with Google" posts allauth's provider redirect form (`provider=google`, `process=login`, `callback_url=/auth/mfa?next=…`).
- **States:** button "Signing in…" while pending; offline → `OfflineBanner`. Static page: no skeleton. The Google config fetch is not awaited; the button appears when the config arrives without a layout jump.
- **Focus:** Email on load; on error, focus Password and select its text.
- **Responsive:** full-width card with 16 px side padding at 360 px; 44 px controls below 1024 px.

## 2. `/auth/mfa` — `app/(auth)/auth/mfa/page.tsx`

No app navigation. Only exit: link button "Sign out" at the bottom (ends the session → `/auth/login`). Setup cannot be skipped (Clarification Q1).

### 2a. Code mode (default)
```text
 ┌ Two-step sign-in ────────────────────────┐
 │ Enter the 6-digit code from your          │
 │ authenticator app.                        │
 │ Code [______]                             │
 │ [          Verify           ]             │
 │ Use a recovery code instead               │
 │ Sign out                                  │
 └───────────────────────────────────────────┘
```
- Code input: `inputMode="numeric"`, `autoComplete="one-time-code"`, `maxLength=7` (spaces stripped before sending), required; no auto-submit.
- Recovery mode: link-style button "Use a recovery code instead" swaps the field for "Recovery code" (`autoComplete="off"`); the link then reads "Use authenticator code instead"; focus moves to the new input.
- Errors: wrong code "That code didn't work. Check your app and try again." (focus back to the input, text selected); 429 "Too many attempts. Try again later."
- Success: apply the saved theme, `router.replace(next || "/")`.

### 2b. First-time setup (`?setup=1`, or whenever the account has no authenticator)

**Step 0 — "Confirm your password"** (allauth ≥ 65.20.1 asks for a fresh password before TOTP setup; security fix kept on purpose. Measured on 65.23.1: `GET …/authenticators/totp` never answers 401, it returns 404 with a new secret on every call; the 401 with flows `reauthenticate`/`reauthenticate_by_code` comes from the activation `POST …/authenticators/totp`, and `GET …/recovery-codes` checks it once codes exist. So the page shows step 0 up front unless `GET …/auth/session` lists a `reauthenticated` method less than 270 s old (server `Date` header), and shows it again on a 401 from the POST or the codes list, keeping the secret already on screen): h1 "Confirm your password", text "For your safety, enter your password again before setting up two-step sign-in.", field "Password" (`type="password"`, `autoComplete="current-password"`), button "Continue" → `POST /_allauth/browser/v1/auth/reauthenticate`; wrong password "That password didn't work."; success → step 1 (valid 5 minutes; if it expires mid-setup, show step 0 again with the status "Please confirm your password again."). Same step 0 appears in `/me` → Security before showing or making recovery codes when the API answers `reauthenticate` (the code step is offered only when allauth answers `mfa_reauthenticate`).
```text
 Step 1 of 2
 ┌ Set up two-step sign-in ─────────────────────────────┐
 │ Story Studio asks for a code from an authenticator   │
 │ app every time you sign in. Scan this QR code.       │
 │   ┌────────┐  Can't scan? Enter this key instead:    │
 │   │  QR    │  ABCD EFGH IJKL MNOP   [Copy key]        │
 │   └────────┘                                          │
 │ 6-digit code from the app [______]  [Confirm]         │
 └───────────────────────────────────────────────────────┘
```
- QR: `<div role="img" aria-label="QR code for your authenticator app">` with the `uqr` SVG at 192 px on a white tile (`QR_COLORS`).
- Key: secret in `<code>` in groups of 4, `font-mono select-all`. "Copy key" copies it without spaces → toast "Key copied".
- Confirm: wrong code "That code didn't work. Check your app and try again."; success → step 2.
- **Step 2 of 2** (h1 "Save your recovery codes"): text "Each code works once if you lose your phone. Keep them somewhere safe. You can see them again on your profile after entering a code." Codes in `<ol aria-label="Recovery codes">`, `font-mono`, 2 columns. Buttons "Download" (Blob `story-studio-recovery-codes.txt`, one per line) and "Copy all" (toast "Recovery codes copied"). Checkbox "I have saved my recovery codes". Button "Continue": unticked → field error "Tick the box to confirm you saved the codes." + focus the checkbox; ticked → `router.replace(next || "/")`.
- **Focus:** on load and every step change, focus the step's `h1` (`tabIndex={-1}`).
- **States:** skeleton (QR square + 2 lines) while the TOTP secret loads; failure → `ErrorState` with "Try again".

## 3. `/auth/reset` — `app/(auth)/auth/reset/page.tsx`

**Without `?key`** (request): h1 "Reset your password"; field "Email"; button "Send reset link"; link "Back to sign in". After **any** non-network response (2xx or 400), replace the form with `role="status"` "If an account uses this email, a reset link is on its way. Check your inbox." + "Back to sign in" (same for known and unknown emails). 429: "Too many attempts. Try again later."

**With `?key=`** (set): h1 "Choose a new password"; fields "New password" and "Confirm new password" (`type="password"`, `autoComplete="new-password"`); button "Save new password". Mismatch (client): "The passwords don't match." Password rules: API field text. Invalid/expired key (checked on load): "This reset link is invalid or has expired." + link "Request a new link" (→ `/auth/reset`). Success: pending MFA flow → `/auth/mfa`; else `/auth/login?reset=1`.

**Focus:** first field on load; the status message after sending (`tabIndex={-1}`).

## 4. `/` Universes dashboard — `app/(studio)/page.tsx`

```text
┌ Story Studio ───────────────────────────────────────────── [Account ▾] ┐
│ Universes                                          [+ New universe]    │
│ [Search universes______________]        ( Active | Archived | Trash )  │
│ ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐         │
│ │ Aryavarta    [⋯] │ │ आर्यावर्त     [⋯] │ │ Night Market [⋯] │         │
│ │ The monsoon saga │ │                  │ │ [Archived]       │         │
│ │ [fantasy] [myth] │ │ [epic] +2        │ │ [noir]           │         │
│ │ Edited 2 h ago   │ │ Edited 3 days ago│ │ Edited 1 year ago│         │
│ └──────────────────┘ └──────────────────┘ └──────────────────┘         │
│                            [Load more]                                 │
└────────────────────────────────────────────────────────────────────────┘
```

- **AppHeader** (`<header>`): link "Story Studio" (→ `/`); `MeMenu` = trigger `aria-label="{display name}, account menu"` showing the display name (an icon below 640 px; WCAG 2.5.3 label-in-name), items "Profile" (→ `/me`) and "Sign out" (ends session, `queryClient.clear()`, `router.replace("/auth/login")`).
- **Toolbar:** h1 "Universes"; button "New universe" (filled `bg-accent text-on-accent`, Plus icon); `<Input type="search">` labelled "Search universes" (label `sr-only`, placeholder "Search universes"), debounced 250 ms → `q`, Escape clears when not empty; `tabs` with `TabsList aria-label="Universe list"`: "Active" / "Archived" / "Trash" → `archived=false` / `archived=true` / `trashed=true`. URL `?view=active|archived|trash&q=` synced with `router.replace`. Render one `TabsContent` per tab (inactive panels `hidden`) so every tab's `aria-controls` resolves; only the active panel renders the grid and its states.
- **Grid:** `grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3`; "Load more" button when `next` exists (no infinite scroll).
- **UniverseCard (Active/Archived):** `<article aria-labelledby={titleId}>`, `bg-paper border border-subtle rounded`. `<h2 id={titleId}><Link href="/projects/{slug}">title</Link></h2>` as a stretched link (`after:absolute after:inset-0`). Subtitle `text-muted line-clamp-2`. Genres as `badge`s (first 3, then "+N"). "Edited <relative>". Archived view: `badge` "Archived". Overflow trigger above the stretched link (`relative z-10`), `aria-label="Actions for {title}"`, rendered **only when `my_role === "owner"`**; `dropdown-menu` items "Open", "Archive" (Active) / "Unarchive" (Archived), separator, "Move to Trash" (`text-conflict-error`). No cover, works count, words or conflicts (unbuilt slices).
- **Trash view card:** not a link (trashed universes are 404). Title (h2), "Deletes forever on {date}" (from `purge_after`), visible buttons "Restore" (`aria-label="Restore {title}"`) and "Delete forever" (accessible name "Delete {title} forever": visible "Delete … forever" with an sr-only title, so the visible words stay in order, `text-conflict-error` outline).
- **New universe** (`dialog` "New universe"): field "Title" (required, `maxLength=300`, autofocus, help "You can change it later."); buttons "Cancel" and "Create" (filled); Enter submits. `id = crypto.randomUUID()` made when the dialog opens and reused on retries. Errors: empty "Enter a title."; too long "Titles can be at most 300 characters." Success: close; `setQueryData` + invalidate; toast "Universe created" with action "Open"; focus the new card's title link (`onCloseAutoFocus` → `preventDefault` + focus).
- **Archive / Unarchive:** no confirmation; toast "Archived" / "Unarchived" with "Undo".
- **Move to Trash** (`alert-dialog` "Move {title} to Trash?"): body "You can restore it from Trash for 30 days. After that it is deleted forever." (number from `settings.trash_days`; list items use 30 when absent); buttons "Cancel" and "Move to Trash" (`bg-conflict-error text-on-accent`); toast "Moved to Trash" with "Undo".
- **Delete forever** (`alert-dialog` "Delete {title} forever?"): body "This removes the universe and everything in it. It can't be undone."; input labelled "Type {title} to confirm" (`autoComplete="off"`); button "Delete forever" (error fill) disabled until the input equals the title exactly (no trimming); `purge_confirmation_mismatch` → field error "The title doesn't match."; toast "Deleted forever".
- **Restore:** toast "Restored"; the card leaves the Trash view.
- **Focus after a card disappears:** next card's link/button, else previous, else the active tab.
- **States:** loading = 6 `skeleton` cards, `aria-busy="true"` on the grid, `sr-only` "Loading universes"; error = `ErrorState` in place of the grid; empty (`EmptyState`):

| View | Message | Action |
|---|---|---|
| Active, no universes | "No universes yet. Start your first one." | "New universe" |
| Any view with `q` | "No universes match {q}." | "Clear search" |
| Archived | "No archived universes." | "Show active universes" |
| Trash | "Trash is empty. Trashed universes are kept for 30 days." | — |

- **Tab order:** skip link → Story Studio → Account menu → New universe → search → tabs (arrows between tabs) → cards. The `h1` is not focused on load.
- **360 px:** h1 and "New universe" share a row; search full width; `TabsList` full width with 3 equal tabs; one card column; card menu trigger 44 px.

## 5. `/me` — `app/(studio)/me/page.tsx`

`AppHeader` on top; one column `max-w-2xl`; h1 "Your profile"; under it a muted line "Signed in as {email}" (`text-sm text-muted break-all`). Each section is `<section aria-labelledby>` on a `bg-paper` card with an `h2`. Each section's Save sends PATCH `/me/` with **only that section's fields** (last write wins; no `revision`), button bottom right; success toast "{Section} saved"; errors inline.

```text
 Your profile
 ┌ Profile ──────────────┐ ┌ Appearance ─────────────────────────┐
 │ Display name [_____]  │ │ (•) Light ( ) Sepia ( ) Dark        │
 │        [Save profile] │ │ ┌ preview ─ The monsoon reached…  ┐ │
 └───────────────────────┘ │ └ देवगढ़ में साँझ ढले मानसून पहुँचा। ┘ │
 ┌ Time zone ─────────────────────────────────────────────────┐
 │ [Asia/Kolkata          ▾]  Use this browser's (Europe/…)    │
 └ Editor · Security · Connected accounts … ──────────────────┘
```

- **Profile:** "Display name" (required, max **100**, `autoComplete="name"`); button "Save profile"; toast "Profile saved".
- **Appearance:** `radio-group` `aria-label="Theme"`: "Light", "Sepia", "Dark" (each with a `bg-paper` + `text-primary` swatch). No Save button: on change → `applyTheme` at once → PATCH `preferred_theme` → toast "Theme saved"; on failure revert and show inline alert "Could not save the theme. {detail}". Preview `<figure aria-label="Theme preview">`, `font-serif leading-[1.75]`: "The monsoon reached Devgarh at dusk." and `<span lang="hi">देवगढ़ में साँझ ढले मानसून पहुँचा।</span>`.
- **Time zone:** trigger `button` with `role="combobox"`, `aria-expanded`, `aria-haspopup="listbox"`, `aria-labelledby="{label id} {value id}"` (accessible name "Time zone {value}") → `popover` with `command` (`CommandInput` placeholder and label "Search time zones", list from `Intl.supportedValuesOf("timeZone")`, own filtering; when nothing matches the list shows one disabled option "No time zone matches." instead of `CommandEmpty`, because an empty listbox fails axe `aria-required-children`). Selecting closes and returns focus to the trigger. Link button "Use this browser's time zone ({tz})" only when it differs. Button "Save time zone"; server field error under the trigger. Toast "Time zone saved".
- **Editor** (keys exactly `editor_prefs`, `docs/domain/01 §1`): "Font" `select` (Literata `literata` / Source Serif 4 `source_serif` / Noto Serif Devanagari `noto_serif_devanagari` / JetBrains Mono `jetbrains_mono`); "Font size (px)" number 14–28 step 1; "Line spacing" number 1.5–2.2 step 0.05; "Page width" `radio-group` Narrow / Medium / Wide; `switch` "Typewriter scrolling" described by "Keeps the line you are typing in the middle of the screen." Live `<figure aria-label="Editor preview">` with the unsaved values and the same two lines. Button "Save editor settings". Client hints "Use a number from 14 to 28." / "Use a number from 1.5 to 2.2." (server field error wins). Toast "Editor saved".
- **Security:** text "Two-step sign-in is on. It can't be turned off." and "{n} of 10 recovery codes left." (from allauth's recovery-codes endpoint; when n ≤ 2 add the `text-conflict-warning` line "Make new recovery codes soon."). Buttons:
  - "Show recovery codes" → `dialog` "Recovery codes": step 1 field "Code from your authenticator app" + "Continue" (allauth 2FA re-authentication); step 2 the code list with "Download", "Copy all", "Done".
  - "Make new recovery codes" → `alert-dialog` "Make new recovery codes?", body "Your old codes stop working.", action "Make new codes" → the same code step → the new list.
  - Wrong code: "That code didn't work. Check your app and try again." Closing a dialog returns focus to its trigger (Radix default).
  - No "Replace authenticator" in 001 (TOTP can't be turned off, research R5). Help line: "Lost your phone? Sign in with a recovery code."
- **Connected accounts** (whole section hidden when Google is not configured): row "Google". Not linked: "Not linked" + "Link Google" (provider redirect, `process=connect`, back to `/me`). Linked: "Linked as {email}" + "Unlink Google" → `alert-dialog` "Unlink Google?" body "You can still sign in with your email and password."; toast "Google unlinked".
- **States:** the SessionGate full-page skeleton covers the `/me` load; Security shows a one-line skeleton for the code count, Connected accounts one for providers; `ErrorState` replaces the page on load failure; `OfflineBanner` when offline.
- **360 px:** sections stack; Save buttons full width; radio options wrap.

## 6. `/projects/[slug]` shell + overview — `app/(studio)/projects/[slug]/layout.tsx` + `page.tsx`

`layout.tsx` resolves `GET /projects/by-slug/{slug}/`. 404 → `not-found.tsx`: h1 "Universe not found", text "This universe doesn't exist or you don't have access.", link "Back to universes". In 001 the main area is the **universe overview**.

```text
┌ [≡] [Aryavarta ▾]                                        [Account ▾] ┐
├ This universe is archived. Unarchive it to make changes. [Unarchive] ┤
├──────────────┬────────────────────────────────────┬──────────────────┤
│ Binder   [«] │ Aryavarta                    (h1)  │ Details      [»] │
│ • Overview   │ The monsoon saga                    │ Your role  Owner │
│              │ [fantasy] [myth]                    │ Address    /aryav│
│ ──────────   │ Description paragraphs…             │ Language   en    │
│ Settings     │                                     │ Created    4 Dec │
│ Trash        │ [Universe settings]                 │ Edited     2 h   │
└──────────────┴────────────────────────────────────┴──────────────────┘
```

- **TopBar** (`<header>`): `UniverseSwitcher` (`dropdown-menu`, trigger shows the title, `aria-label="Switch universe: {title}"` (axe label-in-name ignores parenthesised text)): `DropdownMenuRadioGroup` (`menuitemradio`, checked = current) of universes from `GET /projects/` first page (active, by last edited; archived appear with " (archived)" only if listed), separator, item "All universes" (→ `/`). **No slice nav items, search button, conflict badge or word counter.** `MeMenu` as on the dashboard.
- **Binder** (`<aside aria-label="Binder">`, 240 px): `<nav aria-label="Universe">` with link "Overview" (`aria-current="page"`), separator, links "Settings" (→ `settings/general`) and "Trash" (→ `settings/trash`). Collapse button "Hide binder" / "Show binder" with `aria-expanded`, `aria-controls`.
- **Inspector** (`<aside aria-label="Inspector">`, 280 px): h2 "Details", `<dl>`: Your role, Address (`/projects/{slug}`), Language, Created, Last edited. Collapse button "Hide inspector" / "Show inspector". Hidden on settings routes. Pane open states persist in `localStorage["studio-panes"]`.
- **Main (overview):** h1 = title (`lang`); subtitle `text-muted text-lg`; genre badges; description as one `<p>` per paragraph (`leading-[1.75] max-w-prose`, `lang`); link button "Universe settings". Empty description: "No description yet." + link "Add a description" (→ `settings/general#description`), hidden when read-only.
- **Read-only:** `ReadOnlyNotice` under the TopBar on every universe page (`role="status"`, `bg-panel border-b border-subtle`). Archived: "This universe is archived. Unarchive it to make changes." + "Unarchive" (owner only; success → toast "Unarchived", notice gone, focus main `h1`). Reader: "You can read this universe but not change it." Edit links/controls are **not rendered** (never just disabled). Any 409 `project_archived` from a write: refetch the project and show inline alert "This universe is archived. Unarchive it to make changes."
- **States:** skeleton (TopBar title + h1 + 3 lines) while the slug resolves; other errors → `ErrorState`.
- **Below 1024 px:** binder and inspector hidden; TopBar shows `[≡]` (`aria-label="Open binder"`) and a Details button (`aria-label="Open details"`), each opening a `dialog` styled as a side drawer (`w-[85vw] max-w-xs`, `bg-paper`, scrim `bg-scrim/50`). Escape or "Close" closes it and returns focus to the trigger; choosing a binder link closes it. Works at 360 px.

## 7. `/projects/[slug]/settings/general` and `/settings/trash`

**Settings layout** (`settings/layout.tsx`): h1 "Settings"; `<nav aria-label="Settings">` with links "General" and "Trash" (`aria-current="page"`); vertical list (200 px) from 1024 px, horizontal row of 44 px links below. Only these two in 001. Inspector hidden.

### General (h2 "General")
```text
 Title        [Aryavarta_____________________]
 Subtitle     [______________________________]
 Address      /projects/ [aryavarta_______]
              Lowercase letters, numbers and hyphens. Old links stop working.
 Description  [ multi-line, blank line = new paragraph ]
 Genres       [fantasy ×] [myth ×]  [Add a genre___]
 Language     [English (en)        ▾]
                                         [Save changes]
 ┌ Danger zone ─────────────────────────────────────────┐
 │ Archive universe   Hide it from the list; read-only.  │ [Archive universe]
 │ Move to Trash      Restore within 30 days.            │ [Move to Trash]
 └───────────────────────────────────────────────────────┘
```
- "Title" required, max 300. "Subtitle" optional, max 300.
- "Address": prefix `/projects/` in a `span` before the input; help "Lowercase letters, numbers and hyphens. Old links stop working."; live line "Your universe will be at /projects/{value}."; client hint (server decides) `^[a-z0-9]+(?:-[a-z0-9]+)*$`, max 64 → "Use only lowercase letters, numbers and hyphens."; server `slug_taken` → "This address is already used by another of your universes."; after saving a new slug, `router.replace` to the new URL.
- "Description": `textarea rows=8 leading-[1.75]`, help "Separate paragraphs with a blank line."; `features/universes/lib/description.ts` (unit-tested) converts text ↔ doc of plain paragraphs (blank line = new paragraph, single newline = `hardBreak`; research R13).
- "Genres": `GenresInput`: chips `<ul aria-label="Genres">` of `badge`s, each with icon button `aria-label="Remove genre {g}"`; input "Add a genre" (placeholder "Add a genre and press Enter"); Enter or comma adds the trimmed, lowercased value; errors "Genres can be at most 40 characters.", "Up to 30 genres.", "Already added."; `sr-only role="status"` announces "Added {g}" / "Removed {g}"; no Backspace deletion.
- "Default language" `select`: English (`en`), Hindi (`hi`), English – India (`en-IN`). Fixed list in 001 (value only drives `lang`); if the loaded value is not in the list, add option "Other ({tag})" so a save never changes it silently.
- **Save:** "Save changes" (filled) sends PATCH with the loaded `revision` and only changed fields; toast "Changes saved"; `Ctrl/Cmd+S` also saves.
- **Conflict (409 `revision_conflict`, playbook §4):** inline `role="alert"` above Save, accessible name "Changed elsewhere": `Changed elsewhere — [Reload] (your edits are kept in the form) [Overwrite with mine]`.
  - Reload: base revision = `error.current.revision`; unchanged fields take `error.current` values; changed fields keep the user's text with a muted line "Saved elsewhere: {server value}"; close the alert; focus the first changed field.
  - Overwrite with mine: re-send the same body with `current.revision`. Never auto-retry.
- **Danger zone** (`<section aria-labelledby>`, h3 "Danger zone", `border-conflict-error`, owner only, otherwise not rendered): "Archive universe" (no confirmation; toast "Archived" + "Undo"; when archived the row becomes "Unarchive universe"); "Move to Trash" (same `alert-dialog` as the dashboard; success → `router.replace("/")` + toast "Moved to Trash" + "Undo").
- **Read-only** (archived or role cannot edit): a `<dl>` of values instead of the form; no inputs, no Save. Danger zone shows only "Unarchive universe" (owner).
- **States:** no skeleton (the shell has already loaded the universe); `ErrorState`; offline → banner + network copy on save.
- **Focus:** none on load; stays on Save after success; moves to "Reload" when the conflict alert appears.
- **360 px:** labels above fields; Address prefix wraps above the input when the row is narrower than about 260 px; Save and danger buttons full width.

### Trash (h2 "Trash")
List from `GET /projects/{p}/trash/` (empty in 001). Loading: 3 skeleton rows; error: `ErrorState`; empty: `EmptyState` "Trash is empty. Things you delete in this universe stay here for 30 days." (`settings.trash_days`) + link "Back to overview". Later slices add rows with "Restore" and "Delete forever".

## 8. Playwright queries (must resolve exactly)

Use `getByRole(role, {name})` unless noted. Password inputs have no role: `getByLabel("Password")`.

| Screen | Queries |
|---|---|
| Login | heading "Sign in to Story Studio"; textbox "Email"; button "Sign in"; button "Continue with Google" (absent when Google is off); link "Forgot password?"; alert "Too many attempts. Try again later."; no text matching `/sign up\|create account/i` |
| MFA | heading "Two-step sign-in"; textbox "Code"; button "Verify"; button "Use a recovery code instead"; textbox "Recovery code"; button "Sign out" |
| MFA setup | heading "Confirm your password" (step 0, when asked); heading "Set up two-step sign-in"; img "QR code for your authenticator app"; button "Copy key"; textbox "6-digit code from the app"; button "Confirm"; heading "Save your recovery codes"; list "Recovery codes" (10 listitems); button "Download"; button "Copy all"; checkbox "I have saved my recovery codes"; button "Continue" |
| Reset | heading "Reset your password"; button "Send reset link"; status containing "If an account uses this email"; heading "Choose a new password"; button "Save new password" |
| Dashboard | heading "Universes"; searchbox "Search universes"; tablist "Universe list"; tab "Active"/"Archived"/"Trash"; button "New universe"; dialog "New universe"; textbox "Title"; button "Create"; article "Aryavarta"; link "Aryavarta"; button "Actions for Aryavarta"; menuitem "Open"/"Archive"/"Unarchive"/"Move to Trash"; alertdialog "Move Aryavarta to Trash?"; button "Restore Aryavarta"; button "Delete Aryavarta forever"; alertdialog "Delete Aryavarta forever?"; textbox "Type Aryavarta to confirm"; button "Delete forever"; text "Archived"; text `/^Deletes forever on /` |
| Shell | banner; button "Switch universe: Aryavarta"; menuitemradio "Aryavarta" (checked); menuitem "All universes"; button "E2E Owner, account menu"; menuitem "Profile"/"Sign out"; complementary "Binder"; complementary "Inspector"; navigation "Universe"; main heading level 1 "Aryavarta"; link "Universe settings"; status containing "This universe is archived"; button "Unarchive"; heading "Universe not found" |
| Settings | navigation "Settings"; link "General" (`aria-current=page`); textbox "Title"/"Subtitle"/"Address"/"Description"/"Add a genre"; list "Genres"; button "Remove genre fantasy"; combobox "Default language"; button "Save changes"; alert "Changed elsewhere"; button "Reload"; button "Overwrite with mine"; region "Danger zone"; button "Archive universe"; button "Move to Trash"; heading "Trash"; text "Trash is empty." |
| /me | heading "Your profile"; textbox "Display name"; button "Save profile"; radiogroup "Theme"; radio "Sepia"; combobox /^Time zone/; combobox "Font"; spinbutton "Font size (px)"; spinbutton "Line spacing"; radiogroup "Page width"; switch "Typewriter scrolling"; button "Save time zone"/"Save editor settings"; button "Show recovery codes"/"Make new recovery codes"; button "Link Google"/"Unlink Google" (absent when Google is off) |

**Every screen:** `checkA11y()` in Light, Sepia and Dark (set `localStorage["studio-theme"]` before `goto`), plus one run at 360 × 740 checking 44 px targets and no horizontal scroll (`document.documentElement.scrollWidth <= 360`).
