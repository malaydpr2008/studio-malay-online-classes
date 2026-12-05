# 13 · API Contract: Conventions, Errors, Permissions & Endpoint Catalog

> **Who reads this:** `backend-engineer` before adding any endpoint; `frontend-engineer` before calling one. Field lists come from `docs/domain/*`; this file defines URL shapes, behaviour, errors, permissions, and the list of endpoints per slice.
> **Rule:** an endpoint not listed here needs a line added here in the same PR (with the slice number).

## 1. Basics
- Base path: `/api/v1/`. JSON only (`application/json`), except uploads (`multipart/form-data`) and file downloads.
- Field names: `snake_case`. IDs: UUID strings. Real-world times: ISO 8601 UTC (`2026-11-22T10:15:00Z`). Story time: integer ticks + `time_input` objects (`docs/domain/06-timeline.md` §5).
- Auth: `django-allauth` headless **browser** session (cookie + CSRF header `X-CSRFToken`). No tokens in `localStorage`. All `/api/v1/` endpoints except `health/` require login.
- **Two-step sign-in (TOTP) is required for every account.** Every `/api/v1/` route except `health/` and `GET /me/` also needs TOTP set up; a signed-in user without it gets `403 mfa_setup_required`. `GET /me/` stays open so the web app can read `mfa_enabled` and send the user to setup.
- OpenAPI: `drf-spectacular`. Every view has `@extend_schema(operation_id=..., tags=[...], request=..., responses=...)`.
  - `operation_id` = `<resource>_<action>`, e.g. `scenes_list`, `scenes_retrieve`, `scenes_content_update`, `binder_move`.
  - `tags` = Django app name (`manuscript`, `world`, …).
- Project-scoped URLs always contain the project id: `/api/v1/projects/{project_id}/<resource>/` and `/api/v1/projects/{project_id}/<resource>/{id}/`. The router mixin (`core.views.ProjectScopedViewSet`) loads the project, checks membership, and filters the queryset by project.
- Client may send its own `id` (UUID) on create. Re-sending the same create with the same `id` returns **200** with the existing object (idempotent retries from the offline buffer). Same `id` with different content → `409 id_conflict`.

## 2. Lists, pagination, filtering, ordering
- Default: **cursor pagination** (`?cursor=…&limit=50`, max `limit=200`). Response: `{"results": [...], "next": "<cursor|null>", "previous": "<cursor|null>"}`.
- Small bounded lists (beats of a scene, members, calendars, entity types) return a plain array — marked "array" in the catalog.
- Trees (binder, locations) have dedicated `tree/` endpoints returning nested JSON without long text.
- Filtering: explicit query params documented per endpoint (implemented with `django-filter` `FilterSet` classes). Unknown params are ignored.
- Text search: `?q=` (trigram/ILIKE over name/title + aliases).
- Ordering: `?ordering=field` / `-field` from an allow-list per endpoint.
- List responses never include long text fields (`content_json`, `description_json`, …). Detail responses do; scene content has its own endpoint.

## 3. Writes
- `POST` create → `201` + full object. `PATCH` partial update → `200` + full object. `PUT` only for whole-document endpoints (scene content, time input).
- `DELETE` = soft delete → `204`. `POST …/{id}/restore/` → `200`. Purge only via Trash endpoints (owner).
- Every model with `revision` requires `"revision": <int>` in `PATCH`/`PUT` bodies (§4).
- Bulk changes use explicit action endpoints (`binder/move/`, `…/reorder/`), never "PATCH a list".

## 4. Concurrency (409)
- Body: `{"type": "revision_conflict", "code": "revision_conflict", "detail": "This scene was changed in another tab or device.", "current": { …full current object… }}`.
- The frontend shows a side-by-side choice for prose (keep mine / keep theirs / copy mine into a snapshot) and a simple "reload and re-apply" for metadata.

