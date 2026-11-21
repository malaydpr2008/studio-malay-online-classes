# Domain 02 · Manuscript (Series, Works, Structure, Scenes)

> Read first: `docs/domain/00-conventions.md`, `docs/domain/03-richtext.md`. Product behaviour: `docs/02-novel-writing-and-outliner.md`.
> Built in: Slice 002 (structure), Slice 003 (content, snapshots, drafts, search), Slice 004 (`SceneEntityLink`, `MentionIndex`).

## 1. Shape of the manuscript

```text
Project (Universe)
├── Series (optional grouping, e.g. "The Brass Compass Cycle")
│   └── Work (series_position 1, 2, 3 …)
└── Work  (work_kind: novel | novella | short_story | anthology | comic_series | film | tv_series)
    ├── MatterPage (front: title page, dedication, epigraph… / back: appendix, glossary page, author's note…)
    ├── Part (optional: "Part One", "Act II")
    │   └── Chapter (chapter_kind: chapter | prologue | epilogue | interlude | appendix)
    │       └── Scene  ← the atomic unit of writing, timeline sync, and comic adaptation
    ├── Chapter (directly under the Work when Parts are not used)
    │   └── Scene
    └── Scene  (directly under the Work: ONLY for short_story / novella without chapters)
```

**Which structure each `work_kind` allows (enforced in `manuscript/services.py`):**

| `work_kind` | Parts | Chapters | Scenes without chapter | Notes |
|---|---|---|---|---|
| `novel` | optional | required for scenes | no | Default for new projects. |
| `novella` | optional | optional | yes | |
| `short_story` | no | optional | yes | Usually just scenes. |
| `anthology` | no | no | no | Holds other Works through `AnthologyEntry`. |
| `comic_series` | no | no | no | Holds `ComicIssue`s (Slice 014+). Hidden from Binder until `comic` module is on. |
| `film`, `tv_series` | — | — | — | **Reserved.** API rejects with `module_not_available`. |

## 2. `Series`

| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | `ProjectScopedModel` |
| `title` | `str(300)` | |
| `description` | `rich` | |
| `sort_order` | `ord` | Among series of the project. |
| `deleted_at` | soft delete | |

## 3. `Work`

| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `series` | `fk?(Series)` | |
| `series_position` | `int?` | 1-based; unique within series among non-deleted works (service check). |
| `work_kind` | `enum(novel\|novella\|short_story\|anthology\|comic_series\|film\|tv_series)` | Cannot change after content exists unless the new kind allows the existing structure (service check, error `work_kind_incompatible`). |
| `title` | `str(300)` | |
| `subtitle` | `str?(300)` | |
| `logline` | `str?(500)` | One sentence pitch. |
| `blurb` | `rich` | Back-cover copy. |
| `status` | `enum(planning\|drafting\|revising\|complete\|published\|on_hold)` | |
| `language` | `str(16)` | Default = project `default_language`. |
| `default_pov_mode` | `enum(third_limited\|first\|second\|third_omniscient\|mixed)` | Scenes inherit unless set. |
| `default_tense` | `enum(past\|present\|future\|mixed)` | |
| `target_word_count` | `int?` | |
| `deadline` | `date?` | |
| `daily_word_target` | `int?` | |
| `cover_asset` | `fk?(MediaAsset)` | Added in Slice 006. |
| `sort_order` | `ord` | Order on dashboard / binder. |
| `revision`, `deleted_at`, timestamps | | |

Computed (selector, not stored): `word_count` = sum of non-deleted scene word counts; `scene_count`; `status_breakdown`.

## 4. `AnthologyEntry`
| Field | Type | Rules |
|---|---|---|
| `anthology` | `fk(Work)` CASCADE | Must be `work_kind=anthology`. |
| `story` | `fk(Work)` CASCADE | Must be `short_story` or `novella`. A story can be in several anthologies. |
| `sort_order` | `ord` | |
`UniqueConstraint(anthology, story)`.

