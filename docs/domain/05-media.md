# Domain 05 · Media Library

> Read first: `docs/domain/00-conventions.md`, `docs/15-media-and-ai-policy.md` (what is allowed and why). Decision records: ADR-0005 (private serving), ADR-0011 (no video/audio for now, AI never on this server).
> Built in: Slice 006. `AssetRegion` and `GenerationRecord` are in Slice 006 too (comics and future AI depend on them).

## 1. What can be uploaded (v1)

| `media_kind` | Allowed formats (checked by **magic bytes**, not extension) | Max size | Derivatives |
|---|---|---|---|
| `image` | PNG, JPEG, WebP | 25 MB, max 100 megapixels (`Image.MAX_IMAGE_PIXELS = 100_000_000`) | `web.webp` (longest side 1600 px), `thumb.webp` (longest side 400 px) |
| `document` | PDF, plain text (`.txt`), Markdown (`.md`) | 40 MB | none (UI shows an icon) |
| `audio` | — | — | **Reserved. Upload rejected** with `media_kind_not_enabled`. |
| `video` | — | — | **Reserved. Upload rejected** with `media_kind_not_enabled`. |

- **SVG is not accepted** (script-injection risk; not worth the sanitizer). Maps and emblems are uploaded as PNG/WebP.
- Images: EXIF is stripped from derivatives; the original keeps its pixels but GPS tags are removed (`piexif`/Pillow) before it is stored.
- Text documents must decode as UTF-8 (error `document_not_utf8`).

## 2. Storage layout on disk
Root: `MEDIA_ROOT = /srv/hdd/media/studio-malay-online-classes/` (env var; dev uses a Docker volume).
```text
<MEDIA_ROOT>/<project_id>/assets/<asset_id>/original.<ext>
<MEDIA_ROOT>/<project_id>/assets/<asset_id>/web.webp
<MEDIA_ROOT>/<project_id>/assets/<asset_id>/thumb.webp
<MEDIA_ROOT>/<project_id>/exports/<job_id>/<filename>          (temporary, expires)
<MEDIA_ROOT>/<project_id>/imports/<import_session_id>/...       (temporary, expires)
```
Paths are **derived** from ids; the DB stores only `original_ext`. Never build a path from user input.