## 5. Errors (one shape everywhere)
Custom exception handler `core/errors.py::api_exception_handler`:
```json
{"type": "validation_error|domain_error|not_found|permission_denied|not_authenticated|revision_conflict|rate_limited|server_error",
 "code": "stable_snake_case_code",
 "detail": "Plain-English message the UI can show as-is.",
 "fields": {"field_name": ["message"]}}
```
| HTTP | `type` | When |
|---|---|---|
| 400 | `validation_error` | Serializer errors (`fields` filled). |
| 401 | `not_authenticated` | No session. |
| 403 | `permission_denied` | Member, but role not allowed. |
| 404 | `not_found` | Missing **or not a member** (never reveal existence). |
| 409 | `revision_conflict` / `domain_error` | Revision mismatch, or a domain state conflict (codes below). |
| 413 | `domain_error` (`file_too_large`) | Upload over limit. |
| 422 | `domain_error` | Valid shape but breaks a domain rule. |
| 429 | `rate_limited` | Login/upload throttles. |

Other client errors (405, 406, 415, malformed JSON) use the same shape with type `validation_error` and DRF's own code (e.g. `method_not_allowed`, `parse_error`). A missing `revision` on `PATCH`/`PUT` is 400 `validation_error` with code `revision_required` and `fields.revision`. The allauth endpoints under `/_allauth/` are **not** wrapped: they keep allauth's own error shape.

**Stable domain codes** (add new ones here): `module_not_available`, `work_kind_incompatible`, `chapter_required`, `wrong_container`, `tree_cycle`, `tree_too_deep`, `entity_in_use`, `entity_type_in_use`, `merge_kind_mismatch`, `custom_field_invalid`, `richtext_invalid`, `relative_cycle`, `event_has_dependents`, `calendar_in_use`, `managed_by_scene`, `time_out_of_range`, `time_input_invalid`, `look_wrong_owner`, `media_kind_not_enabled`, `file_type_not_allowed`, `file_too_large`, `document_not_utf8`, `asset_in_use_by_map`, `reference_only_in_export`, `id_conflict`, `import_unsafe_archive`, `import_expired`, `job_limit_reached`, `last_owner`, `revision_required`, `slug_taken`, `purge_confirmation_mismatch`, `project_archived`, `mfa_setup_required`, `project_not_trashed`.

Where the new codes come from:
- `slug_taken` (409, `fields.slug`): `PATCH /projects/{p}/` with a slug the owner already uses.
- `purge_confirmation_mismatch` (422): `purge/` with a `confirm_title` that does not match.
- `project_archived` (409, `domain_error`): any write in an archived universe (§6).
- `mfa_setup_required` (403, `permission_denied`): signed in but no TOTP yet (§1).
- `revision_required` (400, `validation_error`): see above.
- `project_not_trashed` (409): raised only by `projects.services.purge_project` as a safety check; the API cannot reach it because `purge/` answers 404 for a universe that is not in Trash.
- `mfa_unavailable` (503, allauth error shape on `/_allauth/`): a stored two-step secret cannot be decrypted (wrong or lost `MFA_ENCRYPTION_KEY`); the log names the user id only.

## 6. Permission matrix
Non-members always get 404. Rows are resources; cells say which actions the role may do (R = read, C = create, U = update, D = soft delete, P = purge, X = special actions).

