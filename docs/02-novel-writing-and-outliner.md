# 02 · Novel Writing: Works, Structure, Outliner & Scene Editor

> Product behaviour. Exact fields: `docs/domain/02-manuscript.md`. Rich text format and word count: `docs/domain/03-richtext.md`. Endpoints: `docs/13-api.md` §7.2. Screens: `docs/07-ui-and-information-architecture.md`.
> Slices: 002 (works & structure), 003 (editor, snapshots, drafts, search, offline buffer).

## 1. Structure: zero friction for one book, room for a whole universe
- A new universe opens straight into **Book 1 → Chapter 1 → Scene 1**. Series, Parts, front matter, more works: all optional, added when needed.
- Work kinds: novel, novella, short story, anthology (comic series later). See `docs/12-universe-and-world.md` §2.
- Chapters have a kind: chapter (numbered automatically), prologue, epilogue, interlude, appendix (not numbered).
- **Front/back matter pages** (title page, dedication, epigraph, foreword, maps, acknowledgments, author's note, glossary, appendices, about the author) are part of each work and go into exports.

## 2. The Scene (the unit of everything)
A scene is the unit of writing, outlining, timeline placement and comic adaptation. Beyond its prose it knows:
- **Workflow status:** idea → outline → first draft → revised → finalized (comics use finalized scenes by default).
- **POV character, POV mode (first, third limited, …), tense** — inherited from the work unless set.
- **Primary location**; **cast & tags** (present vs mentioned characters, items, factions, lore…).
- **Craft fields** (all optional): goal, conflict, outcome (yes / no / yes-but / no-and), value shift (−2…+2 + label like "hope → despair"), tension (1–5). They feed the **pacing graph** in the Outliner.
- **Beats** checklist, **plotlines**, **flashback** flag, **private author notes** (never exported), **target word count**.
- **Timeline** placement (Slice 007), **gallery** (Slice 006), **threads** anchors (Slice 010).

## 3. Four synced views of a work
1. **Binder** (left): Works → Parts → Chapters → Scenes and matter pages. Drag-and-drop anywhere allowed by the work kind; status dot, word counts rolled up; quick add; split / merge / duplicate scene; trash.
2. **Outliner** (table): one row per scene with inline-editable synopsis, status, POV, location, plotlines, timeline slot (+ conflict dot), words vs target, tension, value shift. Filters: status, POV, location, plotline, "no timeline slot", "has conflict". Extra views:
   - **Plotline Matrix:** chapters × plotlines, to spot a subplot vanishing for 8 chapters.
   - **Pacing graph:** tension and value shift per scene across the work.
   - **Structure guide:** pick a template (Three-Act, Hero's Journey, Save the Cat, Seven-Point, Kishōtenketsu); each beat shows where it *should* fall (% of target words) and where it *is* (linked scene).
3. **Corkboard:** index cards (cover image, title, synopsis, status stripe, POV avatar, location chip, timeline badge, words); drag to reorder.
4. **Scene Editor** (writing mode, §4).
Any change in one view shows in the others immediately (TanStack Query cache updates + server returns changed fragments).

## 4. Scene Editor
- TipTap editor, calm book typography, Light / Sepia / Dark, fonts incl. Noto Serif Devanagari, adjustable size/line height/width, Focus mode, typewriter scrolling.
- Formatting for fiction: emphasis, small caps, block quotes (letters, epigraphs), **verse** blocks (poems, songs), in-scene headings, scene breaks, footnotes, language marking (a Hindi phrase inside English prose), optional **dialogue speaker tags**.
- **Mentions:** `@` characters, `#` locations, `!` items (and `@` finds any kind). A new mention adds the entity to the scene's cast as *mentioned*; the inspector nudges: "3 characters mentioned — who is actually present?"
- **Right inspector tabs:** Details (status, POV, location, craft fields, plotlines) · **Context** (world state at this scene's moment, Slice 009) · Cast & Tags · Beats · Timeline (place/sync, Slice 007) · Threads (Slice 010) · Gallery (Slice 006) · Snapshots.
- **Autosave:** 1.5 s after typing stops (max every 10 s) with a revision check; conflicts show side-by-side choices; nothing is ever silently overwritten.
- **Offline buffer:** every unsaved change is also kept in the browser (IndexedDB) until the server confirms. If the network drops, a banner says "Offline — your text is safe in this browser" and retries; on reload the buffer is offered back.

## 5. Revision tools
- **Snapshots** per scene: manual named ones + automatic ones (every 30 minutes of editing, before restore/split/merge/import/bulk replace, when status becomes revised/finalized). Diff view, restore (current text snapshotted first).
- **Drafts (whole book):** "Freeze Draft 2" snapshots every scene at once; compare Draft 1 vs Draft 2 vs now, scene by scene.
- **Search & replace** across scenes, Bible, notes, events: whole word / case / regex, preview every match, replace selected ones as a background job (each touched scene snapshotted first).
- **Goals & log:** work target, deadline, daily target, daily words written, streak calendar.
- **Trash:** 30 days, restore anytime, owner can purge.

## 6. Bringing existing writing in, and getting it out
- **Import a manuscript** (Slice 011): DOCX, Markdown or TXT → preview of detected chapters and scenes (by headings or "Chapter N" pattern, scenes by `***`/`#` markers) → adjust → create.
- **Exports** (Slice 011): DOCX (standard manuscript format), EPUB, PDF (book or manuscript layout), Markdown, Story Bible, timeline CSV, hardcopy pack.
- **Offline Project Folder** two-way sync: `docs/14-offline-project-folder.md`.
