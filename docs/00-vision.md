# 00 · Vision & Scope

## Mission
**Story Studio (`https://studio.malayonlineclasses.in`)** is a professional, self-hosted novel-writing, worldbuilding, timeline-continuity, and visual-storytelling studio. It lets an author plan, outline, write, and revise full-length novels or multi-book series, organize rich text-first Story Bibles with attached visual galleries, keep every character's location and chronology conflict-free through an intuitive Timeline Editor, and — once prose is finalized — automatically transform selected novel passages and visuals into structured comic pages.

## Core Pillars
1. **Professional Novel Craft (Text-First):** Full hierarchy from Universe/Series → Book → Part/Act → Chapter → Scene with Binder, Outliner, Corkboard, distraction-free Rich-Text Editor, beats, revision snapshots, word-count targets, and a clear status pipeline (`Idea → Outline → First Draft → Revised → Finalized`).
2. **Rich Story Bible + Visual Galleries:** First-class worldbuilding for Characters, Hierarchical Environments/Locations (with travel times), Items/Artifacts, Factions, Lore/World Rules, Plotlines/Arcs, and Entity Relationships — every entry text-first like a real novel, paired with a shared Project Media Library so artwork can be tagged, curated, and reused everywhere.
3. **Effortless Timeline & Automatic Continuity Protection:** A human-friendly Timeline Editor (supporting Real Calendar, Story Days/Time-of-Day, Custom Fantasy Calendars, and Relative/Simultaneous grouping) fed effortlessly from Scenes or directly on Swimlanes (by Character, Location, or Plotline), backed by an automatic Continuity Engine that catches impossible overlaps — like a character being in two places at once, impossible travel gaps, lifespan violations, or duplicated unique items.
4. **Comic Creation from Finalized Novels (Final Phase):** Once prose is finalized and visuals are gathered, select finalized passages and auto-generate structured comic pages (mapping narration to caption boxes, dialogue to character speech/thought bubbles, and visuals to smart panel layouts), refine on a visual canvas, and export print/digital comics (PDF, CBZ, PNG) with a pluggable path to vertical Webtoon strips.
5. **Zero Cost, Full Ownership, Full Unicode:** Self-hosted on `home-cloud` at ₹0/month with zero paid APIs, full Unicode/Devanagari writing & export support, complete export portability (DOCX, EPUB, PDF, Markdown, Story Bible, full ZIP backup), and private-first access architected cleanly for future collaborators or multiple writers.

## Users (Personas)

| Persona | Phase | Needs |
|---|---|---|
| **Lead Author (Owner)** | v1 (Day 1) | Create/open multiple novel or series projects privately; outline fast; write distraction-free; organize characters/worlds + galleries; place events on a timeline effortlessly and spot continuity bugs instantly; export publisher-ready manuscripts; turn finalized scenes into comics later |
| **Collaborator (Editor / Illustrator / Beta Reader)** | Future (data model Day 1) | Invited to a specific project with scoped permissions (e.g., illustrator uploads/tags gallery visuals & adjusts comic panels; editor reviews drafts & leaves notes) |
| **Additional Writers** | Future (data model Day 1) | Own isolated private projects when/if sign-up is opened later |

## In Scope (Full Roadmap)
- Private authenticated studio (Email + Google OAuth + TOTP 2FA; sign-up closed by default, invite/multi-user ready)
- Multi-book Series/Universe → Book → optional Part/Act → Chapter → Scene hierarchy (zero-friction 1-book default)
- Binder Tree, Outliner Table, Corkboard Cards, Distraction-free Rich-Text Editor (TipTap), Scene Beats, Revision Snapshots, Word-Count Goals, Status Pipeline (`Idea → Finalized`), Search & Replace
- Full Story Bible: Characters, Hierarchical Environments/Locations + Travel Routes, Unique Items/Artifacts, Factions, Lore/World Rules, Plotlines/Arcs, Typed Relationships, Research Notes
- Shared Project Media Library on `/srv/hdd` with WebP thumbnails, high-res originals, tagging, focal-point hints, Art-Direction/Prompt notes, and per-entity/scene galleries
- Timeline Editor with 4 Story-Time modes, bidirectional Scene ↔ Timeline sync, Character/Location/Plotline swimlanes, Character Journey & Location History views
- Deterministic Continuity Conflict Engine (location overlap with tree containment, impossible travel gaps, lifespan/state checks, unique-item overlap, flashback vs manuscript order) + Dismiss-with-Reason
- Full Export Suite: DOCX, EPUB, Unicode/Devanagari-safe PDF, Markdown, Story Bible export, Full Project Portable ZIP (JSON + media)
- Final Phase Comic Studio: Auto-beat extraction from finalized scenes, auto-page generation with smart panel templates, visual canvas editor (crop/pan/zoom + speech/thought/caption bubbles + Devanagari lettering), PDF/CBZ/PNG exports, pluggable Webtoon strip exporter
- Local zero-minute CI (`just gate` via multi-repo `hc-gate`) and isolated production deployment on `home-cloud`

## Out of Scope (v1, Clean Seams Preserved)
- **Film / Screenplay, Stripboard & Storyboard Studio (Future Phase 3 — Slices `013`–`015`, deferred, see `docs/11-film-and-screenplay.md`):** Standard `INT./EXT.` screenplay editor (Feature & Episodic Series), Novel-to-Screenplay adapter, color-coded script breakdown, Stripboard/DOOD/Call Sheets, Costume/State continuity, Shot List & Storyboard PDF, 100% in-browser timed Animatic, and AI Video Prompt/Shot-Package export — plugging cleanly into the shared core with ~0 extra idle RAM (ADR-0007), without delaying Novel or Comic delivery.
- Public reader marketplace / public chapter publishing / SEO storefront
- Paid external AI writing or AI image-generation APIs (Art-Direction/Prompt notes + a clean provider interface leave room for free local ComfyUI/SD or BYOK later)
- Real-time Google-Docs-style multi-cursor simultaneous editing (autosave with optimistic version locking is used instead)
- Paid subscriptions or billing gateways

## Success Metrics
- Author can create a new novel project, outline 10 chapters, link characters & environments, and place events on the timeline in < 15 minutes with zero manual time math.
- Continuity Engine catches 100% of seeded simultaneous-location, impossible-travel, lifespan, and unique-item conflicts with zero false positives for *Mentioned-only* characters or parent/child location containment.
- Autosave completes in < 300 ms with zero lost keystrokes on reload or concurrent-tab edits.
- English and Hindi/Devanagari prose exports cleanly to DOCX, EPUB, and PDF with proper Devanagari ligature shaping.
- Final Phase: selecting a finalized 1,000-word dialogue+narration scene with linked artwork produces an editable multi-page comic draft in < 5 seconds and exports crisp 300 DPI PDF/CBZ/PNG.
- Production stack runs stably inside `home-cloud`'s `apps` VM using ≤ 1.5 GiB steady-state RAM, with zero downtime to `malayonlineclasses.in` and proven backup/restore drills.