| Resource | owner | editor | illustrator | reader |
|---|---|---|---|---|
| Project settings, modules, calendars | R U D P | R | R | R |
| Members & invites (Slice 013) | R C U D | R | R | R |
| Works, parts, chapters, scenes, matter pages, beats, plotlines, structure | R C U D P | R C U D | R | R |
| Scene content, snapshots, drafts | R C U X | R C U X | R | R |
| Story Bible entities, types, relationships, looks, glossary, arcs | R C U D P | R C U D | R (+ U looks' `reference_asset`) | R |
| Media assets, attachments, regions, generation records, collections | R C U D P | R C U D | R C U D | R |
| Maps, pins, areas | R C U D P | R C U D | R C U D | R |
| Timeline events, participants, facts, calendars' events | R C U D P | R C U D | R | R |
| Continuity: view / run / dismiss | R X | R X | R | R |
| Secrets, knowledge, threads, notes | R C U D P | R C U D | R | R (secrets hidden from readers: `reader` gets 404 on `secrets/` — spoilers) |
| Exports / hardcopy pack | X | X | X (comic exports only) | — |
| Folder export | X | X | — | — |
| Imports (manuscript, folder) | X | X | — | — |
| Comics (scripts, issues, pages, panels, overlays) | R C U D P | R C U D | R C U D | R |
| Trash: restore / purge | restore, purge | restore | restore (media/comics) | — |
| Background jobs (`jobs/{id}/`, `download/`) | R X (cancel) | R X (cancel) | R (cancel own) | R (cancel own) |

**Trash letters.** Every trash action needs read on `core.trash` (readers get 403). `restore/` then needs `d`, and `purge/` needs `p`, on the **kind's own resource** (e.g. a scene needs `manuscript.structure`). A role that hides the kind's resource (`None`) gets 404. Note (security review, Slice 001): because `world.map` gives the illustrator `d`, the rule also lets an illustrator restore maps; decide at Slice 009 whether that is wanted or the map rule needs narrowing.

**Jobs.** Anyone who is a member may read a job and download its output. Cancel is for the owner, an editor, or the member who started the job (otherwise 403). A finished job is returned unchanged. Before export jobs exist (Slices 011/012): readers must not download exports containing `knowledge.secret` content, and `portability.export` gives the illustrator `x` while the matrix allows comic exports only — the export views must enforce both.

**Archived lock.** In an archived universe every unsafe method (`POST`, `PATCH`, `PUT`, `DELETE`) answers `409 project_archived`. Still allowed: `archive/`, `unarchive/`, `DELETE` of the universe (to Trash), `restore/`, `purge/` and job cancel. Reads are never blocked. The check runs after sign-in, membership and role checks, and before the body is read.

Implement as one table in code: `core/permissions.py::ROLE_RULES = {"manuscript.scene": {"owner": "rcudpx", "editor": "rcudx", ...}}`, checked by `ProjectRolePermission`. Every viewset declares its `permission_resource` key. Tests: for each resource key, one allowed and one denied case per role (`tests/test_permissions.py` uses a parametrized table).

## 7. Endpoint catalog
`{p}` = project id. "array" = unpaginated list. Slice numbers say when the endpoint must exist.

### 7.1 Core, accounts, projects (000–001)
| Method & path | Purpose |
|---|---|
| `GET /health/` | Liveness (no auth). |
| `GET/PATCH /me/` | Profile, theme, timezone, `editor_prefs` (merged key by key; `domain/01` §1). `GET` also returns `mfa_enabled`. |
| `GET/POST /projects/` | List my universes / create. Filters: `archived=true|false` (default `false`); `trashed=true` (only universes I own that are in Trash; ignores `archived`; each row has `purge_after`); `q` (title contains, any case); `ordering` = `title`, `-title`, `updated_at`, `-updated_at` (default `-updated_at`). Cursor-paginated. |
| `GET /projects/by-slug/{slug}/` | Resolve a slug from the URL to the project (for routing). Looks only among universes the caller is a member of and prefers one they own (slugs are unique per owner only). Missing, not a member and trashed all give the same 404 body. |
| `GET/PATCH/DELETE /projects/{p}/` | Detail / update / soft delete. |
| `POST /projects/{p}/archive/`, `/unarchive/`, `/restore/` | Owner only. `restore/` finds the universe among those the caller owns, trashed included. |
| `POST /projects/{p}/purge/` `{confirm_title}` | Owner only; the universe must be in Trash (else 404). `confirm_title` must equal the title after NFC (case and spaces count), else 422 `purge_confirmation_mismatch`. → 204. |
| `GET /projects/{p}/members/` | array. |
| `GET /projects/{p}/trash/` | Trashed items across kinds: `{kind, id, title, deleted_at}`; filter `kind`. |
| `POST /projects/{p}/trash/restore/` `{kind, id}` · `POST /projects/{p}/trash/purge/` `{kind, id}` | |
| `GET /projects/{p}/jobs/{id}/` · `GET /projects/{p}/jobs/{id}/download/` · `POST /projects/{p}/jobs/{id}/cancel/` | Background jobs (§6 for who may cancel). A job of another universe is 404. |

### 7.2 Manuscript (002–003)
| Method & path | Purpose |
|---|---|
| `GET/POST /projects/{p}/series/`, `GET/PATCH/DELETE …/series/{id}/` | |
| `GET/POST /projects/{p}/works/`, `GET/PATCH/DELETE …/works/{id}/` | Filters: `series`, `work_kind`, `status`. |
| `GET /projects/{p}/works/{id}/tree/` | Binder tree: parts → chapters → scenes with `{id, title, status, word_count, sort_order, has_timeline_event, conflict_count}`; matter pages. |
| `GET /projects/{p}/works/{id}/outline/` | Outliner rows (scene metadata + computed columns; filters `status`, `pov`, `location`, `plotline`, `missing_time`, `has_conflict`). |
| `GET /projects/{p}/works/{id}/plotline-matrix/` | Rows = chapters, columns = plotlines, cells = scene ids. |
| `GET/POST …/works/{id}/anthology-entries/`, `DELETE …/anthology-entries/{eid}/` | |
| `GET/POST /projects/{p}/parts/`, `…/chapters/`, `…/scenes/`, `…/matter-pages/` + detail `GET/PATCH/DELETE` | Metadata only. Filters: `work`, `part`, `chapter`. |
| `POST /projects/{p}/binder/move/` | Body `{"kind": "part|chapter|scene|matter_page", "id", "target": {"work_id", "part_id?", "chapter_id?"}, "before_id?", "after_id?"}`. Validates container rules (`wrong_container`, `chapter_required`). Returns the updated tree fragment. |
| `GET/PUT /projects/{p}/scenes/{id}/content/` | Content read / save `{content_json, revision}` → `{revision, word_count, updated_at, links_changed: bool}`. |
| `POST …/scenes/{id}/split/` `{block_index, char_offset}` · `POST /projects/{p}/scenes/merge/` `{first_id, second_id}` · `POST …/scenes/{id}/duplicate/` | |
| `GET/POST …/scenes/{id}/beats/` (array), `PATCH/DELETE …/beats/{bid}/`, `POST …/scenes/{id}/beats/reorder/` `{ids: [...]}` | |
| `GET/POST …/scenes/{id}/snapshots/`, `GET …/snapshots/{sid}/`, `POST …/snapshots/{sid}/restore/`, `GET …/snapshots/{sid}/diff/?against=current|<sid>` | Diff = list of `{op: equal|insert|delete, text}` on plain text (Python `difflib` word-level). |
| `GET/POST …/works/{id}/drafts/`, `GET …/drafts/{did}/compare/?against=current|<did>` | Freeze draft / compare. |
| `GET/POST /projects/{p}/plotlines/`, detail, `POST …/plotlines/reorder/` | |
| `GET /structure-templates/` | Static list (not project-scoped). |
| `GET/POST …/works/{id}/structure-beats/`, detail, `POST …/works/{id}/structure-beats/apply-template/` `{template_key}` | |
| `GET /projects/{p}/writing-log/?from=&to=` | Daily stats + streak. |
| `GET /projects/{p}/search/?q=&kinds=scene,entity,note,event&work=&regex=&case=&whole_word=` | Results with snippets (`<mark>`-free: return `{text, highlights: [[start, end]]}`). |
| `POST /projects/{p}/replace/preview/` `{find, replace, options, scope}` → matches · `POST /projects/{p}/replace/apply/` → job | Apply snapshots every touched scene first (`before_bulk_replace`). |

### 7.3 World / Story Bible (004–005, maps 009)
| Method & path | Purpose |
|---|---|
| `GET/POST /projects/{p}/entity-types/` (array), `PATCH/DELETE …/{id}/`, `POST …/reorder/` | Custom types and field schemas. |
| `GET /projects/{p}/entities/?q=&type=&base_kind=&tag=&canon_status=` | Generic search (mention autocomplete, pickers). Returns `{id, name, aliases, entity_type_key, base_kind, thumb_url}`. |
| `GET /projects/{p}/entities/{id}/` | Generic detail (base fields + `profile` of the typed child as read-only). |
| Typed CRUD: `/characters/`, `/locations/`, `/items/`, `/factions/`, `/lore/`, `/custom-entities/` (004); `/species/`, `/cultures/`, `/languages/`, `/religions/`, `/magic-systems/`, `/titles/` (005) | `GET/POST` list/create, `GET/PATCH/DELETE {id}`. Each serializer = base fields + typed fields. `custom-entities` requires `entity_type_id` of a custom type. |
| `GET /projects/{p}/locations/tree/` | Nested tree. |
| `POST /projects/{p}/locations/{id}/move/` `{parent_id, before_id?, after_id?}` | Tree move (cycle check). |
| `GET/POST /projects/{p}/location-routes/`, detail | Filters: `location` (either end). |
| `GET /projects/{p}/entities/{id}/appearances/` · `/backlinks/` · `/relationships/?at_tick=` · `/gallery/` (006) · `/journey/` (007) · `/history/` (007) · `/facts/` (009) · `/knowledge/` (010) | Computed tabs. |
| `POST /projects/{p}/entities/{id}/merge/` `{into_id}` → job | |
| `GET/POST /projects/{p}/relation-types/` (array), detail | |
| `GET/POST /projects/{p}/relationships/`, detail | Filters: `entity`, `relation_type`, `category`. |
| `GET /projects/{p}/characters/{id}/family-tree/?depth=3&at_tick=` | Nodes + edges. |
| `GET/POST /projects/{p}/looks/?entity=`, detail, reorder | `EntityLook`. |
| `GET/POST /projects/{p}/glossary-terms/?language=&q=`, detail | |
| `GET/POST /projects/{p}/character-arcs/?character=&work=`, detail; `…/character-arcs/{id}/beats/` | |
| `GET/POST/DELETE /projects/{p}/scenes/{id}/entity-links/` (array) · `PATCH …/entity-links/{lid}/` `{role, notes}` | Scene cast & tags. |
| `GET/POST /projects/{p}/maps/`, detail; `GET/POST/PATCH/DELETE …/maps/{id}/pins/`, `…/maps/{id}/areas/` | Slice 009. |
| `GET /projects/{p}/maps/{id}/positions/?at_tick=` · `GET …/maps/{id}/journey/?character_id=&from_tick=&to_tick=` | Characters on a map at time T; journey polyline. |

### 7.4 Media (006)
| Method & path | Purpose |
|---|---|
| `POST /projects/{p}/media/` (multipart: `file`, `title?`, `tags?` JSON string, `source_kind?`, `attach_to?` JSON string `{"entity_id"|"scene_id"|…: uuid, "is_primary": bool}`) | 201 new, 200 duplicate (`duplicate_of`). |
| `GET /projects/{p}/media/?q=&media_kind=&tag=&source_kind=&approval_status=&attached_to_entity=&unattached=true` | |
| `GET/PATCH/DELETE /projects/{p}/media/{id}/` · `GET …/media/{id}/file/?variant=thumb|web|original` · `GET …/media/{id}/usage/` · `POST …/media/{id}/new-version/` · `GET …/media/{id}/versions/` | |
| `GET/POST/PATCH/DELETE /projects/{p}/media/{id}/regions/` | |
| `GET/PUT /projects/{p}/media/{id}/generation-record/` | |
| `GET/POST /projects/{p}/attachments/?entity=|scene=|chapter=|work=|event=|look=|note=`, `PATCH/DELETE …/{id}/`, `POST /projects/{p}/attachments/reorder/` `{target, ids}` | Galleries. |
| `GET/POST /projects/{p}/collections/`, detail, `…/collections/{id}/items/` | Moodboards. |

### 7.5 Timeline & continuity (007–009)
| Method & path | Purpose |
|---|---|
| `GET/PATCH /projects/{p}/timeline/config/` | |
| `GET/POST /projects/{p}/calendars/` (array), detail | |
| `POST /projects/{p}/timeline/parse-time/` `{time_input}` → `{start_tick, end_tick, resolved_precision, display_label}` | Preview only. |
| `POST /projects/{p}/timeline/format-ticks/` `{items: [{start_tick, end_tick, precision}], calendar_id?}` → labels | |
| `GET/POST /projects/{p}/events/?from_tick=&to_tick=&character=&location=&plotline=&work=&kind=&parent=&unplaced=` · detail `GET/PATCH/DELETE` | Create/update take `time_input`, not ticks. |
| `GET/POST /projects/{p}/events/{id}/participants/` (array), `PATCH/DELETE …/participants/{pid}/` · same for `/items/`, `/entities/`; `PUT …/events/{id}/plotlines/` `{ids}` | `409 managed_by_scene` for add/remove on primary scene events. |
| `PUT /projects/{p}/scenes/{id}/timeline-sync/` `{time_input}` · `DELETE …/timeline-sync/` | Scene sync (domain 06 §6). |
| `POST /projects/{p}/events/{id}/to-scene/` `{chapter_id?, work_id?}` | |
| `GET /projects/{p}/timeline/lanes/?by=character|location|plotline&ids=&from_tick=&to_tick=&work=&kind=` | Swimlane data (domain 06 §10). |
| `PUT /projects/{p}/characters/{id}/lifecycle/` `{birth: time_input|null, death: time_input|null}` | Creates/updates birth/death events. |
| `GET/POST /projects/{p}/facts/?entity=&attribute=`, detail | Slice 009. |
| `GET /projects/{p}/world-state/?at_tick=&ids=` · `GET /projects/{p}/scenes/{id}/context/` | Slice 009. |
| `GET /projects/{p}/continuity/summary/` → `{errors, warnings, infos, last_run_at}` | Top-bar badge. |
| `GET /projects/{p}/continuity/conflicts/?status=&severity=&rule=&subject=&event=&scene=` | |
| `POST /projects/{p}/continuity/run/` → `{ran: "sync"|"job", job_id?}` | |
| `POST …/conflicts/{id}/dismiss/` `{reason}` · `POST …/conflicts/{id}/reopen/` · `POST …/conflicts/{id}/quick-fix/` `{action: "set_mentioned"|"mark_flashback", participant_id?|scene_id?}` | |

### 7.6 Knowledge (005 notes, 010 rest)
| Method & path | Purpose |
|---|---|
| `GET/POST /projects/{p}/notes/?inbox=&kind=&tag=&q=&work=`, detail | |
| `GET/POST /projects/{p}/secrets/`, detail; `…/secrets/{id}/subjects/`; `…/secrets/{id}/knowledge-events/`; `…/secrets/{id}/reveals/` | |
| `GET /projects/{p}/knowledge-matrix/?at_tick=&character_ids=&secret_ids=` | Characters × secrets grid. |
| `GET /projects/{p}/secrets/report/?work=` | Reveals, hints, dramatic irony spans. |
| `GET/POST /projects/{p}/threads/?work=&status=&kind=`, detail; `…/threads/{id}/anchors/` (+ reorder) | |
| `GET /projects/{p}/threads/report/?work=` | Unpaid setups, payoff before setup, long silence. |

### 7.7 Portability (011)
| Method & path | Purpose |
|---|---|
| `POST /projects/{p}/exports/` `{export_kind, …params}` → job | Kinds in domain 08 §2. |
| `POST /projects/{p}/imports/manuscript/` (multipart `file`, `options` JSON) → import session | |
| `POST /projects/{p}/folder-export/` `{include_media: true, include_hardcopy_pdfs: false}` → job; result lists the volume files to download | |
| `POST /projects/{p}/folder-imports/` `{manifest: [{path, sha256, size}]}` → import session `{id, needed_paths: [...]}` (paths whose hash differs from the server's base) | Step 1. |
| `POST /projects/{p}/import-sessions/{id}/files/` (multipart, many files, ≤ 50 MB per request; each part named by its relative path) | Step 2, repeat until all `needed_paths` are sent. |
| `POST /projects/{p}/import-sessions/{id}/analyze/` → job | Step 3; status becomes `ready_for_review`. |
| `POST /projects/import-new/` `{manifest}` → session (new project); then the same files/analyze/apply steps | |
| `GET /projects/{p}/import-sessions/{id}/` (preview) · `PATCH …/{id}/` `{decisions}` · `POST …/{id}/apply/` → job · `POST …/{id}/discard/` | |

### 7.8 Comics (014–016)
| Method & path | Purpose |
|---|---|
| `GET/POST /projects/{p}/adaptation-scripts/`, detail; `…/{id}/sources/` (array, add/remove/reorder) | |
| `POST …/adaptation-scripts/{id}/extract/` `{source_ids?: [...]}` → sync if ≤ 20 sources, else job | |
| `GET/POST …/adaptation-scripts/{id}/beats/`, `PATCH/DELETE …/beats/{bid}/`, `POST …/beats/reorder/`, `…/beats/{bid}/lines/` (+ reorder), `…/beats/{bid}/characters/` | Script table. |
| `POST …/adaptation-scripts/{id}/match-visuals/` · `GET …/adaptation-scripts/{id}/drift/` | |
| `GET/POST /projects/{p}/comic-issues/?work=`, detail | |
| `POST …/comic-issues/{id}/auto-layout/` `{from_page?: int}` → pages (respects locks) | |
| `GET …/comic-issues/{id}/pages/` (array with panels and overlays), `PATCH …/pages/{pid}/` (template switch reflows unlocked panels), `POST …/pages/` (add), `DELETE …/pages/{pid}/`, `POST …/comic-issues/{id}/pages/reorder/` | |
| `PATCH …/panels/{id}/` (asset, crop, rect, border, lock) · `POST …/panels/{id}/split/` · `POST …/panels/merge/` | |
| `GET/POST …/panels/{id}/overlays/`, `PATCH/DELETE …/overlays/{oid}/`, `POST …/overlays/{oid}/fit/` | Lettering authority. |
| `POST …/comic-issues/{id}/export/` `{format: pdf|cbz|png_zip|webtoon, bleed: bool}` → job | Slice 016. |

## 8. Binder move rules (`binder/move/`)
1. Load the item and target container with `select_for_update()`.
2. Validate: same project; target work allows the kind (domain 02 §1 table); a scene in a `novel` needs a chapter; a chapter's part must be in the target work.
3. Place with `core.ordering.place()` (conventions §6).
4. If a scene changed work, update its timeline events' `work` and rerun rule 5 for both works.
5. Return the changed fragment of the tree so the UI can reconcile without a full reload.

## 9. Upload rules
- Max request size is enforced by Caddy (`request_body max_size 50MB`) and Django (`DATA_UPLOAD_MAX_MEMORY_SIZE` small; files stream to disk via `TemporaryFileUploadHandler`).
- Throttle: 60 uploads/minute/user (`ScopedRateThrottle`).
- Cloudflare Tunnel limits each request body to 100 MB. So the Project Folder is **never uploaded as one ZIP**. The browser picks the folder (`<input type="file" webkitdirectory>`), reads `.studio/base.json`, hashes every file locally (Web Crypto SHA-256), and uploads only **changed or new** files in batches of ≤ 50 MB per request (`docs/14-offline-project-folder.md` §5). The server re-checks every hash and file (the browser is not trusted).
- Folder **exports** are split into volumes: `text.zip` (everything except media originals) plus `media-01.zip`, `media-02.zip`, … of ≤ 1 GB each.