## 5. `Part`
| Field | Type | Rules |
|---|---|---|
| `project`, `work` | fk CASCADE | |
| `title` | `str(300)` | e.g. "Part One: The Valley" |
| `label` | `str?(100)` | Optional display word ("Act", "Book", "Part"). |
| `synopsis` | `text` | |
| `sort_order` | `ord` | Within the work. |
| `deleted_at` | soft | |

## 6. `Chapter`
| Field | Type | Rules |
|---|---|---|
| `project`, `work` | fk CASCADE | |
| `part` | `fk?(Part)` | Must belong to the same work. |
| `chapter_kind` | `enum(chapter\|prologue\|epilogue\|interlude\|appendix)` | Only `chapter` gets an automatic number. |
| `title` | `str?(300)` | May be empty ("Chapter 7" is then generated for display). |
| `synopsis` | `text` | |
| `sort_order` | `ord` | Within (work, part). Chapters without a part sort among themselves. |
| `deleted_at` | soft | |

Computed: `display_number` (1-based count of preceding non-deleted `chapter_kind=chapter` chapters in reading order), `word_count`, `status_rollup` = the *lowest* scene status in the chapter.

**Reading order** of a work = Parts by `sort_order` (chapters without a part come **before** the first part), then chapters by `sort_order`, then scenes by `sort_order`. Implement once as `manuscript.selectors.reading_order(work) -> list[Scene]` and reuse it in exports, the chronology rule, the outliner, and comics.

## 7. `Scene`

| Field | Type | Rules |
|---|---|---|
| `project`, `work` | fk CASCADE | |
| `chapter` | `fk?(Chapter)` | Required when `work_kind=novel`. Must be in the same work. |
| `title` | `str?(300)` | |
| `synopsis` | `text` | 1–3 sentences; shown on cards. |
| `status` | `enum(idea\|outline\|first_draft\|revised\|finalized)` | Ordered pipeline. |
| `content` | `rich` → `content_json`, `content_text` | Schema in `03-richtext.md`. |
| `content_schema_version` | `int` default 1 | Bumped only by a data migration that upgrades `content_json`. |
| `word_count` | `int` default 0 | Computed by `core.wordcount.count_words(content_text)` on every content save. |
| `target_word_count` | `int?` | |
| `pov_character` | `fk?(world.Character)` | **Added in Slice 004** (nullable FK migration; `world` does not exist in 002). **Source of truth for POV.** Saving it also ensures a `SceneEntityLink(role=present)` for that character. |
| `primary_location` | `fk?(world.Location)` | **Added in Slice 004.** **Source of truth for where the scene happens.** Copied to the primary timeline event on sync. |
| `pov_mode` | `enum?` same values as `Work.default_pov_mode` | Empty = inherit. |
| `tense` | `enum?` | Empty = inherit. |
| `is_flashback` | bool | Silences the chronology notice (rule 5). |
| `goal` | `str?(500)` | What the POV character wants in this scene. |
| `conflict` | `str?(500)` | What stands in the way. |
| `outcome` | `enum(none\|yes\|no\|yes_but\|no_and)` | Classic scene-outcome craft field. |
| `value_shift` | `int?` | −2..+2 (serializer validates). |
| `value_label` | `str?(100)` | e.g. "hope → despair". |
| `tension` | `int?` | 1..5. Drives the pacing graph. |
| `language` | `str?(16)` | Empty = inherit from work. |
| `author_notes` | `text` | Private; never exported. |
| `sort_order` | `ord` | Within (work, chapter). |
| `revision`, `deleted_at`, timestamps | | |

Indexes: `(project, work, chapter, sort_order)`, `(project, status)`, `(project, pov_character)`, `(project, primary_location)`, trigram on `title` and `content_text`, FTS expression index on `content_text` (see conventions §11).

**Content saves** (`PUT /scenes/{id}/content/`) only touch `content_json`, `content_text`, `word_count`, `content_schema_version`, `revision`, `updated_at`, and then:
1. Update `MentionIndex` and mention-sourced `SceneEntityLink`s (Slice 004+; see §14).
2. Add the word delta to today's `WritingSessionLog` (§17).
3. Create an automatic snapshot if the last auto snapshot of this scene is older than 30 minutes (§10).
Metadata saves (`PATCH /scenes/{id}/`) never carry content.

