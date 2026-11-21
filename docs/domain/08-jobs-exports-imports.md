# Domain 08 · Background Jobs, Exports, Manuscript Import & Project Folder

> Read first: `docs/domain/00-conventions.md`, `docs/domain/03-richtext.md`. Product and folder format: `docs/14-offline-project-folder.md`. Decision: ADR-0012.
> Built in: Slice 003 (`BackgroundJob` for search-replace), Slice 011 (everything else).

## 1. `BackgroundJob` (`core`) — one table for all long work
| Field | Type | Rules |
|---|---|---|
| `project` | `fk?(Project)` CASCADE | NULL only for "create new project from folder". |
| `requested_by` | `fk?(User)` | |
| `job_kind` | `enum(search_replace\|export\|manuscript_import\|folder_export\|folder_import_analyze\|folder_import_apply\|entity_merge\|entity_purge_mentions\|continuity_full\|label_recompute\|comic_render)` | |
| `status` | `enum(queued\|running\|succeeded\|failed\|cancelled)` | |
| `progress` | `int` 0–100 | Tasks update it at least every 10%. |
| `params` | `json` dict | Shape per kind (below). |
| `result` | `json` dict | Shape per kind (below). |
| `error_code`, `error_message` | `str?(64)`, `text` | Plain-English message for the owner. |
| `output_filename` | `str?(255)` | For downloadable results. |
| `output_size_bytes` | `bigint?` | |
| `created_at`, `started_at`, `finished_at` | ts | |
| `expires_at` | `ts?` | Output files are deleted after this (default 7 days). |

Rules:
- A Celery task receives only `job_id`, loads the job, sets `running`, does the work, and sets `succeeded`/`failed` in a `finally`-safe way.
- `GET /api/v1/projects/{p}/jobs/{id}/` returns the job; `GET .../jobs/{id}/download/` streams the output via `X-Accel-Redirect` (same as media).
- Max 2 running jobs per project; extra ones stay `queued`. Worker concurrency stays 2 (RAM budget).

## 2. Exports (`portability/exporters/`)
| `params.export_kind` | Library | Output |
|---|---|---|
| `work_docx` | `python-docx` | Standard manuscript format (Shunn-style): 12 pt serif, double spacing, 1" margins, header "Surname / TITLE / page", chapter starts on new page, scene breaks as centered `#`. Devanagari runs use Noto Serif Devanagari. |
| `work_epub` | `ebooklib` | EPUB 3 with cover, nav TOC, front/back matter, footnotes as endnotes, `lang` attributes, embedded Noto fonts (subset not required in v1). Must pass `epubcheck` in the gate. |
| `work_pdf` | `WeasyPrint` | Reading PDF (book layout: 6×9 in, serif, running heads) **or** manuscript PDF (`params.layout = "book" \| "manuscript"`). Devanagari shaped by Pango/HarfBuzz. |
| `work_markdown` | in-house | One `.md` per chapter in a ZIP, using `03-richtext.md` §4. |
| `bible_pdf`, `bible_markdown` | WeasyPrint / in-house | Story Bible: entities grouped by type, with primary images (thumb size) and relationships. `params.entity_type_keys` filters. |
| `timeline_csv` | csv | Events with labels, ticks, locations, participants. |
| `hardcopy_pack` | all of the above | ZIP of: every work as PDF (book layout), Bible PDF, timeline CSV, glossary — "print this in case the server dies". |
| `folder_export` | see §4 | The Project Folder ZIP. |

`params` common shape: `{"export_kind": "...", "work_id": "uuid?", "include": {"front_matter": true, "back_matter": true, "author_notes": false, "trashed": false}, "scene_status_min": "idea"}`. Author notes and trashed items are **never** included unless explicitly set (author notes only in `folder_export`).

## 3. Manuscript import (DOCX / Markdown / TXT into a Work)
`ImportSession` (`portability`):
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `import_kind` | `enum(manuscript_file\|project_folder\|new_project_from_folder)` | |
| `job` | `fk?(BackgroundJob)` | Current job. |
| `upload_path` | `str(500)` | Under `<MEDIA_ROOT>/<project>/imports/<id>/`. |
| `status` | `enum(analyzing\|ready_for_review\|applying\|applied\|discarded\|failed)` | |
| `options` | `json` dict | Manuscript: `{"target_work_id": uuid|null, "new_work_title": str|null, "chapter_rule": "heading1|heading2|regex", "chapter_regex": str|null, "scene_break_markers": ["***", "* * *", "#"]}` |
| `preview` | `json` dict | What will be created/changed (shape in §3.1/§4.3). |
| `decisions` | `json` dict | The owner's choices per conflict (folder import). |
| `created_by`, `created_at`, `expires_at` | | |

