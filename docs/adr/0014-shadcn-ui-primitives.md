# ADR-0014 · Shared UI Primitives from shadcn/ui (Radix), Restyled to Story Studio Tokens

- **Status:** Accepted
- **Date:** 2026-12-04
- **Amends:** ADR-0001 (adds the frontend primitive layer; keeps "no Wagtail")

## Context
The frontend playbook (`docs/guides/03-frontend-playbook.md` §2) asks for shared primitives in `apps/web/src/components/ui/` (Button, Input, Dialog, Menu, Tabs, Toast, Skeleton, EmptyState, ErrorState) but does not say how to build them. Slice 001 is the first slice with real screens (sign-in, Universes dashboard, settings), so the choice must be made before it starts.

The hard parts of these primitives are accessibility, not looks: focus trapping and focus return in dialogs, arrow-key menus, `Escape` handling, ARIA roles, and screen-reader announcements. `docs/07-ui-and-information-architecture.md` §8 requires WCAG 2.2 AA on every screen, and hand-built dialogs and menus are where that usually breaks.

Options considered:
1. **Hand-build every primitive.** Full control, but slow and easy to get wrong on keyboard and screen-reader behaviour.
2. **A packaged component library** (MUI, Chakra, Mantine). Brings its own theme system that fights our `tokens.css`, adds a large bundle, and locks us to its release cycle.
3. **shadcn/ui on Radix.** The CLI copies component source into our repo (we own and edit it). Behaviour comes from Radix primitives (accessible, keyboard-complete, unstyled). It is built for Tailwind v4 and the Next.js App Router.

Wagtail was also re-checked at the owner's request (2026-12-04). It is still rejected for the reasons in ADR-0001: it is a page-publishing CMS, Story Studio has no CMS pages, Next.js renders every screen, and it would spend RAM inside the ≤ 1.5 GiB budget (constitution, Technology & Platform Constraints).

## Decision
1. **Use shadcn/ui (style `new-york`, Radix base) for shared UI primitives** in `apps/web/src/components/ui/`. The generated files are ordinary source code that we own, review, and edit.
2. **Our tokens win.** shadcn's own colour variables (`--background`, `--primary`, `oklch(...)` blocks, the `.dark` class) are **never** added. Every generated component is rewritten to the Story Studio utility names using the class mapping table in `docs/guides/03-frontend-playbook.md` §2.1. Themes stay on `<html data-theme="light|sepia|dark">`; no `dark:` variants.
3. **Two new tokens** in `tokens.css` and `tokens.ts` (all three themes), checked by `tests/tokens-contrast.test.ts`:
   - `--on-accent`: text and icons on filled `accent-ink` and `conflict-error` buttons. Must be ≥ 4.5:1 on both.
   - `--scrim`: dialog and sheet backdrop colour, used at 50% opacity. No contrast pair.
4. **Allowed primitives** (add one only when a slice needs it): `button`, `input`, `label`, `textarea`, `checkbox`, `switch`, `radio-group`, `select`, `dialog`, `alert-dialog`, `dropdown-menu`, `context-menu`, `popover`, `tooltip`, `tabs`, `sonner` (toasts), `skeleton`, `command` (command palette), `scroll-area`, `separator`, `badge`. Anything else needs a line in that slice plan's "New Dependencies" table.
5. **New pre-approved packages:** `radix-ui` (or the `@radix-ui/react-*` packages the CLI installs), `class-variance-authority`, `clsx`, `tailwind-merge`, `tw-animate-css`, `sonner`, `cmdk`. `shadcn` is a CLI run with `pnpm dlx` and is never a dependency. **Not allowed:** `next-themes` (our theme switcher already owns `data-theme`), any other component library.
6. **Out of scope:** TipTap editor UI, the timeline, map and comic canvases (custom SVG per playbook §6–§7), and anything that decides domain rules.

## Consequences
- **Positive:** Accessible dialogs, menus, tabs and toasts from day one. No runtime theme library. Code lives in our repo, so nothing upstream can break us. Zero server RAM cost (client JavaScript only, loaded per route).
- **Cost:** Each component needs a one-time restyle pass to our tokens when it is added (about 5–15 minutes each). A Vitest guard (playbook §2.1) fails the gate if shadcn's default colour classes or `dark:` slip in.
- **Upstream updates are manual.** Re-running `shadcn add --overwrite` would undo the restyle, so we never do that. Fixes from upstream are copied in by hand when needed.
- Slice 001 adds the first primitives and the two new tokens (`docs/08-slice-roadmap.md`, Slice 001 scope).
