# 14 · Offline Project Folder (Two-Way Copy on the Other PC) & Hardcopies

> Decision: ADR-0012. Implementation tables: `docs/domain/08-jobs-exports-imports.md` §3–§4. API: `docs/13-api.md` §7.7, §9. Built in Slice 011.
> **Status of the folder layout (§3): DRAFT v0.** The owner will confirm or change names at the Slice 011 kickoff. The merge and safety rules (§4–§7) are final.

## 1. Why
- The website (`studio.malayonlineclasses.in`) is the **primary source of truth**.
- The owner also keeps every universe as a normal **folder of text and images on another PC**, to browse, read, and sometimes edit offline, and as a copy in case this server is lost.
- Changes go both ways: **export** (server → folder) and **import** (folder → server). Import never silently overwrites anything.
- **Hardcopies:** a "hardcopy pack" export (PDFs of every work + Story Bible + timeline) for printing.

## 2. What the owner does
1. **Export:** Universe → Backup → "Export Project Folder". Download `text.zip` (+ `media-01.zip` … if images are included). Unzip all of them into one folder on the other PC, e.g. `D:\Stories\aryavarta\`.
2. **Work offline** (optional): open `.md` files in any text editor (VS Code, Obsidian, Notepad++), edit prose or notes, add new images to `media/inbox/`, add new scene files.
3. **Import:** Universe → Backup → "Import changes from folder" → choose the folder. The browser finds which files changed (it does not upload the rest), uploads only those, and shows a **review screen**: unchanged, clean changes, conflicts, new items, missing items, warnings.
4. Choose per item: apply / skip / keep both. Confirm. A report shows what happened.
5. Export again afterwards so the folder's hidden base matches the server.

## 3. Folder layout (DRAFT v0)
```text
aryavarta/                                   ← one universe
├── README.md                                ← generated: what this folder is, how to import
├── studio-project.json                      ← manifest: format_version, project id/slug/title, exported_at, app version
├── works/
│   └── 01-the-brass-compass/                ← <2-digit order>-<slug>
│       ├── work.md                          ← front matter: id, revision, kind, title, status…; body: blurb
│       ├── front-matter/01-dedication.md
│       ├── part-01-the-valley/              ← only when Parts are used
│       │   └── chapter-01-the-observatory/
│       │       ├── chapter.md               ← front matter: id, revision, kind, title; body: synopsis
│       │       ├── 01-arrival.md            ← a scene: front matter + prose (Markdown, docs/domain/03-richtext.md §4)
│       │       └── 02-the-telescope.md
│       ├── chapter-05-…/                    ← chapters without a part
│       └── back-matter/01-appendix-a.md
├── bible/
│   ├── characters/maya-rao.md               ← front matter: id, revision, typed fields; body: description
│   ├── locations/devgarh.md                 ← flat files; tree is in front matter (`parent: <id>`)
│   ├── items/ factions/ lore/ species/ cultures/ languages/ religions/ magic-systems/ titles/
│   ├── custom/<type-key>/<slug>.md
│   ├── entity-types.yaml                    ← custom types and field schemas
│   ├── relationships.yaml
│   ├── routes.yaml
│   ├── looks.yaml
│   └── glossary.yaml
├── timeline/
│   ├── calendars.yaml
│   ├── events.yaml                          ← all events with time_input, participants, items, plotlines
│   └── facts.yaml
├── knowledge/
│   ├── secrets.yaml  threads.yaml
│   └── notes/<slug>.md
├── maps/maps.yaml                           ← pins/areas reference media files by id
├── media/
│   ├── media.yaml                           ← per asset: id, file, title, tags, focal point, credit, regions, attachments
│   ├── images/<asset-id>--<slug>.<ext>      ← originals
│   ├── documents/<asset-id>--<slug>.pdf
│   └── inbox/                               ← drop NEW images here offline; import creates assets
├── comics/                                  ← (when the comic module is on) scripts as YAML; pages as YAML
├── hardcopy/                                ← only when "include print PDFs" is ticked
│   ├── the-brass-compass.pdf  story-bible.pdf  timeline.csv
└── .studio/                                 ← machine data: DO NOT EDIT
    ├── base.json                            ← per file: {path, id, revision, sha256} at export time
    └── json/<scene-id>.json                 ← exact TipTap JSON of each scene at export (lossless fallback)
