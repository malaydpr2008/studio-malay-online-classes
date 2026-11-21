# Guide 01 · Glossary (One Word, One Meaning)

Use these words exactly in code, API, UI and specs. If you need a new term, add it here first.

| Term | Meaning | Code name |
|---|---|---|
| **Universe** | One creative world with all its works, Bible, media, timeline. UI word. | `Project` (model, API path `projects`) |
| **Member** | A user with a role in a universe. | `ProjectMember` |
| **Series** | Ordered group of works ("Book 1, 2, 3"). | `Series` |
| **Work** | One creative piece: novel, novella, short story, anthology, comic series (film/TV later). UI says "Book" for novels. | `Work`, `work_kind` |
| **Part** | Optional group of chapters ("Part One", "Act II"). | `Part` |
| **Chapter** | Ordered group of scenes; kinds chapter/prologue/epilogue/interlude/appendix. | `Chapter` |
| **Scene** | The atomic unit of prose. Everything links to scenes. | `Scene` |
| **Matter page** | Front/back matter: dedication, epigraph, appendix, author's note… | `MatterPage` |
| **Reading order** | Order a reader meets scenes (parts → chapters → scenes). | `manuscript.selectors.reading_order()` |
| **Beat (scene beat)** | Checklist item in a scene's outline. | `SceneBeat` |
| **Beat (script beat)** | One future panel/shot in an adaptation script. Always say "script beat" in comics code. | `ScriptBeat` |
| **Snapshot** | Saved copy of one scene's text. | `SceneSnapshot` |
| **Draft** | Frozen copy of a whole work (one snapshot per scene). | `ManuscriptDraft` |
| **Plotline** | Narrative thread (main plot, subplot, arc) that scenes/events are tagged with. | `Plotline` |
| **Thread** | A setup→payoff promise to the reader (Chekhov's gun, mystery). Different from plotline. | `StoryThread` |
| **Entity / Bible entry** | Any Story Bible thing. | `WorldEntity` (+ typed child) |
| **Entity type / kind** | Character, Location, … or a custom kind like "Spell". | `EntityType`, `base_kind` |
| **Look** | Named outfit/appearance/condition/variant of an entity, with reference image. | `EntityLook` |
| **Mention** | `@Name` link inside rich text. | `entityMention` node |
| **Backlinks** | Everything that mentions an entity. | `MentionIndex` |
| **Cast & tags** | Entities linked to a scene as present or mentioned. | `SceneEntityLink` |
| **Present / Mentioned** | Physically in the scene vs only talked about. Only present counts for continuity. | `role`, `presence_role` |
| **Tick** | One story minute; integer time unit. | `start_tick`, `end_tick` |
| **Precision** | How exact an event's time is. | `precision`, `resolved_precision` |
| **Calendar** | A way to show/type ticks (Story Days, Gregorian, Custom). | `Calendar` |
| **Event** | Something that happens at a time (scene or off-screen). | `TimelineEvent` |
| **Primary event** | The one event that represents a scene on the timeline. | `scene_role = primary` |
| **Memory event** | A past event recalled in a scene; never places anyone. | `scene_role = memory` |
| **Participant** | A character's presence in an event, with look/state/effect. | `EventParticipant` |
| **State tags** | Physical state at an event (`injured:left_arm`, `wet`). | `state_tags` |
| **Lifecycle** | Born / dies / returns, from events. | `state_effect` |
| **Fact** | A value about an entity that is true for a time range (title, allegiance, owner). | `EntityFact` |
| **World state** | Computed situation of everyone at a tick. | `timeline.world_state` |
| **Scene context** | World state at a scene's moment, shown while writing. | `GET /scenes/{id}/context/` |
| **Conflict** | A continuity finding (error/warning/info). | `ContinuityConflict` |
| **Dismiss** | Mark a conflict intentional, with reason. | `status = dismissed` |
| **Secret** | Something true that some characters/reader don't know yet. | `Secret` |
| **Knowledge event** | A character learns/suspects/acts on/tells a secret at an event. | `KnowledgeEvent` |
| **Reader reveal** | Scene where the reader learns (part of) a secret. | `ReaderReveal` |
| **Canon status** | canon / draft / alternate / retired. | `canon_status` |
| **Media asset** | One uploaded file (image/document). | `MediaAsset` |
| **Attachment / Gallery** | Asset shown on an entity/scene/… page. | `AssetAttachment` |
| **Region** | Box on an image saying who/what is there. | `AssetRegion` |
| **Generation record** | How an AI/tool image was made. | `GenerationRecord` |
| **Reference only** | Someone else's art kept for inspiration; never exported. | `source_kind = reference_only` |
| **Background job** | Long task run by Celery with progress. | `BackgroundJob` |
| **Project Folder** | The offline copy of a universe on another PC (text + media). | `folder_export`, `ImportSession` |
| **Hardcopy pack** | Printable PDFs/CSV of a universe. | `export_kind = hardcopy_pack` |
| **Adaptation script** | Beats + lines made from scenes, for comics (and later storyboards). | `AdaptationScript` |
| **Issue / Page / Panel / Overlay** | Comic structure; overlay = balloon, caption or SFX. | `ComicIssue`, `ComicPage`, `ComicPanel`, `PanelOverlay` |
| **Lock** | "Automatic steps must not change this." | `is_locked` |
| **Slice** | One vertical feature delivered DB → API → UI → tests. | `specs/NNN-name/` |
| **Context pack** | The exact list of docs to read for a slice. | "Read first" list in `docs/08-slice-roadmap.md` |
| **Reserved** | Documented but must not be built yet. | — |
