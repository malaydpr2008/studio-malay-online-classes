# 08 · Vertical Slice Roadmap

Each slice is one Spec Kit feature following `/slice-kickoff NNN` (`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-checklist` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement`) and `/slice-wrapup`. Every slice MUST pass `just gate` as its PR check on the first PC's runner `dev-pc` before merging to `main`; the server's `hc-gate` then re-runs it on `main` in a clean throwaway `ci-base` Incus VM before anything goes live (0 billed GitHub minutes, `home-cloud` D20).

Status: ⬜ not started · ⏸ deferred · 🟨 spec · 🟦 in progress · ✅ done

| # | Slice | Depends on | Status |
|---|---|---|---|
| 000 | Foundation & Local CI Gate (`just gate` + multi-repo `hc-gate`) | — | ⬜ |
| 001 | Accounts, Auth & Private Project Workspace | 000 | ⬜ |
| 002 | Novel Hierarchy, Binder, Outliner & Corkboard | 001 | ⬜ |
| 003 | Distraction-Free Scene Editor, Beats, Snapshots & Search | 002 | ⬜ |
| 004 | Story Bible (Characters, Hierarchical Environments, Items, Lore, Plotlines, Relationships) | 003 | ⬜ |
| 005 | Shared Project Media Library & Entity/Scene Galleries | 004 | ⬜ |
| 006 | Timeline Editor (Unified Story-Time, Scene Sync & Swimlanes) | 004 | ⬜ |
| 007 | Continuity Conflict Engine & Inspector | 006 | ⬜ |
| 008 | Novel & Story Bible Exports + Portable Project ZIP Backup | 005, 007 | ⬜ |
| 009 | Production Ops & Launch on `home-cloud` (`studio.malayonlineclasses.in`) | 001 *(deployable early — right after 003 or 007!)* | ⬜ |
| 010 | Collaboration & Multi-Writer Readiness | 005, 009 | ⬜ |
| 011 | Comic Creator I — Finalized Prose Beat Extractor & Auto-Page Builder *(Final Phase)* | 005, 008 | ⬜ |
| 012 | Comic Creator II — Visual Canvas Editor & High-Res Exports *(Final Phase)* | 011 | ⬜ |
| 013 | Film I — Screenplay Editor, Series Structure & Novel-to-Screenplay Adapter *(Future Phase 3)* | 004, 006 | ⏸ deferred (ADR-0007) |
| 014 | Film II — Color-Coded Script Breakdown, Look/State Continuity & Stripboard/Call Sheets *(Future Phase 3)* | 007, 013 | ⏸ deferred (ADR-0007) |
| 015 | Film III — Shot List, Storyboard, In-Browser Animatic & AI Prompt Package *(Future Phase 3)* | 005, 014 | ⏸ deferred (ADR-0007) |

---

### 000 · Foundation & Local CI Gate (`just gate` + multi-repo `hc-gate`)
- **Goal:** A clean, working monorepo skeleton + local dev VM environment + `just gate` as PR check on the first PC's runner `dev-pc` and as go-live check in the multi-repo `hc-gate` (throwaway `ci-base` VMs; 0 billed GitHub minutes, `home-cloud` D20) before any feature code is written.
- **Scope:** Monorepo layout (`apps/web`, `apps/api`, `packages/api-client`, `infra/docker`, `scripts`); Django 5.2 + DRF + `drf-spectacular` + Celery/Redis skeleton with `/api/v1/health/` and OpenAPI export; Next.js 16 (App Router, TS strict, Tailwind v4 tokens for Light/Sepia/Dark + AA contrast test) skeleton with `/healthz`; `packages/api-client` OpenAPI codegen; `compose.dev.yml`, `compose.ci.yml`, `Caddyfile.dev`, `Caddyfile.prod`; pinned gate toolbox `infra/docker/gate/Dockerfile`; `justfile` + `scripts/gate/{gate.sh,steps.sh}`; `home-cloud` extension to support `studio-malay-online-classes` in `hc-gate` (sharing the single-run lock) and a lightweight isolated dev VM on this Ubuntu server.
- **Out:** Real auth or novel features.
- **Acceptance:** `just gate` passes inside a clean throwaway `ci-base` VM (`hc-gate`, `main` commits) and in the PR workflow on the first PC's runner `dev-pc` (`home-cloud` D20), refuses a deliberately failing test in both, and logs the result cleanly with 0 billed GitHub minutes. Development uses the dev VM from `home-cloud` S22.

### 001 · Accounts, Auth & Private Project Workspace
- **Goal:** The owner can sign in securely and create, open, edit metadata for, archive, or trash Novel/Series projects.
- **Scope:** Custom `User` model, `django-allauth` headless (Email + Password, Google OAuth, TOTP 2FA), `ALLOW_SIGNUPS=false` default toggle, `/auth/login`, `/auth/mfa`, `/me` settings (theme, font, timezone); `Project` (including `enabled_modules`, default `["novel"]`, ready for `"comic"` and `"film"` without extra clicks) & `ProjectMember` (`owner|editor|illustrator|reader`) with strict backend queryset scoping & permission classes; Projects Dashboard (`/`) with create/open/archive/soft-delete; auto-creation of Book 1 + Chapter 1 + Scene 1 when `"novel"` is enabled.
- **Acceptance:** Unauthenticated requests cannot access any project API or page; owner signs in, creates a novel project, opens it, and a second test user receives 403/404 on that project.

### 002 · Novel Hierarchy, Binder, Outliner & Corkboard
- **Goal:** Full structural planning for a standalone novel or multi-book series using synchronized Binder, Outliner Table, Plotline Matrix, and Corkboard views.
- **Scope:** `Book`, optional `Part`, `Chapter`, `Scene` metadata (`title`, `synopsis`, `status` pipeline `idea→outline→first_draft→revised→finalized`, `target_word_count`, `is_flashback`, `sort_order`), persistent 3-pane Studio Shell, drag-and-drop Binder tree reordering across chapters/parts, Outliner Table (inline synopsis/status editing, filters, rolled-up word counts), Corkboard card grid with drag-drop reorder, split/merge/duplicate scene, Soft Trash & Restore.
- **Acceptance:** Author creates a multi-chapter outline across 2 parts, reorders scenes via drag-and-drop in Binder and Corkboard, filters by status in Outliner, and trash/restore preserves all scene data (pytest + Playwright E2E).

### 003 · Distraction-Free Scene Editor, Beats, Snapshots & Search
- **Goal:** Professional long-form novel drafting with TipTap, Unicode/Devanagari comfort, autosave safety, scene beats, snapshots, word-count goals, and project-wide search/replace.
- **Scope:** TipTap/ProseMirror rich-text editor (`content_json` + `content_text` + Unicode-aware word counter including Devanagari), inline formatting + scene breaks + optional Dialogue Speaker mark, Light/Sepia/Dark themes + Focus Mode (`Cmd/Ctrl+Shift+F`), debounced autosave with `revision` optimistic lock (`409 Conflict` side-by-side resolution), `SceneBeat` checklist in right Inspector, manual + automatic `SceneSnapshot` with text diff & restore, `WritingSessionLog` daily progress & book target bar, project-wide Search & previewed Replace, `Cmd/Ctrl+K` Command Palette.
- **Acceptance:** Drafting English and Hindi/Devanagari prose autosaves in < 300 ms, survives reload, resolves a two-tab concurrent edit without silent loss, diffs/restores snapshots, and updates daily word counts accurately.

### 004 · Story Bible (Characters, Hierarchical Environments, Items, Lore, Plotlines, Relationships)
- **Goal:** Complete text-first worldbuilding codex deeply linked to the Outliner and Scene Editor.
- **Scope:** Full CRUD + custom JSON fields + aliases + tags for `Character` (with `birth_tick`/`death_tick` lifecycle), hierarchical `Location` tree (`World → Region → City → Building → Room`, `atmosphere_notes`, `is_mobile`) + `LocationRoute` travel durations, `StoryItem` (`is_unique` flag), `Faction`, `LoreEntry`, `Plotline` (color-coded, powers Outliner Plotline Matrix), `EntityRelationship` (list + interactive graph view); `SceneEntityLink` (`pov|present|mentioned`); `@Character`/`#Location`/`!Item` inline mentions in TipTap editor; right-sidebar Context Bible cards showing active scene entities; auto-computed Appearances tab on every entity page.
- **Acceptance:** Author creates nested locations with travel routes, links characters (Present vs Mentioned) and unique items inside a scene via `@`/`#` or Inspector, sees their Context Bible cards beside the prose, and views complete appearances on each entity page.

### 005 · Shared Project Media Library & Entity/Scene Galleries
- **Goal:** Upload artwork once into a private project Media Library and curate visual galleries across every Character, Environment, Item, Faction, Lore entry, and Scene.
- **Scope:** `MediaAsset` & `AssetAttachment` models; authenticated drag-drop upload to `/srv/hdd/media/studio-malay-online-classes/<project_id>/` (magic-byte validation, EXIF GPS strip, 25 MB limit); Celery + Pillow task generating `thumb` (400px WebP) and `web` (1600px WebP) while preserving high-res original; private streaming via Django auth + Caddy `X-Accel-Redirect`; tags, focal-point picker (`focal_x`, `focal_y`), Art-Direction/Prompt notes; Media Library browser + per-entity/scene Visual Gallery component (reorder, set primary cover/avatar shown on Corkboard, Binder & Story Bible).
- **Acceptance:** Uploading a PNG/JPEG creates crisp WebP thumbnails asynchronously, refuses unauthenticated direct access to media files, allows attaching the same image to both a Character and a Scene without file duplication, and displays primary covers in Corkboard & Story Bible.

### 006 · Timeline Editor (Unified Story-Time, Scene Sync & Swimlanes)
- **Goal:** Effortless chronological planning fed from Scenes or directly on an interactive visual Swimlane Timeline.
- **Scope:** `TimelineConfig` (4 modes: Story Days + Time-of-Day presets default, Real Calendar, Custom Era/Calendar, Relative/Simultaneous grouping), `TimelineEvent` (`[start_tick, end_tick]`, `display_time_label`, relative anchors, simultaneous groups), `EventParticipant` (`pov|present|mentioned`, `state_effect`), `EventItem`, `EventPlotline`; 1-click **"Place / Sync on Timeline"** bar inside Scene Editor & Outliner (auto-inherits scene characters, location, items, plotlines); interactive Swimlane Canvas switching between **By Character**, **By Location**, and **By Plotline** with zoom, horizontal drag-reschedule, off-screen event creation, and "Turn Event into Scene"; auto-computed **Character Journey** and **Location History** tabs on Story Bible pages.
- **Acceptance:** Author syncs 5 scenes to the timeline in < 1 minute without manual math, adds an off-screen event, switches swimlanes across Character/Location/Plotline, drags an event to a new day, and sees Character Journey update automatically.

### 007 · Continuity Conflict Engine & Inspector
- **Goal:** Automatic, deterministic detection of character positioning and timeline contradictions with zero false-positive noise.
- **Scope:** Pure Python `apps/api/timeline/continuity.py` + `ContinuityConflict` model with stable `fingerprint`; all 5 rules: (1) Simultaneous Location Overlap with Location Tree Containment (`City` vs `City > Room` compatible; sibling rooms conflict; `mentioned` ignored), (2) Impossible Travel Gap via Dijkstra over `LocationRoute` (inheriting ancestor routes), (3) Character Lifespan / Death-Exit Conflict, (4) Unique Item Overlap (`is_unique=True`), (5) Manuscript vs Chronology Order Notice (cleared by `is_flashback=True`); automatic re-evaluation on timeline/entity mutation; top-bar conflict counter, inline Scene warning banner, Continuity Inspector drawer with 1-click jump, "Change to Mentioned Only", and "Dismiss as Intentional (with reason)".
- **Acceptance:** Comprehensive pytest suite proves all 5 conflict types + every safeguard (parent/child containment, mentioned-only, non-unique item, flashback flag, persistent dismissal fingerprint); E2E test places a character in two cities at overlapping times, sees the live conflict banner, fixes one event's time, and sees the conflict resolve automatically.

### 008 · Novel & Story Bible Exports + Portable Project ZIP Backup
- **Goal:** Publisher-ready exports for novels and Story Bibles plus lossless full-project portability.
- **Scope:** `ExportJob` model + Celery worker tasks + Exports UI; Novel exports: **DOCX** (`python-docx`, clean manuscript typography), **EPUB** (`ebooklib`, chapters + cover + TOC), **PDF** (`WeasyPrint` + Pango/HarfBuzz with Noto Serif/Sans Devanagari fonts), **Markdown**; Story Bible & Timeline export (Markdown + PDF); **Full Project Portable ZIP** (JSON manifest + all media originals) + **Project ZIP Import** to clone/restore an entire project cleanly.
- **Acceptance:** Exporting an English + Hindi/Devanagari multi-chapter novel produces valid DOCX, EPUB (passes epub structural check), and PDF with intact Devanagari shaping; exporting and re-importing a Project ZIP reproduces all scenes, Story Bible entities, timeline events, and gallery images faithfully.

### 009 · Production Ops & Launch on `home-cloud` (`studio.malayonlineclasses.in`)
- **Goal:** Go live privately at `https://studio.malayonlineclasses.in` inside the existing `home-cloud` `apps` VM without affecting `malayonlineclasses.in`.
- **Scope:** `compose.prod.yml` (`studio-prod`), `.env.prod.example`, `Caddyfile.prod`, `scripts/prod/{smoke.sh,restore-check.sh}`; coordinated `home-cloud` changes: host PostgreSQL `studio_db` + `studio_user` (included in `pgBackRest` + nightly `pg_dump` + `restic`), `/srv/hdd/media/studio-malay-online-classes/` virtiofs mount into `apps` VM, `edge.json` ingress for `studio.malayonlineclasses.in` on existing Cloudflare Tunnel `moc-prod`, `hc-apps` / `hc-studio` deploy & rollback commands, `hc-watch` health/alert integration, restore drill proof, and RAM/CPU measurement verifying ≤ 1.5 GiB steady-state and zero impact on `malayonlineclasses.in`. *(Can be scheduled right after Slice 003 or 007 so you can write live immediately!)*
- **Acceptance:** `https://studio.malayonlineclasses.in` serves over HTTPS with strict CSP and login gate, Google OAuth + 2FA work, `malayonlineclasses.in` stays 100% unaffected across deploy/reboot, and a restore drill proves zero data loss.

### 010 · Collaboration & Multi-Writer Readiness
- **Goal:** Unlock inviting collaborators (editors, illustrators, beta readers) to specific projects and optionally opening multi-writer sign-ups.
- **Scope:** Project invitation flow via Brevo SMTP (time-limited token links), Collaborator Management UI (`owner|editor|illustrator|reader` role enforcement — e.g., `illustrator` can upload/tag media & edit comics but cannot delete chapters; `reader` is read-only), inline Scene/Gallery review comments, audit trail of collaborator changes.
- **Acceptance:** Owner invites an illustrator and an editor to Project A; each sees only Project A with their exact scoped permissions and cannot access Project B.

### 011 · Comic Creator I — Finalized Prose Beat Extractor & Auto-Page Builder *(Final Phase)*
- **Goal:** Automatically turn selected finalized novel scenes/passages and associated artwork into structured multi-panel comic pages.
- **Scope:** `ComicIssue`, `ComicPage`, `ComicPanel`, `PanelOverlay` models; wizard selecting **`Finalized`** scenes or highlighted paragraphs; deterministic Beat Extractor (`comics/extractor.py`) splitting dialogue (with speaker attribution → Character) vs narration (caption boxes) vs SFX; Visual Matcher pairing scene/character/location gallery assets (using `focal_x/focal_y` crop hints & `panel-ready` tags); Smart Page Paginator (`comics/paginator.py`) laying out Western LTR or Manga RTL multi-panel templates (`splash_1`, `duo`, `trio_top_wide`, `grid_2x2`, `five_cinema`, `grid_3x2`) with smart initial bubble coordinates avoiding focal points; Beat Review Sheet.
- **Acceptance:** Selecting a finalized 1,000-word dialogue + narration scene with linked visuals automatically generates a balanced multi-page comic issue in < 5 seconds with accurate speaker bubbles, caption boxes, and paired artwork.

### 012 · Comic Creator II — Visual Canvas Editor & High-Res Exports *(Final Phase)*
- **Goal:** Interactive visual fine-tuning of every comic page and crisp 300 DPI print/digital comic exports (plus pluggable vertical Webtoon strips).
- **Scope:** Interactive HTML5/SVG Comic Page Canvas Editor: page strip reorder/add/delete, 1-click template swap with art/bubble reflow, drag-drop Media Library image onto panel, pan/zoom crop editor, drag/resize/rotate speech/thought/shout/whisper/caption/SFX bubbles and draggable pointer tails, inline text editing with bundled Latin + Devanagari comic fonts; Celery server-side renderer (`Pillow` + `libraqm0` / `WeasyPrint`) exporting **300 DPI PDF**, **CBZ**, **PNG ZIP**, and pluggable **Vertical Webtoon Strip** PNGs.
- **Acceptance:** Author edits panel crops and moves speech bubbles with English + Hindi/Devanagari dialogue on the canvas, saves, and downloads crisp PDF, CBZ, PNG, and Webtoon strip exports with properly shaped Devanagari text and zero bubble clipping.

### 013 · Film I — Screenplay Editor, Series Structure & Novel-to-Screenplay Adapter *(Future Phase 3, Deferred)*
- **Goal:** Write industry-standard feature films or multi-episode web series inside Story Studio — standalone or adapted from finalized Novel scenes — sharing the same Story Bible and Timeline (`docs/11-film-and-screenplay.md`).
- **Scope:** `Production` (`feature|short|series`), `Season`, `Episode`, `ScriptScene` (`INT./EXT.`, Location autocomplete, Time-of-Day, `CONTINUOUS` flag, `estimated_eighths` 1/8th-page counter & `1 page ≈ 1 min` timer); TipTap Screenplay Editor (Slugline, Action, Character + extensions, Parenthetical, Dialogue, Dual Dialogue, Transition, fast Tab/Enter flow, Unicode + Devanagari support); `screenplay/adapter.py` converting finalized Novel scenes into draft `ScriptScene`s (leaving the Novel immutable); bidirectional Timeline sync; **Fountain (`.fountain`)**, **Final Draft (`.fdx`)**, and **WeasyPrint Screenplay PDF** exports.
- **Acceptance:** Author creates a standalone 2-episode series OR adapts a finalized Novel chapter into a screenplay, syncs scenes to the Timeline, and exports valid `.fountain`, `.fdx`, and Devanagari-safe Screenplay PDF files.

### 014 · Film II — Color-Coded Script Breakdown, Look/State Continuity & Stripboard/Call Sheets *(Future Phase 3, Deferred)*
- **Goal:** Turn any script into a real pre-production plan with department breakdowns, wardrobe/injury continuity across out-of-order shooting days, Stripboard scheduling, DOOD, and Call Sheets.
- **Scope:** `BreakdownTag` color-coded tagging (Cast Red, Props Purple, Wardrobe, Makeup/Hair, Extras Yellow, SFX Blue, VFX Green, Stunts Orange, Vehicles, Sound) linked to Story Bible entities; `CharacterLook` presets + `EventParticipant.look_id`/`state_tags` + **Continuity Rule 6 (`state_continuity`)** detecting abrupt look/injury jumps across continuous story scenes; `ShootingDay` & `StripItem` drag-drop **Stripboard** (White/Yellow/Blue/Green strips grouped by Location & Day/Night decoupled from Story Order); auto-generated **Day-out-of-Days (DOOD)** cast grid, **Daily Call Sheet PDF**, and **Out-of-Order Shooting Continuity Sheet**.
- **Acceptance:** Tagging script elements updates department reports; moving scenes into out-of-order Shooting Days generates accurate DOOD + Call Sheet PDFs; an unexplained costume/injury jump across `CONTINUOUS` scenes triggers Continuity Rule 6 while prose-only projects see zero noise.

### 015 · Film III — Shot List, Storyboard, In-Browser Animatic & AI Prompt Package *(Future Phase 3, Deferred)*
- **Goal:** Plan visual shots and storyboards using the Shared Media Library, preview pacing via a Cloudflare-safe in-browser Animatic, and export structured crew/AI shot packages at ₹0 cost.
- **Scope:** `ShotCard` (`shot_number`, `shot_size`, `camera_angle`, `camera_movement`, `lens_mm`, `axis_note`, `lighting_note`, `audio_dialogue_cue`, `duration_seconds`, linked `MediaAsset` frame); Visual Storyboard grid + printable **Storyboard PDF**; **In-Browser Timed Storyboard Animatic Player** (100% client-side HTML5 `<canvas>` over existing private WebP frames with burnt-in subtitles, optional local audio file drop or browser Web Speech API preview, and client-side `.webm` download — **zero server video hosting/streaming or ffmpeg**); **Crew / AI Video Prompt Shot-Package Export** (JSON + Markdown per shot combining camera spec, location atmosphere, character look/state, and reference asset names).
- **Acceptance:** Author builds a 6-shot storyboard from Shared Media Library frames, plays the timed Animatic in-browser with subtitles + local audio/TTS preview, downloads a clean `.webm` locally without any server video traffic, and exports both Storyboard PDF and JSON/Markdown Shot Package.
