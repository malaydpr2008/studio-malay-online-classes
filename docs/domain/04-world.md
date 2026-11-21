# Domain 04 · World (Story Bible Entities, Looks, Relationships, Maps)

> Read first: `docs/domain/00-conventions.md`. Product behaviour: `docs/04-story-bible-and-galleries.md`, `docs/12-universe-and-world.md`. Decision record: `docs/adr/0009-world-entity-base-and-custom-types.md`.
> Built in: Slice 004 (§1–§9, §12, §15–§16), Slice 005 (§10–§11, §13–§14), Slice 009 (§17 maps).

## 1. Why one base table
Every Story Bible thing (character, place, item, faction, species, culture, language, religion, magic system, title, lore entry, and user-defined kinds such as "Spell" or "Wand") is a **`WorldEntity`** row. Typed details live in a child table using **Django multi-table inheritance** (`class Character(WorldEntity)`). Benefits:
- Every link (scene links, mentions, attachments, relationships, timeline participants, facts) has a **real foreign key** to `WorldEntity`. No string `entity_type` fields.
- Search, `@` mention autocomplete, trash, merge, backlinks, and galleries are written **once**.
- A user-defined kind needs no migration: it is a `WorldEntity` with `entity_type.base_kind = custom` and its fields in `custom_fields`.

## 2. `EntityType` (per project)
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `key` | `str(64)` | Unique per project. Built-ins use their base kind as key (`character`, `location`, …). Custom keys: `[a-z0-9_]`, e.g. `spell`. |
| `label`, `label_plural` | `str(100)` | "Character" / "Characters"; "Spell" / "Spells". |
| `base_kind` | `enum(character\|location\|item\|faction\|species\|culture\|language\|religion\|magic_system\|title\|lore\|custom)` | Decides which child table is used. |
| `icon` | `str(40)` | Lucide icon name (e.g. `user`, `map-pin`, `sparkles`). |
| `color` | `color` | |
| `field_schema` | `json` (list) | Extra fields shown on every entity of this type. See §3. Built-in types start with `[]`; the author may add fields to built-ins too. |
| `mention_trigger` | `str?(1)` | `@` for character, `#` for location, `!` for item; empty for others (they are found through the general `@` search, which searches all types). |
| `is_builtin` | bool | Built-ins cannot be deleted or have `base_kind`/`key` changed. |
| `sort_order` | `ord` | Order in the Bible sidebar. |

**Seeded on project creation (Slice 004):** one built-in row for each `base_kind` except `custom`, in this order: character, location, item, faction, species, culture, language, religion, magic_system, title, lore. Types for kinds not yet shipped (e.g. `species` before Slice 005) are seeded but hidden: the API omits them from `entity-types/` lists while their kind is not in the code constant `world.constants.SHIPPED_BASE_KINDS` (Slice 005 adds its kinds to the constant). This avoids a second seeding migration.

## 3. `field_schema` shape (custom fields)
```json
[
  {"key": "wand_wood", "label": "Wand wood", "type": "text", "required": false},
  {"key": "difficulty", "label": "Difficulty", "type": "select", "options": ["easy", "hard", "forbidden"]},
  {"key": "inventor", "label": "Invented by", "type": "entity_ref", "entity_type_key": "character"},
  {"key": "first_used", "label": "First used", "type": "text"}
]
```
Field `type` values: `text` (≤ 500 chars), `longtext` (≤ 20,000), `number`, `bool`, `select` (one of `options`), `multiselect` (list from `options`), `entity_ref` (uuid of a WorldEntity of `entity_type_key`, or any type if omitted), `entity_refs` (list), `url`.
Validation (`world/services.py::validate_custom_fields`): unknown keys rejected; types checked; `entity_ref` must exist in the same project. Removing a field from the schema does **not** delete stored values (they are kept under the same key and shown in a "Removed fields" box until the author clears them).

## 4. `WorldEntity` (base, concrete table)
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | `ProjectScopedModel`, `SoftDeleteModel`, `RevisionedModel` |
| `entity_type` | `fk(EntityType)` PROTECT | Must be same project. `base_kind` must match the child table (service check). |
| `name` | `str(200)` | Required. Not unique (two "John"s are allowed; UI warns). |
| `aliases` | `json` list of `str(200)` | Nicknames, titles, other spellings. Used by mention search and the comic speaker matcher. |
| `summary` | `str?(500)` | One-line description on cards. |
| `description` | `rich` | Long text. May contain `entityMention`s → `MentionIndex` (wiki-style links + backlinks). |
| `custom_fields` | `json` dict | Validated against `entity_type.field_schema`. Keys starting with `_` are reserved for the system (e.g. `_merged_into`). |
| `tags` | `tags` | |
| `primary_asset` | `fk?(media_lib.MediaAsset)` | Avatar / cover. Added in Slice 006. Must be an image of the same project. |
| `canon_status` | `enum(canon\|draft\|alternate\|retired)` | `draft` = idea not yet committed; `alternate` = what-if version; `retired` = removed from canon but kept for reference. Continuity rules only consider `canon` and `draft`. |
| `importance` | `int` default 3 | 1–5; sorts lists and filters the timeline ("main cast only"). |