## 3. `MediaAsset`
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | `ProjectScopedModel`, `SoftDeleteModel`, `RevisionedModel` |
| `media_kind` | `enum(image\|document\|audio\|video)` | Only `image`, `document` accepted in v1. |
| `title` | `str(300)` | Defaults to the file name without extension. |
| `caption` | `text` | |
| `original_filename` | `str(255)` | For display and folder export only. |
| `original_ext` | `str(8)` | `png`, `jpg`, `webp`, `pdf`, `txt`, `md`. |
| `mime_type` | `str(100)` | From magic-byte detection. |
| `file_size_bytes` | `bigint` | |
| `sha256` | `str(64)` | `UniqueConstraint(project, sha256)` among non-deleted rows → uploading the same file again returns the existing asset with `duplicate_of` in the response (HTTP 200). |
| `width`, `height` | `int?` | Images only. |
| `page_count` | `int?` | PDFs only (from `pypdf`). |
| `tags` | `tags` | Suggested presets: `portrait`, `expression`, `outfit`, `establishing`, `day`, `night`, `map`, `emblem`, `storyboard`, `panel-ready`, `concept`, `reference`. |
| `focal_x`, `focal_y` | `float` default 0.5 | 0..1. Main subject point for smart crops. |
| `source_kind` | `enum(own_work\|commissioned\|ai_generated\|photo_own\|licensed\|reference_only)` | **`reference_only` assets can never be placed in exported comics/PDFs** (someone else's art kept for inspiration). Export blocks with a clear list (`reference_only_in_export`). |
| `credit_text` | `str?(300)` | Artist / source credit. |
| `license_note` | `str?(500)` | |
| `art_direction_notes` | `text` | Brief for an illustrator; free text. (Generation details go in `GenerationRecord`.) |
| `approval_status` | `enum(concept\|wip\|approved\|final\|rejected)` | |
| `supersedes` | `fk?(MediaAsset)` SET_NULL | Previous version of this artwork (version chain). |
| `processing_status` | `enum(pending\|ready\|failed)` | |
| `processing_error` | `str?(500)` | |
| `uploaded_by` | `fk?(User)` | |

Computed: `variants` = `{"thumb": url, "web": url, "original": url}` (only those that exist), `usage_count` (attachments + panels + map images + covers).

## 4. Upload and processing flow
1. `POST /api/v1/projects/{p}/media/` multipart (`file`, optional `title`, `tags`, `source_kind`, `attach_to` object; see `docs/13-api.md` §9).
2. API streams the file to a temp path, computes `sha256`, detects type from magic bytes (`filetype` package for images/PDF; UTF-8 check for text), checks size limits, creates the row with `processing_status=pending`, moves the file to its final path, returns **201** within 1 s.
3. Celery task `media_lib.tasks.process_asset(asset_id)` makes derivatives (Pillow, `ImageOps.exif_transpose`, convert to sRGB, WebP quality 82), fills `width/height/page_count`, sets `ready` (or `failed` + error). Retries 2× on unexpected errors.
4. Client polls `GET /media/{id}/` or refreshes the list; thumbnails show a spinner while `pending`.

## 5. Serving (private, ADR-0005)
`GET /api/v1/projects/{p}/media/{id}/file/?variant=thumb|web|original` → Django checks membership, then returns `X-Accel-Redirect: /internal-media/<project_id>/assets/<asset_id>/<file>` plus headers: `Content-Type`, `Cache-Control: private, max-age=3600`, `X-Content-Type-Options: nosniff`, and for documents `Content-Disposition: inline; filename="<original_filename>"` + `Content-Security-Policy: sandbox`. Caddy's `/internal-media/` route is internal-only (not reachable from outside).

## 6. "Replace with new version"
`POST /media/{id}/new-version/` (multipart). Creates a new asset with `supersedes = id`, copies title/tags/caption/credit/regions (regions copied only if the new image has the same aspect ratio within 2%), then **moves** all `AssetAttachment`s, `primary_asset` references, `WorldMap.image_asset`, `EntityLook.reference_asset`, and `ComicPanel.asset` (only unlocked panels) from the old to the new asset. The old asset stays (not trashed) so history is visible in the "Versions" strip.

## 7. `AssetAttachment` (galleries)
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `asset` | `fk(MediaAsset)` CASCADE | |
| `entity` | `fk?(world.WorldEntity)` CASCADE | **Exactly one** of the target FKs is set (conventions §9). |
| `scene` | `fk?(manuscript.Scene)` CASCADE | |
| `chapter` | `fk?(manuscript.Chapter)` CASCADE | |
| `work` | `fk?(manuscript.Work)` CASCADE | |
| `event` | `fk?(timeline.TimelineEvent)` CASCADE | Nullable FK added in Slice 007. |
| `look` | `fk?(world.EntityLook)` CASCADE | |
| `note` | `fk?(knowledge.Note)` CASCADE | `Note` exists since Slice 005, so this FK ships with Slice 006. |
| `is_primary` | bool | At most one primary per target (partial unique constraint per target FK). Setting primary on an entity also sets `WorldEntity.primary_asset`. |
| `sort_order` | `ord` | Within the target's gallery. |
| `context_note` | `str?(300)` | "Act II outfit", "establishing shot". |
| `from_tick`, `to_tick` | `bigint?` | Optional: this image shows the target during this story period (e.g. "Hogwarts, year 1"). Used by the comic visual matcher. |
Partial unique constraints: `(asset, entity)`, `(asset, scene)`, … one per target FK.

## 8. `AssetRegion` (who/what is where in an image)
| Field | Type | Rules |
|---|---|---|
| `asset` | `fk(MediaAsset)` CASCADE | Image only. |
| `entity` | `fk?(world.WorldEntity)` SET_NULL | Who/what is in the box. |
| `label` | `str?(100)` | When no entity ("crowd"). |
| `region_kind` | `enum(face\|figure\|object\|area)` | |
| `x`, `y`, `w`, `h` | `float` | 0..1 of the image; `x + w ≤ 1`, `y + h ≤ 1`. |
| `sort_order` | `ord` | |
Used by: comic crops (keep faces in panel), balloon placement (avoid faces), balloon tails (point at the speaker's `face` box), and gallery search ("images that show Maya").

## 9. `GenerationRecord` (how an AI/tool image was made)
One-to-one with an asset (`asset o2o(MediaAsset) CASCADE`). Filled by hand in v1 (or from a `generation.json` sidecar on upload; see `docs/15-media-and-ai-policy.md` §4).
| Field | Type |
|---|---|
| `tool_name` | `str(100)` (e.g. "ComfyUI", "Midjourney", "Krita") |
| `model_name` | `str?(200)` |
| `prompt`, `negative_prompt` | `text` |
| `seed` | `str?(100)` (text: some tools use big numbers) |
| `params` | `json` dict (steps, cfg, sampler, size, LoRAs …) |
| `reference_assets` | M2M `MediaAsset` (images used as reference) |
| `made_on` | `enum(external_service|second_pc|other)` |
| `notes` | `text` |

## 10. `MediaCollection` and `MediaCollectionItem` (moodboards)
`MediaCollection`: `project`, `title str(200)`, `description text`, `sort_order`, `deleted_at`.
`MediaCollectionItem`: `collection CASCADE`, `asset CASCADE`, `note str?(300)`, `sort_order`. Unique `(collection, asset)`.

## 11. Delete rules
| Action | Effect |
|---|---|
| Trash asset | Hidden from library; galleries show a "trashed image" placeholder; exports skip it with a warning. |
| Purge asset | Deletes files on disk (Celery), attachments, regions, generation record, collection items; `primary_asset`, `cover_asset`, `reference_asset` → NULL; `ComicPanel.asset` → NULL; `WorldMap` with this image is **blocked** (`asset_in_use_by_map`) until the map is changed or purged. |
| Purge target (entity/scene/…) | Its attachments are deleted (CASCADE); the asset itself stays in the library. |
