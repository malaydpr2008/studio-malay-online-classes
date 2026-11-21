# 12 · Universe & World (Big Worlds, Facts Over Time, Context While Writing)

> Product behaviour and reasons. Exact fields live in `docs/domain/04-world.md`, `06-timeline.md`, `07-knowledge.md`. Decisions: ADR-0008, ADR-0009, ADR-0010.

## 1. The goal: worlds as big as Middle-earth or the wizarding world
A **Universe** (database name: `Project`) holds everything about one creative world: many books, short stories, anthologies, comics and (later) films; thousands of characters, places and objects; and a history that may span ages. Everything made for the novels (characters, outfits, places and their looks, creatures, cultures, maps, events) is reused as-is for comics and films. Nothing is entered twice.

**Scale we design for** (tested with a generated universe in the gate): 2,000,000 words across 15 works · 1,500 characters · 3,000 locations (12 levels deep) · 20,000 timeline events · 10,000 images. Binder tree, entity lists, search and incremental continuity must stay fast at this size (`docs/guides/04-testing-and-golden-universe.md` §5 has the numbers).

## 2. Works inside a universe
| Work kind | Example | Structure |
|---|---|---|
| Novel | *The Brass Compass* (Book 1 of a series) | Parts (optional) → Chapters → Scenes; front and back matter |
| Novella | *The Night Train* | Chapters optional |
| Short story | *Night at Port Samudra* | Scenes directly |
| Anthology | *Tales of Aryavarta* | Holds short stories/novellas (one story may be in several anthologies) |
| Comic series | *The Brass Compass: Graphic Novel* | Comic issues (Slices 014–016) |
| Film / TV series | — | Reserved (Slices 017–019) |
**Series** group works in order (Book 1, 2, 3…). The **Story Bible, Media Library, Timeline and Maps belong to the universe**, so every work shares them. Filters ("only Book 2") are everywhere.

## 3. Story Bible: built-in and custom kinds
Built-in kinds: Characters, Locations (tree: world → continent → region → country → city → district → building → room, plus landmarks and vehicles), Items, Factions, Species & Creatures, Cultures, Languages (with a glossary of invented words), Religions, Magic/Tech Systems (rules, costs, limits), Titles & Ranks, Lore entries.
**Custom kinds:** the author can create new kinds with their own fields: "Spell" (incantation, effect, difficulty, inventor → character), "Wand" (wood, core, length, owner), "Potion", "Ship", "Prophecy"… They get the same features as built-ins: gallery, mentions, relationships, timeline, search, export.

Every entry is **text-first**: name + one line is enough to create it mid-sentence. Rich details are optional.

**Canon status** on entries and events: `canon`, `draft` (idea not committed), `alternate` (what-if), `retired` (cut, kept for reference). Continuity only checks canon and draft.

**Wiki-style links:** `@` mentions also work inside Bible descriptions and notes. Every entry has a **Backlinks** tab ("mentioned in 14 scenes, 3 lore entries").

**Relationships** are typed (parent of, spouse of, mentor of, member of, holds title, owns, worships, …) and can have a time range (a marriage that starts in Book 2). Family relations power a **Family Tree** view (generations up/down, optionally "as of" a story moment).

## 4. Facts that change over time (one source of truth)
Things change: Narsil breaks and is reforged; a castle is ruined after a battle; a character becomes queen, switches sides, loses an eye.
- **Lifecycle** (born, dies, returns from death) is a set of **timeline events**, not a field on the character.
- **Looks** (outfits, appearance stages, item conditions, location variants like "Hogwarts after the battle") are named entries with reference images; timeline events say which look a character wears at that moment.
- **Facts** (status, title, allegiance, residence, owner, condition…) have a "from" and "to" event or time.
- **Who holds an item** is computed from events and owner facts, never typed into a "current owner" box.

## 5. World State: "what is true at this moment?"
The studio can answer for any story moment T:
- where every character is (or was last seen), how old they are, whether they are alive;
- what they wear, what injuries they have, what items they carry;
- their titles/allegiances at that time;
- what secrets they know (Slice 010);
- who is in a given place.

Where you see it:
1. **Scene Context panel** (right inspector while writing): for the current scene's moment, a short card per character in the scene, e.g.
   > **Maya** · 17 · in *Old Observatory* since Day 3 · Morning · wearing *Rain-soaked blue coat* · injured: left arm · carries *Brass Compass* · does **not** know *Ravi is the thief*
   > *Changed since her last scene (Ch 2 · Sc 4): moved Devgarh Market → Old Observatory; picked up the Compass.*
2. **Timeline playhead:** drag a vertical line across the swimlanes; a side drawer shows the world state at that tick.
3. **Map time slider:** characters' markers move between pinned places as you slide through time; a character's **journey** is drawn as a path.

## 6. Who knows what (secrets) — Slice 010
Secrets (hidden identities, plans, prophecies, false beliefs) have a "truth" and a list of **knowledge events**: Aarav *learns* it on Day 5, Maya *suspects* it on Day 6, Ravi *tells* Meera on Day 7. Readers' knowledge is tracked too: the scene where the **reader** gets a hint or the full reveal.
- **Knowledge Matrix:** characters × secrets at a chosen time (knows / suspects / believes wrongly / doesn't know).
- **Continuity rule 7:** a character *acts on* a secret before learning it → warning.
- **Dramatic irony report:** scenes where the reader knows something the POV character does not.

## 7. Setups and payoffs (story threads) — Slice 010
Threads track promises made to the reader: Chekhov's guns, foreshadowing, mysteries, open questions. Each has anchors in scenes: setup → reminders → payoff. The **Thread Report** warns about setups never paid off, payoffs before their setup, and threads silent for 10+ chapters. Threads can be **carried forward** to a later book in a series.

## 8. Maps — Slice 009
Upload a map image (world, region, city plan), pin locations on it, draw territories. Maps can nest (world map → click a region → region map). With the time slider the map shows where characters are; with a character selected it draws their journey. Maps can be added to a book's front matter (`map_page`).

## 9. Notes & ideas inbox — Slice 005
Quick notes (idea, research, to-do, clipping) with links and PDFs attached. Unsorted notes stay in the **Inbox** until linked or filed. Mentions inside notes create backlinks.

## 10. What later modules reuse
| Built for novels | Reused by comics | Reused by films |
|---|---|---|
| Characters, appearance, voice, looks + reference images, face regions | Speaker matching, art choice per look/time, balloon tails | Casting notes, wardrobe continuity, AI consistency kit |
| Locations tree, atmosphere, location looks, maps | Establishing panels, background briefs | Sets, location breakdown, sluglines |
| Timeline, world state | Correct look/injury per panel | Out-of-order shooting continuity sheets |
| Scenes' prose and dialogue marks | Adaptation script extraction | Screenplay adapter |
| Secrets, threads | Page-turn reveals | Reveal pacing |
