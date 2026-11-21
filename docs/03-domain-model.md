# 03 · Domain Model (Index)

This page is the **map**. The exact tables, fields, rules and algorithms live in `docs/domain/`. Implementers must read the module file, not this page, before writing a model.

| File | Covers | First slice |
|---|---|---|
| [`domain/00-conventions.md`](domain/00-conventions.md) | Django apps, base classes, field vocabulary, soft delete, ordering, revisions, exactly-one-of links, indexes, forbidden patterns | 000 |
| [`domain/01-accounts-projects.md`](domain/01-accounts-projects.md) | `User`, `Project` (= Universe), `ProjectMember`, project creation seeds | 001 |
| [`domain/02-manuscript.md`](domain/02-manuscript.md) | `Series`, `Work`, `AnthologyEntry`, `Part`, `Chapter`, `Scene`, `MatterPage`, beats, snapshots, drafts, plotlines, structure beats, scene links, mention index, writing log | 002–004 |
| [`domain/03-richtext.md`](domain/03-richtext.md) | TipTap JSON schema, plain text, word count, Markdown mapping, mention rename/merge rules | 003 |
| [`domain/04-world.md`](domain/04-world.md) | `EntityType`, `WorldEntity` + Character/Location/Item/Faction/Lore/Species/Culture/Language/Religion/MagicSystem/Title, custom types, looks, relationships, family tree, routes, glossary, arcs, maps | 004, 005, 009 |
| [`domain/05-media.md`](domain/05-media.md) | `MediaAsset`, attachments, regions, generation records, collections, private serving | 006 |
| [`domain/06-timeline.md`](domain/06-timeline.md) | Calendars, ticks, precision, events, participants, scene sync, lifecycle, facts over time, world state, continuity rules 1–7 | 007–009 |
| [`domain/07-knowledge.md`](domain/07-knowledge.md) | Notes, secrets, knowledge events, reader reveals, story threads | 005, 010 |
| [`domain/08-jobs-exports-imports.md`](domain/08-jobs-exports-imports.md) | `BackgroundJob`, exports, manuscript import, Project Folder export/import | 003, 011 |
| [`domain/09-comics.md`](domain/09-comics.md) | Adaptation script, extractor, visual matcher, auto-layout, lettering, comic exports | 014–016 |
| [`domain/10-film-reserved.md`](domain/10-film-reserved.md) | Film, AI and video seams — **do not build** | 017+ |

## Entity map (main relationships only)

```mermaid
erDiagram
    User ||--o{ ProjectMember : "member of"
    Project ||--o{ ProjectMember : "has"
    Project ||--o{ Series : "groups"
    Project ||--o{ Work : "contains"
    Series ||--o{ Work : "orders"
    Work ||--o{ Part : "optional"
    Work ||--o{ Chapter : "contains"
    Work ||--o{ MatterPage : "front/back"
    Chapter ||--o{ Scene : "contains"
    Work ||--o{ Scene : "short stories"
    Scene ||--o{ SceneSnapshot : "versions"
    Scene ||--o{ SceneEntityLink : "cast & tags"

    Project ||--o{ EntityType : "defines kinds"
    EntityType ||--o{ WorldEntity : "typed"
    WorldEntity ||--o| Character : "is-a"
    WorldEntity ||--o| Location : "is-a"
    WorldEntity ||--o| Item : "is-a"
    WorldEntity ||--o{ EntityLook : "looks"
    WorldEntity ||--o{ EntityRelationship : "source/target"
    Location ||--o{ Location : "parent"
    SceneEntityLink }o--|| WorldEntity : "links"

    Project ||--o{ MediaAsset : "stores"
    MediaAsset ||--o{ AssetAttachment : "gallery"
    MediaAsset ||--o{ AssetRegion : "who is where"

    Project ||--o{ Calendar : "calendars"
    Project ||--o{ TimelineEvent : "happenings"
    TimelineEvent ||--o{ EventParticipant : "characters"
    TimelineEvent ||--o{ EventItem : "items"
    Scene ||--o{ TimelineEvent : "primary/sub/memory"
    WorldEntity ||--o{ EntityFact : "facts over time"
    Project ||--o{ ContinuityConflict : "findings"

    Project ||--o{ Secret : "secrets"
    Secret ||--o{ KnowledgeEvent : "who learns when"
    Project ||--o{ StoryThread : "setups/payoffs"
    Project ||--o{ Note : "inbox"

    Project ||--o{ AdaptationScript : "comic scripts"
    AdaptationScript ||--o{ ScriptBeat : "beats"
    ScriptBeat ||--o{ ScriptLine : "lines"
    Work ||--o{ ComicIssue : "comic series"
    ComicIssue ||--o{ ComicPage : "pages"
    ComicPage ||--o{ ComicPanel : "panels"
    ComicPanel ||--o{ PanelOverlay : "balloons"
```

## Single sources of truth (do not duplicate these)
| Fact | Stored in | Everything else **computes** it |
|---|---|---|
| Who is physically in a scene | `SceneEntityLink(role=present)` + `Scene.pov_character` | Primary event participants are mirrored from links |
| Where a scene happens | `Scene.primary_location` | Primary event location is mirrored |
| Birth, death, return | `EventParticipant.state_effect` on events | Character page, ages, lifespan rule |
| Who holds an item | `EventItem.holder` + `EntityFact(owner)` | Item page, world state, rule 4 |
| Status, titles, allegiance over time | `EntityFact` / `EntityRelationship` with time bounds | World state, entity pages |
| Story time | `TimelineEvent.start_tick/end_tick/precision` | All labels (cached `display_label`) |
| Plain text of rich text | `*_json` | `*_text`, word counts, search |
| Balloon line breaks | Server `lettering.fit` → `PanelOverlay.fitted` | Canvas and exports draw these lines |
