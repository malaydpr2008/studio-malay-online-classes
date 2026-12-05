# 07 · UI, Visual Language & Information Architecture

> Frontend coding rules: `docs/guides/03-frontend-playbook.md`. Behaviour of each feature: docs 02, 04, 05, 06, 12, 14. The `ux-architect` agent turns these into per-slice UI specs.

## 1. Design philosophy
A calm literary studio for 4+ hour sessions: warm paper (Light/Sepia), deep ink (Dark), generous line height (1.7–1.85 for Devanagari matras), no clutter, keyboard first. The UI is in English; content may be any language.

## 2. Route map
All studio routes live under `apps/web/src/app/(studio)/projects/[slug]/`. "Universe" is the UI word for Project.

| Route | Screen | Slice |
|---|---|---|
| `/auth/login`, `/auth/mfa`, `/auth/reset` | Auth (allauth headless). `/auth/mfa` also does first-time two-step setup (`?setup=1`; step 0 "Confirm your password", then QR code and first code, then recovery codes) | 001 |
| `/` | **Universes dashboard**: cards (cover, title, works count, words, open conflicts, last edited), New universe. Three views: Active, Archived and Trash (`?view=active|archived|trash`); Trash lists universes the owner deleted, with Restore and Delete forever | 001 |
| `/me` | Profile, editor preferences, theme, timezone, 2FA, Google | 001 |
| `/projects/[slug]` | Redirect to last view (default: first work's outliner) | 002 |
| `/projects/[slug]/works` | Works & series manager (create, order, kinds, anthologies) | 002 |
| `/projects/[slug]/works/[workId]/outline` | Outliner table · Plotline matrix · Pacing graph · Structure guide (tabs) | 002 |
| `/projects/[slug]/works/[workId]/corkboard` | Corkboard | 002 |
| `/projects/[slug]/works/[workId]/matter` | Front/back matter pages | 002 |
| `/projects/[slug]/works/[workId]/drafts` | Drafts: freeze & compare | 003 |
| `/projects/[slug]/scenes/[sceneId]` | **Scene editor** | 003 |
| `/projects/[slug]/search` | Search & replace | 003 |
| `/projects/[slug]/bible` | Bible hub (kinds list + entries) | 004 |
| `/projects/[slug]/bible/[typeKey]` | Entries of one kind (list/grid/tree) | 004 |
| `/projects/[slug]/bible/[typeKey]/[entityId]` | Entry page with tabs | 004 |
| `/projects/[slug]/bible/relationships` | Relationship graph + family trees | 004 |
| `/projects/[slug]/bible/glossary` | Glossary | 005 |
| `/projects/[slug]/notes` | Notes & Inbox | 005 |
| `/projects/[slug]/media` | Media library, collections, storage meter | 006 |
| `/projects/[slug]/timeline` | Swimlanes + list view + playhead drawer | 007 |
| `/projects/[slug]/continuity` | Continuity inspector | 008 |
| `/projects/[slug]/maps`, `/maps/[mapId]` | Maps with pins, areas, time slider, journeys | 009 |
| `/projects/[slug]/knowledge` | Secrets, Knowledge matrix, Threads & reports | 010 |
| `/projects/[slug]/backup` | Exports, hardcopy pack, manuscript import, Project Folder export/import + review | 011 |
| `/projects/[slug]/comics`, `/comics/scripts/[scriptId]`, `/comics/issues/[issueId]` | Comic scripts, issues, canvas | 014–016 |
| `/projects/[slug]/settings/{general,modules,calendars,entity-types,members,trash}` | Settings | 001+ |
| `/projects/[slug]/film/...` | Reserved | 017+ |

## 3. Three-pane studio shell
```text
┌───────────────────────────────────────────────────────────────────────────────┐
│ [Universe ▾] Write · Outline · Bible · Timeline · Maps · Media · Knowledge ·   │
│              Comics*            [⌘K Search]  [⚠ 2 · 1]  [1,420/2,000]  [Me]  │
├──────────────────┬────────────────────────────────────────┬───────────────────┤
│ Binder           │ Main workspace                          │ Inspector         │
│ ▾ Book 1         │                                         │ Details · Context │
│   ▾ Part One     │                                         │ Cast · Beats ·    │
│     ▾ Ch 1       │                                         │ Timeline · Threads│
│       • Sc 1 ●   │                                         │ Gallery · Snaps   │
│ ▸ Book 2         │                                         │                   │
│ ▸ Short stories  │                                         │                   │
│ ──────────       │                                         │                   │
│ Inbox (3) · Trash│                                         │                   │
└──────────────────┴────────────────────────────────────────┴───────────────────┘
* Comics appears only when the comic module is on. Nav items for unbuilt slices are hidden, not disabled.
```
Focus mode (`Ctrl/Cmd+Shift+F`) hides everything but the prose. Below 1024 px: binder and inspector become slide-over drawers; editor, Bible reading, notes and timeline **list view** work down to 360 px (tap targets ≥ 44 px). Canvases (swimlanes, maps, comic pages) are desktop-first with a usable list alternative on small screens.

## 4. Key screens (wireframes)

### 4.1 Scene editor — Context tab (Slice 009)
```text
┌ Context · Day 3 · Evening ─────────────────────┐
│ Maya (POV) · 17 · alive                         │
│  📍 Old Observatory › Devgarh  (since Day 3 ·  │
│     Morning)                                    │
│  👗 Rain-soaked blue coat   🩹 injured:left_arm │
│  🧭 carries Brass Compass                       │
│  🤫 doesn't know: "Ravi is the thief"           │
│  Δ since Ch 2·Sc 4: moved from Brass Market;    │
│    picked up Brass Compass                      │
│ Aarav · 19 · last seen Cedar Ridge Pass (Day 2) │
│  ⚠ travel: needs 6 h, has 3 h  → open conflict  │
└─────────────────────────────────────────────────┘
```

### 4.2 Entry page (Bible)
```text
[avatar] Maya Rao  · Character · canon · ★★★★★          [Merge] [Trash]
Tabs: Profile | Appearances (42) | Backlinks (17) | Relationships | Looks (4) | Gallery (23) | Journey | Facts | Knowledge
```

### 4.3 Timeline
```text
[By character ▾] [Work: all ▾] [Kinds ▾]  zoom ─●──  [List view]   ▲ playhead Day 3 · 19:00
Maya   ├──[Observatory]────┤      ├─[Docks]─┤ (red outline = conflict)
Aarav  ├─[Cedar Ridge]─┤                 ├──[Port Samudra]──┤
▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒ period band: "The Monsoon Siege" ▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒
```

### 4.4 Map
```text
[World map ▾]   time ──────●────── Day 3 · Evening   [Show journeys: Maya ✓ Aarav ✓]
 (map image with pins; character avatars stacked on pins; dotted journey lines)
 Not on this map: Ravi (in Underground Archive — open region map)
```

### 4.5 Folder import review (Slice 011)
```text
Unchanged 812 · Changes 14 · Conflicts 2 · New 3 · Missing 1 · Warnings 4
[Conflicts] Ch 3 · Sc 2 "The Docks"   server r15 · folder r13   [diff ▾]  (•) Keep both ( ) Use folder ( ) Skip
[Changes]   bible/characters/maya-rao.md  appearance.hair             (•) Apply ( ) Skip
[Missing]   Scene "Old draft" not in folder — no action (Trash it?)
                                                         [Apply selected]  [Discard]
```

### 4.6 Comic script table (Slice 014)
```text
# | Kind        | Description / Shot     | Chars (look)          | Lines                         | Art (why)          | ★ | 🔒
1 | establishing| Devgarh dusk · WS      | Maya (blue coat)      | CAPTION: The city slept…      | scene panel-ready  | 4 |
2 | dialogue    | Observatory · MS       | Maya, Aarav           | AARAV: You're late. / MAYA: … | Aarav · look match | 3 |
```

## 5. Visual tokens & typography
- Tokens in `apps/web/src/styles/tokens.css` only (no raw hex in components): `--bg-canvas`, `--bg-paper`, `--bg-panel`, `--text-primary`, `--text-muted`, `--accent-ink`, `--border-subtle`, `--focus-ring`, `--status-idea|outline|first-draft|revised|finalized`, `--conflict-error|warning|info`, `--canon-draft|alternate|retired`. A unit test checks WCAG 2.2 AA contrast for all text/background pairs in Light, Sepia and Dark.
- UI font: Inter + Noto Sans Devanagari fallback. Prose fonts: Literata, Source Serif 4, Noto Serif Devanagari, JetBrains Mono. Self-hosted font files (no Google Fonts requests at runtime).
- Icons: `lucide-react` only.
- Shared primitives (buttons, inputs, dialogs, menus, tabs, toasts, skeletons, command palette) come from shadcn/ui on Radix, restyled to these tokens (ADR-0014, `docs/guides/03-frontend-playbook.md` §2.1). Two extra tokens: `--on-accent` (text on filled accent/error buttons, ≥ 4.5:1) and `--scrim` (dialog backdrop).

## 6. Shortcuts
| Keys | Action |
|---|---|
| `Ctrl/Cmd+K` | Command palette (jump to anything, run actions) |
| `Ctrl/Cmd+S` | Save now + optional named snapshot |
| `Ctrl/Cmd+Shift+F` | Focus mode |
| `Ctrl/Cmd+Shift+T` | Place / edit this scene on the timeline |
| `Ctrl/Cmd+Shift+C` | Open Context tab |
| `Ctrl/Cmd+Alt+↑/↓` | Previous / next scene in reading order |
| `@` / `#` / `!` in editor | Mention character / location / item (`@` searches all kinds) |
| `Ctrl/Cmd+Shift+N` | Quick note to Inbox |
| `?` | Shortcut help |

## 7. States every screen must handle
Loading (skeletons, never spinners covering prose), empty (one sentence + one primary action), error (plain message from the API `detail` + retry), offline (banner; editor keeps working), read-only (archived universe or reader role: controls hidden, not just disabled), trashed reference ("(trashed)" chip).

## 8. Accessibility contract
WCAG 2.2 AA. All actions reachable by keyboard; visible focus ring; canvases have list/table equivalents with the same actions; drag-and-drop always has a keyboard alternative (move up/down/into via menu); `lang` attributes on mixed-language text; `axe` checks in Playwright for every new screen.