## 8. `MatterPage` (front and back matter)
| Field | Type | Rules |
|---|---|---|
| `project`, `work` | fk CASCADE | |
| `position` | `enum(front\|back)` | |
| `matter_kind` | `enum(title_page\|copyright\|dedication\|epigraph\|foreword\|preface\|table_of_contents\|map_page\|acknowledgments\|author_note\|glossary_page\|appendix\|about_author\|custom)` | `table_of_contents` and `glossary_page` are generated at export time; their `content` is an optional intro. `map_page` uses `map` below. |
| `title` | `str?(300)` | |
| `content` | `rich` | |
| `map` | `fk?(world.WorldMap)` | Only for `map_page` (Slice 009 adds the FK). |
| `include_in_exports` | bool default true | |
| `sort_order` | `ord` | Within (work, position). |
| `deleted_at` | soft | |

## 9. `SceneBeat`
| Field | Type | Rules |
|---|---|---|
| `scene` | `fk(Scene)` CASCADE | |
| `text` | `str(500)` | |
| `beat_type` | `enum(plot\|action\|dialogue\|reveal\|emotion)` | |
| `is_done` | bool | |
| `sort_order` | `ord` | |

## 10. `SceneSnapshot`
| Field | Type | Rules |
|---|---|---|
| `scene` | `fk(Scene)` CASCADE | |
| `draft` | `fk?(ManuscriptDraft)` CASCADE | Set when created by "Freeze Draft". |
| `label` | `str?(200)` | |
| `snapshot_kind` | `enum(manual\|auto_interval\|before_restore\|before_status_change\|before_import\|draft_freeze\|before_bulk_replace)` | |
| `content_json`, `content_text`, `word_count` | copies | Immutable after creation. |
| `scene_revision` | `int` | The scene revision captured. |
| `created_by` | `fk?(User)` | |
| `created_at` | ts | |

Rules:
- Restore = (1) snapshot current content with `before_restore`, (2) write the snapshot's content as a new content save (revision +1).
- Automatic `before_status_change` snapshot when status moves to `revised` or `finalized`.
- Retention: keep all manual and draft snapshots; keep automatic ones for 90 days, but always keep the newest 20 per scene. Nightly beat task prunes.

## 11. `ManuscriptDraft` (whole-book freeze)
| Field | Type | Rules |
|---|---|---|
| `project`, `work` | fk CASCADE | |
| `label` | `str(200)` | e.g. "Draft 2 — sent to beta readers". |
| `notes` | `text` | |
| `total_word_count` | `int` | Captured at freeze. |
| `created_by`, `created_at` | | |

"Freeze draft" creates one `SceneSnapshot(snapshot_kind=draft_freeze, draft=…)` for every non-deleted scene of the work in one transaction. Compare = per-scene diff between two drafts or a draft and current (scenes added/removed are listed).

## 12. `Plotline` and `ScenePlotline`
`Plotline`: `project`, `name str(200)`, `color color`, `plotline_type enum(main|subplot|character_arc|mystery|romance|theme)`, `summary text`, `work fk?(Work)` (empty = universe-wide), `sort_order`, `deleted_at`.
`ScenePlotline`: `scene` CASCADE, `plotline` CASCADE, `UniqueConstraint(scene, plotline)`.

## 13. `StructureBeat` (story structure guide per work)
Templates are code constants in `manuscript/structure_templates.py` (not DB rows):

```python
STRUCTURE_TEMPLATES = {
  "three_act": [{"key": "inciting_incident", "label": "Inciting Incident", "percent": 12}, ...],
  "heros_journey": [...12 stages...],
  "save_the_cat": [...15 beats...],
  "seven_point": [...7 points...],
  "kishotenketsu": [...4 parts...],
}
```

