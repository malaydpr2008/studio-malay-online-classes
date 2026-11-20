# 03 · Domain Model

All tables live in PostgreSQL 17 (`studio_db`, UTF-8 `en_US.UTF-8`). Every project-scoped record belongs to a `Project` (`project_id` FK) so multi-user isolation and cascading exports/deletions are clean and indexed. All timestamps are stored in UTC (`timestamptz`); display uses the user's preferred timezone (default `Asia/Kolkata`).

## High-Level Entity Map

```mermaid
erDiagram
    User ||--o{ ProjectMember : "belongs to"
    Project ||--o{ ProjectMember : "has"
    Project ||--o{ Book : "contains"
    Book ||--o{ Part : "optional"
    Book ||--o{ Chapter : "contains"
    Part ||--o{ Chapter : "groups"
    Chapter ||--o{ Scene : "contains"
    Scene ||--o{ SceneBeat : "outlines"
    Scene ||--o{ SceneSnapshot : "versions"

    Project ||--o{ Character : "defines"
    Project ||--o{ Location : "defines tree"
    Location ||--o{ Location : "parent_id"
    Location ||--o{ LocationRoute : "connects"
    Project ||--o{ StoryItem : "defines"
    Project ||--o{ Faction : "defines"
    Project ||--o{ LoreEntry : "defines"
    Project ||--o{ Plotline : "defines"
    Project ||--o{ EntityRelationship : "links"

    Project ||--o{ MediaAsset : "stores"
    MediaAsset ||--o{ AssetAttachment : "attached to"

    Project ||--|| TimelineConfig : "configures"
    Project ||--o{ TimelineEvent : "schedules"
    TimelineEvent ||--o{ EventParticipant : "involves"
    TimelineEvent ||--o{ EventItem : "tracks items"
    Scene ||--o{ TimelineEvent : "linked_scene"
    Project ||--o{ ContinuityConflict : "detects"

    Project ||--o{ ComicIssue : "adapts"
    ComicIssue ||--o{ ComicPage : "paginates"
    ComicPage ||--o{ ComicPanel : "lays out"
    ComicPanel ||--o{ PanelOverlay : "bubbles & captions"
```

## Core Tables & Key Fields

### 1. Accounts & Projects (`accounts`, `projects`)
- **`User`:** `id` (UUID), `email` (unique), `display_name`, `timezone`, `preferred_theme` (`light|dark|sepia`), `is_staff`, `is_superuser`, `date_joined`. Auth & TOTP MFA managed via `django-allauth`.
- **`Project`:** `id` (UUID), `owner_id` (FK `User`), `slug` (unique per owner), `title`, `subtitle`, `genre`, `logline`, `enabled_modules` (JSONB list, default `["novel"]`; supports `"novel"`, `"comic"`, `"film"` — toggleable anytime), `cover_asset_id` (nullable FK `MediaAsset`), `target_word_count`, `settings_json` (editor preferences, custom entity field schemas), `archived_at`, `deleted_at`, `created_at`, `updated_at`.
- **`ProjectMember`:** `id`, `project_id`, `user_id`, `role` (`owner|editor|illustrator|reader`), `invited_by`, `created_at`. Unique `(project_id, user_id)`.
- **`WritingSessionLog`:** `id`, `project_id`, `user_id`, `date` (local date), `words_added`, `words_deleted`, `net_words`. Unique `(project_id, user_id, date)`.

