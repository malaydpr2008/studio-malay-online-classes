# 02 · Novel Structure, Outliner & Writing Studio

## Hierarchy: Single Book with Zero Friction, Series When You Grow
Every workspace inside Novel Studio is a **Project** (representing a standalone novel or a shared multi-book Universe/Series):

```text
Project (Universe / Series)
├── Story Bible (shared across all books in the project)
├── Project Media Library (shared across all books & comics)
├── Master Timeline (shared across all books, filterable per book)
├── Comic Issues (Final Phase — built from finalized scenes)
└── Books (1 book auto-created on project creation; add Book 2, 3… anytime)
    └── Parts / Acts (optional grouping — e.g. Act I, Act II, Act III)
        └── Chapters (ordered, numbered or custom-titled, optional synopsis)
            └── Scenes (the atomic unit of writing, outlining, timeline sync, and comics)
```

**Zero-friction single-book rule:** When you create a new novel project, Book 1 and Chapter 1 / Scene 1 are ready immediately, and the Book switcher stays compact until you explicitly add a second book. Parts/Acts are strictly optional — a Book can hold Chapters directly or group them under Parts.

## Scene Anatomy (Everything One Scene Knows)
A **Scene** is the bridge between prose writing, outlining, the Story Bible, the Timeline, and the Comic Creator:

| Field | Purpose |
|---|---|
| `title` & `synopsis` | Short scene label and 1–3 sentence summary shown in Outliner & Corkboard |
| `status` | Workflow stage: `idea` → `outline` → `first_draft` → `revised` → `finalized` (Comic Creator pulls from `finalized` scenes!) |
| `content_json` + `content_text` | Structured TipTap ProseMirror JSON (source of truth) + indexed plain text for search & word counts |
| `word_count` & `target_word_count` | Auto-computed Unicode-aware word count (accurate for English & Devanagari!) + optional target |
| `pov_character` | Optional Point-of-View Character from the Story Bible |
| `primary_location` | Primary Environment/Location from the Story Bible |
| `linked_entities` | Characters (Present vs Mentioned), secondary Locations, Items, Factions, Lore, and Plotlines tagged on this scene |
| `beats` | Ordered list of scene beats / outline bullet points (`text`, `done`, optional beat type: `action` / `dialogue` / `reveal`) |
| `timeline_events` | Linked Timeline Event(s) — one-click **"Place on Timeline"** creates or updates the scene's timeline event automatically |
| `gallery` | Attached images from the Project Media Library (mood art, storyboard sketches, panel-ready visuals) with optional primary cover |
| `is_flashback` | Explicit flag when a scene intentionally occurs earlier in story time than surrounding chapters (silences false chronological order notices) |
| `author_notes` | Private margin/scratchpad notes never included in exports |

## Four Synchronized Studio Views
Every book can be worked on through four seamlessly synced views (changes in one update all others instantly):

### 1. Binder Tree (Persistent Left Sidebar)
- Collapsible hierarchy of `Books → Parts → Chapters → Scenes`, plus quick top-level sections for **Story Bible**, **Timeline**, **Media Library**, **Continuity**, **Exports**, and **Comics**.
- Drag-and-drop reordering of scenes within or across chapters/parts (using fractional/gap-indexed `sort_order` so moving 1 scene never rewrites the whole book).
- Visual status dot per scene + live rolled-up word counts per Chapter, Part, and Book.
- Quick "+" creation at any level, duplicate scene, split scene at cursor, merge consecutive scenes, and Soft Trash with restore.

### 2. Outliner Table (Bird's-Eye Structural Planner)
- Structured spreadsheet-like outline across an entire Book, Part, or Plotline filter:
  - Columns: Order / Title · Synopsis (inline editable) · Status badge · POV Character · Primary Location · Plotline tags · Timeline Slot (with conflict indicator!) · Word Count / Target progress bar · Visual count.
- **Filter & Group:** Filter by Status, POV Character, Location, Plotline, or "Missing Timeline Slot" / "Has Continuity Conflict".
- **Plotline Matrix View (Outline Grid):** Optional grid with Chapters/Acts as rows and Plotlines (Main Plot, Romance, Mystery, Character Arcs) as columns — letting you immediately see pacing gaps where a subplot disappears for 8 chapters!

### 3. Corkboard (Visual Index Cards)
- Card grid of chapters or scenes inside a selected Book/Part/Chapter.
- Each card displays: Scene cover thumbnail (if attached), Title, Synopsis, Status color stripe, POV avatar, Location chip, Timeline badge, and word count.
- Drag-and-drop cards to rearrange pacing visually — great for plotting acts and spotting visual rhythm before drafting.

### 4. Distraction-Free Scene Editor (Writing Mode)
- Built on **TipTap / ProseMirror** with a calm, editorial typography layout (configurable font family including crisp Noto Serif / Noto Sans Devanagari, font size, line height, page width, and Light / Dark / Warm Sepia themes).
- **Formatting tailored for novels:** Headings, bold/italic/underline/strikethrough, blockquotes (letters, poems, epigraphs), scene-break dividers (`* * *`), footnotes/author comments, and **optional Dialogue / Speaker Tagging** (lightweight inline mark so dialogue lines can optionally attribute a Character — helpful for voice consistency and supercharges the Comic Creator later without changing how the prose reads!).
- **Inline Entity Mentions (`@Character`, `#Location`, `!Item`):** Typing `@` pops up Story Bible characters to quick-link and auto-register them on the scene's participant list (hovering or clicking opens their card + gallery in the right inspector!).
- **Split Reference Pane / Inspector (Right Sidebar, collapsible):**
  - **Scene Details:** Status, POV, Location, Plotlines, Beats checklist (tick beats off as you write!), and **1-click "Place / Sync on Timeline"** bar showing live continuity status for this scene.
  - **Context Bible:** Instant cards + image thumbnails of every Character, Environment, and Item present in this scene — no tab-switching mid-paragraph!
  - **Scene Gallery:** Attach or browse visuals for this scene right beside the text.
  - **Snapshots:** One-click "Take Snapshot" + side-by-side text diff & restore against any previous revision.
- **Focus / Typewriter Mode:** Hides both sidebars, centers active paragraph, shows subtle live word count & session goal bar.

## Writing Productivity & Revision Tools
- **Word-Count Goals & Writing Log:** Book target (e.g., 80,000 words), optional deadline, daily writing target, automatic daily word-count delta log, and visual streak calendar.
- **Project-Wide Search & Replace:** Full-text PostgreSQL search (`tsvector` + Unicode-safe `ILIKE`/trigram) across Scenes and Story Bible with regex/case/whole-word options and safe previewed bulk replace (e.g., renaming a character or city everywhere in a 100k-word novel).
- **Revision Snapshots:** Manual named snapshots + automatic periodic safety snapshots; diff view highlights additions/deletions cleanly; restore creates a fresh snapshot of current text first so nothing is ever lost.
- **Soft-Delete Trash:** Deleted scenes, chapters, or Story Bible items move to Project Trash for 30 days (or manual permanent purge).