```
Rules for the layout:
- **Ids in front matter are the truth; paths are only for humans.** Renaming or moving a file does not break anything; the importer matches by `id`.
- Slugs: lowercase, `a-z0-9-`, max 60 chars; Devanagari titles are transliterated to ASCII for the file name (title stays Devanagari inside the file). Collisions get `-2`, `-3`.
- Front matter is YAML between `---` lines. Example scene:
  ```markdown
  ---
  id: 7b0c5e9e-0d1f-4c55-9a51-3a0e0f6e2a11
  type: scene
  revision: 12
  title: Arrival
  status: first_draft
  pov: 3f2a…            # character id (name shown in comment by exporter)  # Maya Rao
  location: 9c1d…       # Devgarh > Old Observatory
  is_flashback: false
  synopsis: Maya reaches the observatory at dusk.
  ---
  The dome was colder than she remembered. [Aarav](studio://entity/5e7…) was already there.

  [“You’re late,”]{.dialogue speaker=5e7…} he said.
  ```
- New scene created offline: a `.md` file with front matter **without** `id` (or `id: new`) and `chapter: <chapter id>` (or placed inside a chapter folder — then the folder's `chapter.md` id is used).

## 4. How import decides (final rules)
| Situation | Result |
|---|---|
| File hash = base hash | Unchanged. Not uploaded at all. |
| File changed, server revision = file revision | **Clean change.** Default decision: apply. |
| File changed, server revision > file revision | **Conflict** (changed in both places). Default decision: keep both (server stays current; offline text saved as a snapshot/note). Never auto-overwrite. |
| File without id | **New item.** Default: apply (create). |
| Id not on server | **Unknown id.** Treated as new, with a warning. |
| Server item has no file | **Missing.** Never deleted by import; listed so the owner can trash it by hand. |
| File unreadable / invalid | **Warning**, item skipped; everything else continues. |
Scene prose: if the Markdown is unchanged but front matter changed, only metadata is applied. If prose changed, Markdown is converted to TipTap JSON (`docs/domain/03-richtext.md` §4) and saved with a `before_import` snapshot first.

## 5. Browser-side folder reading (why no single ZIP upload)
Cloudflare Tunnel accepts at most 100 MB per request, and a universe with images is larger. So:
1. The owner picks the folder in the browser (`<input type="file" webkitdirectory>`).
2. The page reads `.studio/base.json` and hashes every file with Web Crypto (SHA-256) in a Web Worker (progress bar).
3. It sends the manifest `{path, sha256, size}[]`; the server replies with `needed_paths`.
4. It uploads only those files, in batches ≤ 50 MB.
5. The server re-hashes everything and runs the analyzer.

## 6. Safety (the other PC may be the untrusted "first PC", `home-cloud` D16)
- The folder holds **no passwords, tokens or server secrets**. Export and import happen through the normal logged-in browser.
- The server treats every uploaded file as hostile: strict path rules, size limits, YAML `safe_load`, Markdown parsed into the fixed schema (no HTML except `<u>`), images fully re-validated, Markdown links limited to `http(s)` and `studio://entity/`.
- Import changes go through the same services, permission checks and revision checks as normal edits.
- **Owner's choice, recorded in ADR-0012:** keeping manuscript copies on the first PC goes against `home-cloud` D16 ("never a backup target"). The owner accepts this for creative files only. The server's own backups (pgBackRest + restic + USB) remain the real disaster recovery; the Project Folder is an extra, human-readable copy.

## 7. Hardcopy pack
Export kind `hardcopy_pack` (domain 08 §2): book-layout PDF of every work, Story Bible PDF (with images), timeline CSV, glossary. Can also be included in the folder export (`hardcopy/`). Printing is up to the owner.

## 8. Reserved: desktop sync tool (do not build yet)
A small command-line tool (`studio-sync pull|push`) using a revocable, project-scoped personal token could sync without the browser. **Only on a trusted PC** (not the D16 first PC). Build only after the owner asks; it needs personal API tokens (`docs/domain/01-accounts-projects.md` §6).