Indexes: `(project, entity_type)`, `(project, canon_status)`, GIN trigram on `name`. Aliases search: GIN index on `aliases` (`jsonb_path_ops`) plus a selector that matches `name ILIKE` or any alias `ILIKE`.

## 5. `Character(WorldEntity)`
| Field | Type | Rules |
|---|---|---|
| `role_type` | `enum(protagonist\|antagonist\|deuteragonist\|supporting\|minor\|mentioned_only)` | |
| `pronouns` | `str?(40)` | |
| `species` | `fk?(Species)` | Slice 005 adds the FK. |
| `culture` | `fk?(Culture)` | Slice 005 adds the FK. |
| `appearance` | `json` dict | Fixed keys (all optional strings ≤ 300): `height`, `build`, `eye_color`, `hair`, `skin`, `distinguishing_marks`, `apparent_age`, `usual_clothing`, `other`. Used by the Context panel, comic visual briefs and future AI prompts. |
| `personality` | `text` | |
| `want` | `str?(500)` | External goal. |
| `need` | `str?(500)` | Inner need. |
| `wound` | `str?(500)` | Backstory wound / ghost. |
| `lie_belief` | `str?(500)` | The lie the character believes. |
| `flaw`, `strengths` | `str?(500)` | |
| `speech_style` | `text` | Voice notes; used by dialogue review, comic lettering defaults. |
| `verbal_tics` | `json` list of `str(100)` | |
| `voice_samples` | `json` list of `str(500)` | Example lines in the character's voice. |
| `default_look` | `fk?(EntityLook)` | Slice 005 adds the FK. Must belong to this character. |

**There are no birth/death fields.** Birth, death and return-from-death are **timeline events** (`EventParticipant.state_effect = born | dies | returns`; see `06-timeline.md` §8). The character page shows them as computed values. This is the single source of truth (ADR-0010).

## 6. `Location(WorldEntity)`
| Field | Type | Rules |
|---|---|---|
| `parent` | `fk?(Location)` PROTECT | Tree. Service prevents cycles (walk up the parents of the new parent; error `tree_cycle`). Max depth 12. |
| `location_kind` | `enum(world\|plane\|continent\|region\|country\|province\|city\|town\|village\|district\|building\|room\|landmark\|natural_feature\|route_place\|vehicle\|other)` | Display/filter only. Rules use the tree, not the kind. |
| `atmosphere_notes` | `text` | Light, sounds, smells, palette. |
| `climate` | `str?(300)` | |
| `population_text` | `str?(200)` | Free text ("about 40,000"). |
| `is_mobile` | bool | Ship, train, caravan, flying castle. Travel rule skips it (see `06-timeline.md` §11). |
| `dominant_culture` | `fk?(Culture)` | Slice 005. |
| `sort_order` | `ord` | Among siblings. |

Selectors in `world/selectors.py` (recursive CTE, tested): `ancestors(location_id) -> list[id]` (nearest first), `descendants(location_id) -> set[id]`, `is_compatible(a, b) -> bool` (true if `a == b` or one is an ancestor of the other), `tree(project) -> nested list` (no descriptions, for the sidebar).

## 7. `LocationRoute`
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `from_location`, `to_location` | `fk(Location)` CASCADE | Different ids (check constraint). Same project. |
| `travel_minutes` | `int` | > 0. Fastest normal travel time for this mode. |
| `mode` | `enum(foot\|horse\|cart\|car\|train\|ship\|flight\|magic\|other)` | |
| `bidirectional` | bool default true | |
| `notes` | `str?(300)` | |
`UniqueConstraint(from_location, to_location, mode)`. Used by the travel rule (Dijkstra; `06-timeline.md` §11 rule 2).

