# 07 · UI, Visual Language & Information Architecture

## Design Philosophy: Calm Literary Craft Meets Modern Studio Power
Novelists spend 4+ hours a day inside their writing app. The interface MUST feel like a **focused, serene literary studio** — warm paper tones in Light/Sepia modes, deep charcoal ink in Dark mode, generous line height, crisp typography (including clean Devanagari rendering), zero marketing clutter, and instant keyboard navigation.

## Route Map

| Route | Purpose |
|---|---|
| `/auth/login`, `/auth/mfa`, `/auth/reset` | Private authentication (`django-allauth` headless, Email + Google OAuth + TOTP 2FA). Sign-up route gated by `ALLOW_SIGNUPS`. |
| `/` | **Projects Dashboard** — cards of all active & archived Novel/Series projects (cover thumbnail, word count, progress bar, open conflicts badge, last edited), `+ New Novel Project`, Quick Open. |
| `/projects/[slug]` | Redirects to the last opened view (or Book 1 Outliner / active Scene). |
| `/projects/[slug]/outliner` | **Outliner Table** + **Plotline Matrix** + **Corkboard** switcher (filters by Book, Part, Status, POV, Location, Plotline, Conflict). |
| `/projects/[slug]/scenes/[sceneId]` | **Distraction-Free Scene Editor** (TipTap prose, Beats, Timeline Quick-Sync bar, right Context Bible / Gallery / Snapshots Inspector, Focus Mode). |
| `/projects/[slug]/bible` | **Story Bible Hub** — tabbed browser & search for Characters, Hierarchical Environments/Locations (+ Travel Routes), Items, Factions, Lore, Plotlines, Relationships Graph, Research. |
| `/projects/[slug]/bible/[type]/[entityId]` | **Entity Detail Page** — text profile, custom fields, auto-computed Appearances, Timeline Journey / Location History, Relationships, and **Visual Gallery**. |
| `/projects/[slug]/timeline` | **Interactive Swimlane Timeline Editor** (By Character / By Location / By Plotline), Zoom/Drag/Drop, quick Event drawer, live Continuity Conflict highlights. |
| `/projects/[slug]/continuity` | **Continuity Inspector** — full project conflict dashboard (Errors / Warnings / Notices / Dismissed), 1-click jump-to-event, quick-fix actions, dismiss-with-reason. |
| `/projects/[slug]/media` | **Shared Project Media Library** — drag-drop bulk upload, tag/entity filters, lightbox with focal-point picker, Art-Direction/Prompt notes, usage tracker ("Used in 2 scenes, 1 character"). |
| `/projects/[slug]/exports` | **Exports & Backup Center** — configure & download DOCX, EPUB, PDF, Markdown, Story Bible, and Full Project Portable ZIP (plus Import ZIP). |
| `/projects/[slug]/comics` | **Comic Studio (Final Phase)** — list Comic Issues, wizard to generate an issue from Finalized scenes/passages. |
| `/projects/[slug]/comics/[issueId]` | **Comic Page Canvas Editor (Final Phase)** — page strip, template switcher, panel crop/pan/zoom, drag/resize speech/thought/caption bubbles & tails, export PDF/CBZ/PNG/Webtoon. |
| `/projects/[slug]/film` | **Film & Series Hub (Deferred Phase 3)** — list Feature Films & Episodic Series (`Season → Episode`), launch Novel-to-Screenplay Adapter. |
| `/projects/[slug]/film/[prodId]/script` | **Screenplay Editor & Breakdown (Deferred Phase 3)** — TipTap Screenplay mode (`INT./EXT.`, 1/8th-page counter), right Breakdown Inspector, Fountain/FDX/PDF export. |
| `/projects/[slug]/film/[prodId]/stripboard` | **Stripboard, DOOD & Call Sheets (Deferred Phase 3)** — color-coded shooting-day scheduler, Day-out-of-Days matrix, Call Sheet & Shooting Continuity PDFs. |
| `/projects/[slug]/film/[prodId]/storyboard` | **Shot List, Storyboard & Browser Animatic (Deferred Phase 3)** — `ShotCard` grid, Storyboard PDF, HTML5 `<canvas>` Timed Animatic player & AI Prompt Shot-Package export. |
| `/projects/[slug]/settings` | Project metadata, Enabled Modules (`Novel` / `Comic` / `Film`), Book manager, Timeline Calendar/Mode settings, Collaborators (Slice 010), Trash & Restore. |
| `/me` | User profile, editor preferences (font, size, theme, timezone), password/2FA/connected Google account. |

## Three-Pane Studio Shell (Desktop) + Responsive Support
```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Top Bar: [Project Switcher] [Outliner|Write|Bible|Timeline|Media|Comics]│
│          [Cmd+K Search]  [⚠ 2 Conflicts]  [Word Goal: 1,420/2,000] [Me] │
├──────────────────┬───────────────────────────────────┬──────────────────┤
│ Left Binder      │ Main Workspace Canvas             │ Right Inspector  │
│ (Collapsible)    │                                   │ (Collapsible)    │
│                  │  • Outliner Table / Corkboard     │  • Scene Meta    │
│  Book 1          │  • TipTap Scene Editor            │  • Beats         │
│   ▸ Act I        │  • Story Bible Detail             │  • Timeline Sync │
│     ▾ Ch 1       │  • Swimlane Timeline              │  • Context Bible │
│       • Sc 1 ●   │  • Media Gallery                  │  • Scene Gallery │
│       • Sc 2 ●   │  • Comic Page Canvas              │  • Snapshots     │
│   ▸ Ch 2         │                                   │                  │
│  ───────────     │                                   │                  │
│  Story Bible     │                                   │                  │
│  Timeline        │                                   │                  │
│  Trash           │                                   │                  │
└──────────────────┴───────────────────────────────────┴──────────────────┘
```
- **Focus Mode (`F11` or `Cmd/Ctrl+Shift+F`):** Smoothly collapses Top Bar, Left Binder, and Right Inspector so only your prose remains.
- **Tablet & Mobile (< 1024 px):** Left Binder and Right Inspector become slide-over drawers; Scene Editor, Story Bible reading/quick-notes, and Timeline review remain fully usable on mobile screens (≥ 360 px, tap targets ≥ 44 px).

## Visual Language, Tokens & Accessibility
- **Design Tokens (`apps/web/src/styles/tokens.css`):** Strict semantic variables (`--bg-canvas`, `--bg-paper`, `--bg-panel`, `--text-primary`, `--text-muted`, `--accent-ink`, `--status-idea`, `--status-finalized`, `--conflict-error`, `--conflict-warning`). Zero hard-coded hex values in components; automated unit test enforces **WCAG 2.2 AA** contrast ratios across all 3 themes (`Light`, `Warm Sepia`, `Dark`).
- **Typography:**
  - UI: crisp geometric sans (`Inter` + `Noto Sans Devanagari` fallback).
  - Manuscript prose (author selectable): `Literata` / `Source Serif 4` / `Noto Serif Devanagari` / `JetBrains Mono` (for draft/typewriter feel), generous `1.7–1.85` line height for clean Devanagari matra clearance.
- **Essential Keyboard Shortcuts:**
  - `Cmd/Ctrl+K`: Universal Command Palette (jump to any Scene, Character, Location, Event, or action)
  - `Cmd/Ctrl+S`: Instant save + optional snapshot prompt
  - `Cmd/Ctrl+Shift+F`: Toggle Focus Mode
  - `Cmd/Ctrl+Shift+T`: Quick "Place Current Scene on Timeline" dialog
  - `@` / `#` / `!` inside Editor: Quick-mention Character / Location / Item