### 2. Manuscript & Outliner (`manuscript`)
- **`Book`:** `id`, `project_id`, `title`, `subtitle`, `blurb`, `sort_order`, `target_word_count`, `status`, `deleted_at`.
- **`Part`:** `id`, `book_id`, `title`, `synopsis`, `sort_order`, `deleted_at` (optional Act/Part wrapper).
- **`Chapter`:** `id`, `book_id`, `part_id` (nullable), `title`, `synopsis`, `sort_order`, `status`, `deleted_at`.
- **`Scene`:** `id`, `project_id`, `chapter_id`, `title`, `synopsis`, `status` (`idea|outline|first_draft|revised|finalized`), `content_json` (JSONB TipTap doc), `content_text` (TEXT plain projection), `word_count` (INT), `target_word_count` (INT nullable), `pov_character_id` (nullable FK `Character`), `primary_location_id` (nullable FK `Location`), `is_flashback` (BOOL), `author_notes` (TEXT), `revision` (INT optimistic lock), `sort_order`, `deleted_at`, `updated_at`.
- **`SceneBeat`:** `id`, `scene_id`, `text`, `beat_type` (`plot|action|dialogue|reveal`), `is_done` (BOOL), `sort_order`.
- **`SceneSnapshot`:** `id`, `scene_id`, `label`, `is_auto` (BOOL), `content_json`, `content_text`, `word_count`, `created_by`, `created_at`.
- **`SceneEntityLink`:** `id`, `scene_id`, `entity_type` (`character|location|item|faction|lore|plotline`), `entity_id` (UUID), `role` (`present|pov|mentioned|primary`), `notes`. Unique `(scene_id, entity_type, entity_id)`.

### 3. Story Bible (`world`)
All Story Bible entities share common base columns: `id` (UUID), `project_id`, `name`, `aliases` (JSONB list of strings), `summary` (short text), `description_json` / `description_text` (rich text), `custom_fields` (JSONB key-value pairs), `tags` (JSONB list), `primary_asset_id` (nullable FK `MediaAsset`), `deleted_at`, `created_at`, `updated_at`.

- **`Character`:** base fields + `role_type` (`protagonist|antagonist|supporting|minor|other`), `status_label` (e.g., Alive, Missing, Deceased), `birth_tick` (BIGINT nullable — story tick when born/entered), `death_tick` (BIGINT nullable — story tick when died/permanently removed), `arc_summary`, `speech_style` (helps keep dialogue distinct and informs comic/screenplay lettering!).
- **`CharacterLook` (Optional Wardrobe / Appearance Preset — Comic & Film Continuity):** `id`, `project_id`, `character_id`, `name` (e.g. `"Rain-Soaked Blue Coat"`), `description`, `reference_asset_id` (nullable FK `MediaAsset`), `sort_order`.
- **`Location` (Hierarchical Environment):** base fields + `parent_id` (self-FK nullable for `World → Region → City → Building → Room`), `location_kind` (`world|continent|region|city|district|building|room|vehicle|other`), `atmosphere_notes` (lighting, weather, sensory palette — huge help for both prose and comic art!), `is_mobile` (BOOL — e.g., a ship/train that moves!).
- **`LocationRoute`:** `id`, `project_id`, `from_location_id`, `to_location_id`, `travel_minutes` (INT — minimum travel duration in story minutes/ticks), `mode` (e.g., `foot`, `horse`, `car`, `train`, `flight`, `magic`), `bidirectional` (BOOL default true), `notes`.
- **`StoryItem`:** base fields + `is_unique` (BOOL default false — when `true`, Continuity Engine enforces it cannot exist in two places at once!), `current_owner_id` (nullable FK `Character`), `origin_location_id` (nullable FK `Location`).
- **`Faction`:** base fields + `faction_type`, `headquarters_id` (nullable FK `Location`), `motto`, `goals`.
- **`LoreEntry`:** base fields + `category` (`magic|technology|history|culture|religion|biology|rule|research`), `era_label`.
- **`Plotline`:** `id`, `project_id`, `name`, `color_hex`, `plotline_type` (`main|subplot|character_arc|mystery|theme`), `summary`, `sort_order`, `deleted_at`.
- **`EntityRelationship`:** `id`, `project_id`, `source_type`, `source_id`, `target_type`, `target_id`, `relation_label` (e.g., `sibling_of`, `rival_of`, `member_of`, `owns`), `is_bidirectional` (BOOL), `start_tick` (BIGINT nullable), `end_tick` (BIGINT nullable), `notes`.

