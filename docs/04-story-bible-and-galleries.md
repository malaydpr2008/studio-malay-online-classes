# 04 · Story Bible & Visual Galleries

> Product behaviour. Exact fields: `docs/domain/04-world.md` (entities) and `docs/domain/05-media.md` (media). Universe-level ideas (custom kinds, facts over time, world state, maps): `docs/12-universe-and-world.md`. Media rules: `docs/15-media-and-ai-policy.md`.
> Slices: 004 (entity core), 005 (worldbuilding depth, looks, notes), 006 (media & galleries), 009 (maps).

## 1. Text-first, visual when you want it
Create anything in seconds (name + optional one-liner), even from inside the editor (`@New name` → "Create character"). Fill details later. Attach images whenever you have them.

## 2. The Bible hub (`/projects/[slug]/bible`)
- Left: list of kinds (built-in + custom) with counts; "＋ New kind" for custom kinds.
- Middle: list or card grid of entries of the chosen kind (search, tags, canon status, importance filter). Locations show as a **tree**.
- Entry page tabs: **Profile** (base fields + typed fields + custom fields) · **Appearances** · **Backlinks** · **Relationships** (+ Family Tree for characters) · **Looks** · **Gallery** · **Journey / History** (timeline) · **Facts over time** · **Knowledge** (characters).
- Merge duplicates ("Maya" and "Maya Rao") with one action; all mentions and links move.

## 3. Per kind — what the writer gets
| Kind | Highlights |
|---|---|
| Characters | Role, pronouns, species, culture, structured appearance (height, build, eyes, hair, skin, marks, apparent age, usual clothing), personality, want / need / wound / lie / flaw / strengths, voice (speech style, verbal tics, sample lines), default look, arcs per book, lifecycle from timeline (born / died / returned), age at any moment. |
| Locations | Tree from world down to rooms and vehicles; atmosphere notes (light, sound, smell, palette), climate, population, mobile flag (ships, trains), dominant culture, **travel routes** with times per mode, location looks ("ruined"), location history from the timeline, pins on maps. |
| Items | Kind, unique flag (continuity rule 4), origin, creator, conditions/looks ("broken"), holder history from the timeline. |
| Factions | Type, headquarters, motto, ideology, goals, members & leaders (relationships), territory (map areas). |
| Species & creatures | Sentient/creature/plant/spirit, lifespan, physical traits, abilities, habitat. |
| Cultures | Customs, values, cuisine, clothing, naming conventions, language, religion, homeland. |
| Languages | Script, writing direction, sample text, naming rules, phonology notes, **glossary** of invented words (also universe-wide terms). |
| Religions | Beliefs, practices, holy sites, clergy; deities linked as characters/species. |
| Magic / tech systems | Source, **rules** list, costs, limits, practitioners. |
| Titles & ranks | Kind, precedence; holders over time via relationships. |
| Lore | Category (history, culture, geography, politics, economy, rule, research…), optional period (an Age on the timeline). |
| Custom kinds | Author-defined fields (text, long text, number, yes/no, choice, multi-choice, link to another entry, links, URL). |

## 4. Relationships
Typed and directional with readable inverse ("mentor of" / "student of"), optional time range (start/end events), filterable list + graph, **Family Tree** for genealogy relations.

## 5. Shared Media Library & galleries (Slice 006)
- Upload once (PNG/JPEG/WebP images, PDF/TXT/MD documents); reuse in any gallery: entity, look, scene, chapter, work, timeline event, note.
- Each image: title, caption, tags, **focal point**, **regions** ("this box is Maya's face"), source kind (own / commissioned / AI-generated / own photo / licensed / **reference only** — never exported), credit and license, approval status (concept → final), **versions** ("replace with new version" updates every gallery), optional **generation record** (tool, model, prompt, seed, references).
- Galleries: drag to reorder, set primary (avatar/cover shown in Binder, Corkboard, Bible, timeline lanes), "used in" list, optional time range ("this is how Hogwarts looked in year 1").
- Collections (moodboards). Storage meter per universe.
- Private: every file is served only to members (Django auth + Caddy internal redirect, ADR-0005).