### 3.1 Manuscript import steps
1. Upload → `analyze` job converts DOCX (`python-docx`: paragraphs, bold/italic/underline, headings) or Markdown (`03-richtext.md` §4) to a list of rich-text blocks.
2. Split into chapters by the `chapter_rule`, then into scenes by `scene_break_markers` (a paragraph that consists only of a marker).
3. `preview = {"chapters": [{"title", "scenes": [{"title", "word_count", "first_words"}]}], "warnings": [...]}`; status `ready_for_review`.
4. Owner adjusts (rename, merge chapters) in the UI and confirms → `apply` job creates Chapters/Scenes (status `first_draft`) in the target work, `before_import` snapshot not needed (new scenes).

## 4. Project Folder export / import (two-way)
Format and rules for humans: `docs/14-offline-project-folder.md`. Implementation summary:

### 4.1 Export
`folder_export` job writes the folder tree to a temp dir and zips it. Every exported record file carries `id` and `revision` in its front matter, and `.studio/base/<id>.json` keeps `{"revision": n, "sha256": <hash of the exported file bytes>}` so a later import can tell what changed offline.

Export output is split into volumes: `text.zip` (all text, YAML, JSON, `.studio/`, small files) plus `media-01.zip`, `media-02.zip`, … (media originals, ≤ 1 GB each). Unzipping all volumes into the same folder gives the complete Project Folder.

### 4.2 Import analyze (`folder_import_analyze`)
Upload happens file by file, never as one ZIP (Cloudflare's 100 MB request limit; `docs/13-api.md` §9). The browser sends a manifest of all files with SHA-256 hashes, the server answers which paths it needs, and the browser uploads only those. Then:
Treat every uploaded file as **untrusted input**:
- Reject absolute paths, `..`, backslashes, NUL bytes, names longer than 255 bytes, and paths outside the allowed top-level folders (`docs/14-offline-project-folder.md` §3). Max 20,000 manifest entries. Re-hash every received file on the server and reject any mismatch with the manifest.
- Parse YAML only with `yaml.safe_load`; Markdown with the richtext converter; images re-validated exactly like uploads.
- For every file: if its `sha256` equals the base hash → **unchanged** (skip). Else compare the file's `revision` with the server's current `revision`:
  - equal → **offline change, clean** (can apply);
  - server is newer → **conflict** (both changed);
  - no `id` → **new item** created offline;
  - id unknown to the server → **unknown id** (treated as new, warning);
  - a server item missing from the folder → **deleted offline?** (never auto-applied; listed for review).

### 4.3 Preview shape
```json
{"summary": {"unchanged": 812, "clean_changes": 14, "conflicts": 2, "new": 3, "missing": 1, "warnings": 4},
 "items": [{"kind": "scene", "id": "…", "path": "works/…/scene-03.md", "change": "clean|conflict|new|missing|unknown_id",
            "server_revision": 12, "file_revision": 11, "diff": "<unified diff of plain text, max 200 lines>"}]}
```

### 4.4 Apply (`folder_import_apply`)
For each item, the owner's decision is one of `apply`, `skip`, `keep_both` (conflicts only: the offline version is saved as a **snapshot** labelled "Offline version (import <date>)" and as a new note for non-scene items; the server version stays current). Rules:
- Scenes: apply = content save with a `before_import` snapshot first.
- Entities/events/notes: apply = normal service update with `revision` check (so a race still gives a conflict, never a silent overwrite).
- `missing` items are **never deleted** by import; the owner can trash them from the review screen.
- Media files new in the folder → new `MediaAsset` (dedupe by sha256).
- Everything in one job; each item is its own transaction so one bad file does not block the rest; the result lists per-item outcome.

### 4.5 New project from folder
Same analyzer with all items treated as `new`, ids **preserved** when free (so links keep working), regenerated when they collide with another project's ids (then all references are rewritten in the import).