`StructureBeat`: `work` CASCADE, `template_key str(64)`, `beat_key str(64)`, `label str(200)`, `description text`, `target_percent int 0..100`, `chapter fk?(Chapter)`, `scene fk?(Scene)`, `sort_order`. Applying a template creates its beats; the author can edit, delete, add custom beats (`template_key="custom"`). The outliner shows where each beat *should* fall (by % of target words) and where it *is* (the linked scene's position).

## 14. `SceneEntityLink` (who/what appears in a scene) — Slice 004
| Field | Type | Rules |
|---|---|---|
| `scene` | `fk(Scene)` CASCADE | |
| `entity` | `fk(world.WorldEntity)` CASCADE | Any entity kind. |
| `role` | `enum(present\|mentioned)` | `present` = physically in the scene. |
| `source` | `enum(manual\|mention\|pov)` | Who created it. |
| `notes` | `str?(300)` | |
`UniqueConstraint(scene, entity)`.

Rules (implement in `manuscript/services.py`, test each):
1. Setting `Scene.pov_character` upserts a link with `role=present, source=pov`. Clearing POV removes that link only if its `source` is still `pov`.
2. Saving content parses every `entityMention` node (see `03-richtext.md`). For each mentioned entity without a link, create `role=mentioned, source=mention`. Removing the last mention deletes a link **only if** `source=mention` (manual links are never removed automatically).
3. Changing a link's role by hand sets `source=manual`.
4. When the scene has a **primary timeline event** (Slice 007+), every link change for a Character or Item is mirrored onto that event (see `06-timeline.md` §6 "Scene sync"). Links are the source of truth for *who is in the scene*; the event participant rows hold *timeline-only* details (look, state tags).

## 15. `MentionIndex` (backlinks) — Slice 004
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `target` | `fk(world.WorldEntity)` CASCADE | The entity being mentioned. |
| `source_scene` | `fk?(Scene)` CASCADE | Exactly one source FK is set (conventions §9). |
| `source_entity` | `fk?(world.WorldEntity)` CASCADE | Mention inside another entity's description. |
| `source_note` | `fk?(knowledge.Note)` CASCADE | Added in Slice 005. |
| `mention_count` | `int` | |
Rebuilt for one source each time that source's rich text is saved (delete rows for the source, insert fresh). Powers the "Backlinks" tab.

## 16. Scene operations (services)
- **Split at cursor:** input `{block_index, char_offset}` in the top-level block list of `content_json`. Content after the cursor moves to a new scene placed directly after. Both scenes keep metadata copies except `title` (new one gets "(cont.)"), beats stay on the first. Snapshot `before_status_change` is not created; a `manual` snapshot labelled "Before split" is.
- **Merge:** input two **adjacent** scene ids in the same container. Content of the second is appended after a `sceneBreak` node; links are unioned; beats appended; the second scene is soft-deleted. "Before merge" snapshots on both.
- **Duplicate:** copies metadata, content, links, beats, plotlines; not snapshots, not timeline events.
- **Move:** see `docs/13-api.md` §8 binder move.

## 17. `WritingSessionLog`
`project`, `user`, `date` (user's local date from `User.timezone`), `words_added int`, `words_deleted int`, `net_words int`. `UniqueConstraint(project, user, date)`. Word delta = new `word_count` − old `word_count` of the saved scene; positive adds to `words_added`, negative to `words_deleted`.

## 18. Delete rules

| Trashed / purged thing | Effect on others |
|---|---|
| Work trashed | Hidden with all its parts/chapters/scenes. Timeline events keep `work` FK (shown as "from a trashed work"). |
| Chapter trashed | Its scenes are hidden. Their timeline events stay but show a "scene in trash" badge and are **excluded from continuity checks**. |
| Scene trashed | Same as above for its events. Comic beats referencing it keep working (they hold a copy of the text). |
| Scene purged | `TimelineEvent.scene` → NULL (event becomes off-screen, `scene_role` → NULL). `SceneEntityLink`, beats, snapshots, mention rows deleted. |
| Character/Location trashed | `Scene.pov_character` / `primary_location` keep pointing (UI shows "(trashed)"). Purge sets them NULL. |
| Plotline trashed | Hidden from matrix; `ScenePlotline` rows remain until purge. |