## 8. `Item(WorldEntity)`
| Field | Type | Rules |
|---|---|---|
| `item_kind` | `enum(weapon\|tool\|artifact\|document\|jewelry\|clothing\|container\|vehicle_object\|other)` | |
| `is_unique` | bool | One of a kind → continuity rule 4 applies. |
| `origin_location` | `fk?(Location)` | |
| `creator` | `fk?(Character)` | |
**No `current_owner` field.** Who holds an item at a time is computed from timeline events and facts (`06-timeline.md` §9).

## 9. `Faction(WorldEntity)` and `LoreEntry(WorldEntity)`
`Faction`: `faction_type enum(guild|family|house|kingdom|nation|army|school|religious_order|company|gang|council|other)`, `headquarters fk?(Location)`, `motto str?(300)`, `ideology text`, `goals text`, `founded_text str?(200)`. Membership = relationships (`member_of`, `leads`).
`LoreEntry`: `category enum(history|culture|religion|magic|technology|biology|geography|politics|economy|rule|research|other)`, `period_event fk?(timeline.TimelineEvent)` (an event of kind `period`, e.g. "The Second Age"; Slice 007 adds the FK).

## 10. Worldbuilding-depth types (Slice 005)
| Child table | Extra fields |
|---|---|
| `Species(WorldEntity)` | `species_kind enum(sentient|creature|plant|spirit|other)`, `typical_lifespan_years int?`, `physical_traits text`, `abilities text`, `habitat text`, `is_magical bool` |
| `Culture(WorldEntity)` | `customs text`, `values text`, `cuisine text`, `clothing text`, `naming_conventions text`, `language fk?(Language)`, `religion fk?(Religion)`, `homeland fk?(Location)` |
| `Language(WorldEntity)` | `script_name str?(100)`, `writing_direction enum(ltr|rtl|ttb)`, `sample_text text`, `naming_rules text`, `phonology_notes text` |
| `Religion(WorldEntity)` | `beliefs text`, `practices text`, `holy_sites_text text`, `clergy_structure text` (deities are Characters or Species linked by relation `worshipped_by`) |
| `MagicSystem(WorldEntity)` | `system_kind enum(magic|technology|power|other)`, `source text`, `rules json` (list of `{"title": str(200), "text": str(2000)}`), `costs text`, `limits text`, `practitioners text` |
| `Title(WorldEntity)` | `title_kind enum(noble|military|religious|political|academic|guild|other)`, `precedence int?` (lower = higher rank). Holders = relationship `holds_title` with time range. |

## 11. `GlossaryTerm` (Slice 005)
`project` CASCADE, `language fk?(Language)` (empty = universe term, e.g. "Muggle"), `term str(200)`, `pronunciation str?(200)`, `part_of_speech str?(40)`, `meaning text`, `usage_notes text`, `related_entity fk?(WorldEntity)`, `sort_key str(200)` (defaults to lowercase term; author may override for non-Latin scripts), `deleted_at`. `UniqueConstraint(project, language, term)` among non-deleted rows. Exported as the `glossary_page` matter page.

## 12. `RelationType` (seeded) and `EntityRelationship`
`RelationType`: `project`, `key str(64)` unique per project, `label str(100)` ("parent of"), `inverse_label str(100)` ("child of"), `is_symmetric bool`, `category enum(family|romance|social|political|membership|ownership|mentorship|enmity|worship|other)`, `genealogy_role enum(none|parent|spouse|sibling)`, `is_builtin bool`, `sort_order`.

Built-in seeds (key → label / inverse, symmetric?, genealogy role):
`parent_of` parent of / child of, no, parent · `spouse_of` spouse of, yes, spouse · `sibling_of` sibling of, yes, sibling · `partner_of` partner of, yes, none · `friend_of` friend of, yes · `rival_of` rival of, yes · `enemy_of` enemy of, yes · `mentor_of` mentor of / student of · `serves` serves / served by · `member_of` member of / has member · `leads` leads / led by · `owns` owns / owned by · `holds_title` holds title / held by · `worshipped_by` worshipped by / worships · `created` created / created by · `located_in` located in / contains (for non-Location entities, e.g. an Item kept in a vault).

`EntityRelationship`:
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `source`, `target` | `fk(WorldEntity)` CASCADE | Different (check constraint). Same project. For symmetric types the service stores the pair once with `source.id < target.id`. |
| `relation_type` | `fk(RelationType)` PROTECT | |
| `start_event`, `end_event` | `fk?(timeline.TimelineEvent)` SET_NULL | Preferred way to bound a relationship in time (Slice 007 adds FKs). |
| `start_tick`, `end_tick` | `bigint?` | If an event is set, the service copies the event's resolved `start_tick` here and keeps it in sync when the event moves. Otherwise typed directly. Empty = unbounded. |
| `canon_status` | enum as WorldEntity | |
| `notes` | `text` | |
`UniqueConstraint(source, target, relation_type, start_tick)`.