### 4. Shared Project Media Library (`media_lib`)
- **`MediaAsset`:** `id` (UUID), `project_id`, `title`, `caption`, `original_path`, `web_path` (resized WebP), `thumb_path` (400px WebP), `mime_type`, `width`, `height`, `file_size_bytes`, `sha256`, `tags` (JSONB — e.g., `["portrait", "night", "panel-ready"]`), `focal_x` (FLOAT 0–1 default 0.5), `focal_y` (FLOAT 0–1 default 0.5), `art_prompt_notes` (TEXT — art direction / prompt / artist credit), `processing_status` (`pending|ready|failed`), `uploaded_by`, `deleted_at`, `created_at`.
- **`AssetAttachment`:** `id`, `project_id`, `asset_id` (FK `MediaAsset`), `target_type` (`character|location|item|faction|lore|scene|timeline_event|book`), `target_id` (UUID), `is_primary` (BOOL), `sort_order`, `context_note` (e.g., "Act II outfit", "Establishing shot"). Unique `(asset_id, target_type, target_id)`.

### 5. Timeline & Continuity (`timeline`)
- **`TimelineConfig`:** `project_id` (PK/1:1), `time_mode` (`real_calendar|story_days|custom_calendar|relative`), `epoch_label` (e.g., `2026-01-01` or `Day 1`), `calendar_schema` (JSONB for custom eras/months/days-per-month/hours-per-day), `time_of_day_presets` (JSONB mapping `Dawn=360`, `Morning=540`, `Noon=720`, `Afternoon=900`, `Evening=1140`, `Night=1320` minutes).
- **`TimelineEvent`:** `id` (UUID), `project_id`, `title`, `summary`, `scene_id` (nullable FK `Scene`), `book_id` (nullable FK `Book`), `location_id` (nullable FK `Location`), `start_tick` (BIGINT — canonical comparable story minute/unit!), `end_tick` (BIGINT — always `>= start_tick`), `time_precision` (`exact|time_of_day|day|month|year|relative`), `display_time_label` (e.g., `"Day 4 · Evening"` or `"1947-08-15 18:30"`), `relative_anchor_event_id` (nullable self-FK), `relative_offset_ticks` (BIGINT nullable — e.g., `+120` = 2 hours after anchor), `simultaneous_group_id` (UUID nullable — easy "happening at the same time" grouping in relative mode), `sequence_order` (INT), `color_hex`, `deleted_at`.
- **`EventParticipant`:** `id`, `event_id`, `character_id`, `presence_role` (`pov|present|mentioned`), `state_effect` (`none|born_enters|dies_exits|incapacitated|recovered|wardrobe_change`), `look_id` (nullable FK `CharacterLook`), `state_tags` (JSONB list, e.g. `["injured:left_arm", "wet"]`), `notes`. Unique `(event_id, character_id)`.
- **`EventItem`:** `id`, `event_id`, `item_id`, `holder_character_id` (nullable FK `Character`), `presence_role` (`present|mentioned`). Unique `(event_id, item_id)`.
- **`EventPlotline`:** `event_id`, `plotline_id`.
- **`ContinuityConflict`:** `id`, `project_id`, `fingerprint` (CHAR 64 — stable hash of rule + entity + event pair so dismissals survive re-scans!), `conflict_type` (`location_overlap|impossible_travel|lifespan_violation|unique_item_overlap|chronology_order|state_continuity`), `severity` (`error|warning|info`), `entity_type`, `entity_id`, `event_a_id`, `event_b_id` (nullable), `message` (plain-English explanation), `details_json` (locations, overlap minutes, required vs actual travel minutes, look/state diff), `status` (`open|dismissed|resolved`), `dismiss_reason` (TEXT), `dismissed_by`, `detected_at`.

