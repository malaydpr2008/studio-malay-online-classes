# 00 · Vision & Scope

## Mission
**Story Studio (`https://studio.malayonlineclasses.in`)** is a private, self-hosted studio for building whole story **universes**: plan and write novels, novellas, short stories and anthologies; keep a deep Story Bible of characters, places, objects, creatures, cultures, languages, magic and lore with visual galleries and maps; keep every character's place, look, condition and knowledge straight through a timeline that guides the writer; and later turn finished stories and their art into comics automatically, and then into films. **Novel first.** Comics come after the novel tools are solid; films (including AI filmmaking) after comics.

## Core pillars
1. **Professional novel craft (text-first):** Universe → Series → Work → Part → Chapter → Scene, front/back matter, Binder, Outliner (plotline matrix, pacing graph, structure templates), Corkboard, distraction-free editor (English + Devanagari), autosave that never loses words (even offline), snapshots, whole-book drafts, search & replace, goals.
2. **A world as big as you need:** Story Bible with built-in and custom kinds, wiki-style links and backlinks, typed relationships and family trees, looks/outfits/conditions, facts that change over time, maps, glossary, notes inbox, and a shared private media library.
3. **Timeline as guide and guard:** flexible calendars (story days, real dates, custom eras), scene sync, swimlanes, **world state at any moment** (where everyone is, what they wear, carry, know), the **Scene Context** panel while writing, and a deterministic continuity engine (7 rules) that advises but never blocks.
4. **Your work, everywhere you keep it:** publisher exports (DOCX, EPUB, PDF), a printable hardcopy pack, and a **two-way offline Project Folder** on another PC; the website stays the source of truth.
5. **Comics without manual arranging (after the novel phase):** stories + media → editable adaptation script → automatic, timeline-aware art matching → automatic page layout and lettering → canvas polish with locks → PDF/CBZ/PNG/Webtoon.
6. **Zero cost, full ownership:** self-hosted on `home-cloud` at ₹0/month, no paid APIs without the owner's yes, no AI on this server, private by default.

## Users
| Persona | Phase | Needs |
|---|---|---|
| **Lead Author (Owner)** | Day 1 | Everything above, privately, fast, in English and Hindi. |
| **Collaborators** (editor, illustrator, beta reader) | Slice 013 (data model from day 1) | Scoped access to one universe; comments; illustrators manage art and comics; readers never see secrets. |
| **Additional writers** | Later, if sign-up opens | Their own private universes. |
| **Implementing agents** | During the build | Exact, ordered docs: start at `docs/guides/00-start-here.md`. |

## In scope (full roadmap, `docs/08-slice-roadmap.md`)
Slices 000–013 (novel phase incl. launch and collaboration), 014–016 (comics).

## Out of scope for now (seams kept)
- **Film / screenplay / storyboard / animatic** (Slices 017–019, deferred; `docs/11-film-and-screenplay.md`, `docs/domain/10-film-reserved.md`).
- **AI generation:** never on this server; only on a second PC when the owner sets it up (Slice 020). Paid AI only with the owner's explicit yes.
- **Video and audio media:** not until the owner has a static IP and serves without Cloudflare (Slice 021, ADR-0011).
- Public publishing/storefront, payments, real-time multi-cursor editing (optimistic revisions are used instead).

## Success metrics
- New universe → 10 chapters outlined, cast linked, scenes placed on the timeline in < 15 minutes with no time math.
- Continuity engine reports exactly the golden universe's expected conflicts (`docs/guides/04-testing-and-golden-universe.md` §4.1) and none of its safeguard cases.
- Autosave p95 < 300 ms; zero lost words across reload, offline periods and two-tab edits.
- Scene Context shows correct place/look/items/knowledge for every golden world-state check.
- English + Hindi export to DOCX/EPUB/PDF with correct Devanagari shaping; offline folder round-trip loses nothing.
- Comics phase: a 1,000-word finalized scene with art becomes an editable comic draft in < 5 s and exports at 300 DPI.
- Production ≤ 1.5 GiB steady-state RAM; no impact on `malayonlineclasses.in`; restore drills pass.