**Family tree selector** (`world/selectors.py::family_tree(character_id, depth=3, at_tick=None)`): walks `genealogy_role in (parent, spouse, sibling)` edges up and down `depth` generations; returns nodes + edges for the UI. If `at_tick` is given, only relationships active at that tick are used.

## 13. `EntityLook` (looks, outfits, conditions)
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `entity` | `fk(WorldEntity)` CASCADE | Any kind: character outfit, location variant ("Hogwarts after the battle"), item condition ("Narsil — broken"). |
| `look_kind` | `enum(outfit|appearance|condition|variant)` | |
| `name` | `str(200)` | |
| `description` | `text` | |
| `reference_asset` | `fk?(MediaAsset)` | Slice 006 adds FK. |
| `sort_order` | `ord` | |
| `deleted_at` | soft | |
Introduced in Slice 005 (characters' looks UI) so the timeline (Slice 007) can reference them.

## 14. `CharacterArc` and `ArcBeat` (Slice 005)
`CharacterArc`: `project`, `character fk(Character) CASCADE`, `work fk?(manuscript.Work)` (empty = across the universe), `arc_type enum(positive|negative|flat|corruption|disillusionment|other)`, `start_state text`, `end_state text`, `summary text`, `sort_order`. Unique `(character, work)`.
`ArcBeat`: `arc CASCADE`, `scene fk?(manuscript.Scene) SET_NULL`, `label str(200)`, `note text`, `sort_order`.

## 15. Merge and delete rules
| Action | Effect |
|---|---|
| Trash entity | Hidden from lists and autocomplete. Links, participants, relationships remain; UI shows "(trashed)". Continuity ignores trashed entities. |
| Restore entity | Everything reappears. |
| Purge entity | Cascades to: `EntityRelationship`, `SceneEntityLink`, `MentionIndex` target rows, `EntityLook`, `EntityFact`, `AssetRegion.entity` (SET_NULL), `AssetAttachment` (deleted), `EventParticipant`/`EventItem`/`EventEntity` (deleted), `ScriptBeatCharacter` (deleted). Mentions in rich text become plain text (job, `03-richtext.md` §5). Blocked (error `entity_in_use`) if the entity is a `Location` that still has children or a `parent` reference from non-trashed locations. |
| Merge B → A | See `03-richtext.md` §5. Only same `base_kind` can merge (error `merge_kind_mismatch`). |
| Delete EntityType (custom only) | Blocked while any non-purged entity uses it (`entity_type_in_use`). |

## 16. Computed tabs on an entity page (selectors)
| Tab | Selector | Notes |
|---|---|---|
| Appearances | `manuscript.selectors.appearances(entity)` | Scenes via `SceneEntityLink`, with role, in reading order per work. |
| Backlinks | `manuscript.selectors.backlinks(entity)` | From `MentionIndex`. |
| Relationships | `world.selectors.relationships(entity, at_tick=None)` | |
| Journey (characters) | `timeline.selectors.journey(character)` | Slice 007. |
| Location history | `timeline.selectors.location_history(location, include_descendants=True)` | Slice 007. |
| Facts over time | `timeline.selectors.facts(entity)` | Slice 009. |
| Gallery | `media_lib.selectors.gallery(entity=…)` | Slice 006. |
| Knowledge (characters) | `knowledge.selectors.character_knowledge(character)` | Slice 010. |

## 17. Maps (Slice 009)
`WorldMap`: `project`, `title str(300)`, `description text`, `image_asset fk(MediaAsset)` (image only), `covers_location fk?(Location)` (what area the map shows), `parent_map fk?(WorldMap)` (zoom hierarchy: world map → region map), `sort_order`, `revision`, `deleted_at`.
`MapPin`: `map CASCADE`, `location fk(Location) CASCADE`, `x float`, `y float` (0..1 of the image, origin top-left), `label_override str?(200)`, `icon str?(40)`. `UniqueConstraint(map, location)`.
`MapArea`: `map CASCADE`, `entity fk(WorldEntity) CASCADE` (usually a Location or Faction territory), `polygon json` (list of `[x, y]` pairs, 3–500 points, each 0..1), `color color`, `label_override`.
**Placing a character on a map at time T** (`world_state` + map): take the character's location at T (`06-timeline.md` §9), walk up `ancestors()` until a location pinned on this map is found; if none, the character is not shown on this map ("not on this map" list).