### 6. Exports & Comic Studio (`exports`, `comics`)
- **`ExportJob`:** `id`, `project_id`, `requested_by`, `export_kind` (`novel_docx|novel_epub|novel_pdf|novel_md|story_bible_pdf|story_bible_md|project_zip|comic_pdf|comic_cbz|comic_png|comic_webtoon`), `scope_json` (book/chapter/issue selection & formatting options), `status` (`queued|running|completed|failed`), `output_path`, `file_size_bytes`, `error_message`, `created_at`, `expires_at`.
- **`ComicIssue`:** `id`, `project_id`, `book_id` (nullable), `title`, `reading_direction` (`ltr|rtl`), `page_format` (`us_comic|manga_b5|a4|webtoon_strip`), `default_font_family`, `status`, `created_at`, `updated_at`.
- **`ComicPage`:** `id`, `issue_id`, `page_number`, `layout_template` (e.g., `grid_2x2`, `grid_3x2`, `hero_top_3`, `splash_1`, `custom`), `background_color`, `gutter_px`, `margin_px`.
- **`ComicPanel`:** `id`, `page_id`, `panel_index`, `rect_json` (`{x, y, w, h}` normalized 0..1 coordinates), `source_scene_id` (nullable FK `Scene`), `source_paragraph_range` (JSONB), `asset_id` (nullable FK `MediaAsset`), `crop_json` (`{zoom, offsetX, offsetY}`), `border_style`, `visual_prompt_note`.
- **`PanelOverlay`:** `id`, `panel_id`, `overlay_type` (`speech|thought|shout|whisper|caption|sfx`), `speaker_character_id` (nullable FK `Character`), `text`, `rect_json` (`{x, y, w, h}`), `tail_target_json` (`{x, y}` nullable), `style_json` (font, size, fill, stroke, rotation), `sort_order`.

### 7. Film, Screenplay, Breakdown, Stripboard & Storyboard (`screenplay`, Deferred Phase 3 — Slices `013`–`015`)
Per ADR-0007 and `docs/11-film-and-screenplay.md`, Film tables attach directly to the same `Project`, `Character`, `CharacterLook`, `Location`, `StoryItem`, `MediaAsset`, and `TimelineEvent` core — requiring **zero** rework to Slices `000`–`012`:
- **`Production`:** `id`, `project_id`, `title`, `production_kind` (`feature|short|series`), `logline`, `status`, `sort_order`, `deleted_at`.
- **`Season` & `Episode` (Episodic Series only):** `Season(id, production_id, season_number, title)`; `Episode(id, season_id, episode_number, title, synopsis, target_runtime_minutes, sort_order, deleted_at)`.
- **`ScriptScene`:** `id`, `project_id`, `production_id`, `episode_id` (nullable), `scene_number` (e.g. `"12A"`), `int_ext` (`INT|EXT|INT/EXT`), `location_id` (nullable FK `Location`), `slugline_location_text`, `time_of_day` (`DAY|NIGHT|DAWN|DUSK|CONTINUOUS|LATER`), `is_continuous` (BOOL), `content_json` (JSONB TipTap screenplay blocks), `content_text`, `estimated_eighths` (INT — 1/8th pages for 1st AD scheduling), `source_novel_scene_id` (nullable FK `Scene`), `timeline_event_id` (nullable FK `TimelineEvent`), `revision` (INT optimistic lock), `sort_order`, `deleted_at`.
- **`BreakdownTag`:** `id`, `script_scene_id`, `category` (`cast|prop|wardrobe|makeup|extras|sfx|vfx|stunt|vehicle|sound|note`), `label`, `quantity` (INT default 1), `entity_type` (nullable), `entity_id` (nullable UUID linking `Character`/`StoryItem`/`CharacterLook`), `text_anchor_json` (optional span in script), `notes`.
- **`ShootingDay` & `StripItem` (Stripboard):** `ShootingDay(id, production_id, day_number, shoot_date, call_time, primary_location_id, notes)`; `StripItem(id, shooting_day_id, script_scene_id, sort_order, estimated_shoot_minutes)` — completely decouples shooting order from story order!
- **`ShotCard` (Shot List, Storyboard & Browser Animatic):** `id`, `script_scene_id`, `shot_number` (`"1A"`), `shot_size` (`EWS|WS|MLS|MS|MCU|CU|ECU|OTS|POV|INSERT`), `camera_angle`, `camera_movement`, `lens_mm`, `axis_note`, `lighting_note`, `audio_dialogue_cue`, `duration_seconds` (FLOAT), `asset_id` (nullable FK `MediaAsset` storyboard frame), `crop_json`, `sort_order`.
