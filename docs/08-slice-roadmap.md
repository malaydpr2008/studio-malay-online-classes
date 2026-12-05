# 08 · Vertical Slice Roadmap

Each slice is one Spec Kit feature: `/slice-kickoff NNN` (`specify → clarify → plan → checklist → tasks → analyze`, owner approval, then `implement`) and `/slice-wrapup`. Every PR passes `just gate` in GitHub's `gate (just gate)` check (GitHub-hosted runners, `home-cloud` D21); GitHub runs it again on the `main` push and the server's `hc-gate` reads that run before anything goes live (before 2026-12-03: the first PC's `dev-pc` and a throwaway `ci-base` VM, `home-cloud` D20).

**How to use a brief:** `bash scripts/slice-brief.sh NNN` prints the row and the brief below. **Read first** = the complete context pack: read those files/sections (plus `docs/guides/00-start-here.md`, `01-glossary.md` and your layer's playbook) and nothing else. The spec's "Source documents" section must list them.

**Order:** novel first (000–013), then comics (014–016). Film (017–019), AI node (020) and video (021) are deferred.

Status: ⬜ not started · ⏸ deferred · ⛔ blocked · 🟨 spec · 🟦 in progress · ✅ done

| # | Slice | Depends on | Status |
|---|---|---|---|
| 000 | Foundation & Local CI Gate ([validation](../specs/000-foundation/validation.md)) | — | ✅ |
| 001 | Accounts, Auth & Universe Workspace (+ core building blocks) | 000 | ✅ |
| 002 | Works & Manuscript Structure (Binder, Outliner, Corkboard, Plotlines, Structure) | 001 | ⬜ |
| 003 | Scene Editor, Autosave & Offline Buffer, Snapshots, Drafts, Search & Replace | 002 | ⬜ |
| 004 | Story Bible I — Entity Core, Custom Types, Mentions, Relationships | 003 | ⬜ |
| 005 | Story Bible II — Worldbuilding Depth, Looks, Arcs, Glossary, Notes Inbox | 004 | ⬜ |
| 006 | Media Library & Galleries (images + documents) | 005 | ⬜ |
| 007 | Timeline I — Calendars, Events, Scene Sync, Lifecycle, Swimlanes | 006 | ⬜ |
| 008 | Continuity Engine & Inspector (rules 1–6) | 007 | ⬜ |
| 009 | World State, Facts Over Time, Scene Context & Maps | 006, 008 | ⬜ |
| 010 | Knowledge (Secrets, Rule 7) & Story Threads | 009 | ⬜ |
| 011 | Exports, Manuscript Import, Offline Project Folder & Hardcopy Pack | 006, 010 | ⬜ |
| 012 | Production Ops & Launch on `home-cloud` | 001 *(can go live right after 003)* | ⬜ |
| 013 | Collaboration, Roles & Review Comments | 011, 012 | ⬜ |
| 014 | Comic I — Adaptation Script & Visual Matching | 011 | ⬜ |
| 015 | Comic II — Auto Layout, Lettering & Canvas Editor | 014 | ⬜ |
| 016 | Comic III — Comic Exports & Webtoon | 015 | ⬜ |
| 017 | Film I — Screenplay, Series Structure & Adapter | 016 | ⏸ deferred |
| 018 | Film II — Breakdown, Look/State Continuity, Stripboard | 017 | ⏸ deferred |
| 019 | Film III — Storyboard, Animatic & Prompt Package | 018 | ⏸ deferred |
| 020 | AI Node on a Second PC | 015, owner approval, a capable second PC | ⏸ deferred |
| 021 | Video & Audio Media | static IP + site served without Cloudflare | ⛔ blocked |

---

### 000 · Foundation & Local CI Gate
- **Goal:** A working monorepo skeleton, dev VM workflow, and `just gate` as the PR check on `dev-pc` and the go-live check in `hc-gate`, before any feature code.
- **Scope:** Monorepo (`apps/web`, `apps/api`, `packages/api-client`, `infra/docker`, `scripts`) mirroring `malay-online-classes` (pnpm, uv, `openapi-typescript` + `openapi-fetch`); Django 5.2 + DRF + `drf-spectacular` + Celery/Redis skeleton with `core` app, `/api/v1/health/`, first migration enabling `pg_trgm` + `unaccent`; Next.js 16 skeleton with tokens (Light/Sepia/Dark) + AA contrast unit test + `/healthz`; client codegen (`just schema`, `just gen-client`); `compose.dev.yml`, `compose.ci.yml`, `Caddyfile.dev/prod`; pinned gate toolbox; `justfile` with fixed recipe names (`api-test`, `api-lint`, `migrations-check`, `schema`, `gen-client`, `web-test`, `web-e2e`, `seed-golden`, `gate`); `scripts/gate/{gate.sh,steps.sh}`; `home-cloud` support for this repo in `hc-gate` (shared lock) and dev VM (S22).
- **Out:** Auth, any domain model.
- **Read first:** `.specify/memory/constitution.md`; `docs/01-architecture.md`; `docs/09-ops.md`; `docs/adr/0001`, `0002`, `0003`; `docs/domain/00-conventions.md` §1–§2, §11; `docs/guides/02-backend-playbook.md` §1, §6; `docs/guides/03-frontend-playbook.md` §1–§2, §10; `/home/malay-dixit/AI_Lab/home-cloud/docs/07-coordination.md`.
- **Agents:** `ops-gate-engineer` (lead), `backend-engineer`, `frontend-engineer`; audit `qa-security-reviewer`.
- **Acceptance:** `just gate` passes in a clean `ci-base` VM and on `dev-pc`, refuses a deliberately failing test in both, logs results, 0 billed minutes; `/api/v1/health/` and `/healthz` respond in the dev stack.

### 001 · Accounts, Auth & Universe Workspace
- **Goal:** The owner signs in securely and creates, opens, edits, archives and trashes universes; all shared backend building blocks exist.
- **Scope:** `core` building blocks (base models, `exactly_one`, ordering, revision helper, error handler + codes, `ProjectScopedViewSet`, role permissions table, cursor pagination, `BackgroundJob` model stub, factories, `api_client_for` fixtures, golden builder skeleton); custom `User`; allauth headless (email+password, Google OAuth, TOTP), `ALLOW_SIGNUPS=false`; `Project` + `ProjectMember`; `create_project` service; `/projects/by-slug/`; Trash endpoints (generic, kinds registered per slice); Universes dashboard; `/me` (theme, timezone, editor prefs); settings shell; shared UI primitives setup (shadcn/ui on Radix, tokens `--on-accent` + `--scrim`, `ui-classes` guard test; ADR-0014) and the primitives these screens need.
- **Out:** Works/scenes (002), invites (013).
- **Read first:** `docs/domain/00-conventions.md` (all); `docs/domain/01-accounts-projects.md`; `docs/domain/03-richtext.md` §1–§2; `docs/domain/08-jobs-exports-imports.md` §1; `docs/13-api.md` §1–§6, §7.1; `docs/07-ui-and-information-architecture.md` §2 (rows for slice 001), §3, §5, §7–§8; `docs/guides/04-testing-and-golden-universe.md` §1–§2; `docs/adr/0014-shadcn-ui-primitives.md`; `docs/guides/03-frontend-playbook.md` §2.1.
- **Agents:** `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`.
- **Acceptance:** Anonymous requests get 401 on every project API; owner signs in (incl. TOTP), creates universe "Aryavarta", sees it on the dashboard, archives and restores it; a second user gets **404** on it; the error shape and a revision conflict are proven by API tests; permission table tests run for every role.

### 002 · Works & Manuscript Structure
- **Goal:** Plan a whole universe's works: series, novels, novellas, short stories, anthologies, with parts, chapters, scenes, front/back matter, and synced Binder / Outliner / Corkboard views.
- **Scope:** `Series`, `Work`, `AnthologyEntry`, `Part`, `Chapter`, `Scene` (metadata + craft fields; no editor yet), `MatterPage` (metadata only; its content is edited with the scene editor from 003), `SceneBeat`, `Plotline`, `ScenePlotline`, `StructureBeat` + templates; `reading_order()`; `binder/move`; split/merge/duplicate (metadata level; content split arrives in 003 — split endpoint ships in 003); trash/restore for these kinds; Works manager, Binder, Outliner (filters, plotline matrix, pacing graph, structure guide), Corkboard; `create_project` step 4 (Book 1 → Ch 1 → Sc 1); golden builder §3.1.
- **Out:** Scene prose editor, snapshots (003); `pov_character` / `primary_location` FKs and their pickers (004).
- **Read first:** `docs/02-novel-writing-and-outliner.md` §1–§3; `docs/domain/02-manuscript.md` §1–§9, §12–§13, §16 (duplicate only), §18; `docs/13-api.md` §7.2 (rows not marked 003), §8; `docs/07-ui-and-information-architecture.md` §2–§3, §7–§8; `docs/guides/04-testing-and-golden-universe.md` §3.1.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `ux-architect`.
- **Acceptance:** Golden works/parts/chapters/scenes load via the builder; author drags a scene between chapters and parts (Binder and Corkboard) with correct reading order; a short story holds scenes without chapters while a novel refuses (`chapter_required`); anthology lists the short story; outliner filters by status; structure template "Save the Cat" applied shows 15 beats; trash/restore keeps all data (pytest + Playwright).

### 003 · Scene Editor, Autosave & Offline Buffer, Snapshots, Drafts, Search & Replace
- **Goal:** Professional drafting in English and Hindi with no lost words.
- **Scope:** Rich-text validation, plain text, word counter, Markdown converter (needed later but built and round-trip tested here); scene content endpoints; TipTap editor with the full schema (mentions render as plain text until 004), focus mode, themes, fonts; autosave + IndexedDB offline buffer + 409 conflict dialog; split/merge content; snapshots (manual + automatic + retention task) with diff/restore; drafts freeze/compare; `WritingSessionLog` + goals; search & replace (job); command palette; matter page editor uses the same editor.
- **Out:** Mentions linking to entities (004), timeline tab (007), context tab (009).
- **Read first:** `docs/02-novel-writing-and-outliner.md` §4–§5; `docs/domain/03-richtext.md` (all); `docs/domain/02-manuscript.md` §7 (content saves), §10–§11, §16–§17; `docs/domain/08-jobs-exports-imports.md` §1; `docs/13-api.md` §7.2 (content, split/merge, snapshots, drafts, search, replace, writing-log), §4; `docs/guides/03-frontend-playbook.md` §5–§6; `docs/guides/04-testing-and-golden-universe.md` §3.6.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `story-domain-expert`.
- **Acceptance:** English and Hindi prose autosave (p95 < 300 ms API), survive reload and a simulated offline period (buffer restored), two-tab edit gives the conflict dialog with no loss; word count golden tests (incl. S9 = 17) pass; snapshot diff/restore and draft compare work; replace across 3 scenes snapshots each first; Markdown round-trip golden test passes.

### 004 · Story Bible I — Entity Core, Custom Types, Mentions, Relationships
- **Goal:** A text-first, wiki-linked codex for characters, places, items, factions, lore and custom kinds, wired into scenes.
- **Scope:** `EntityType` (+ seeding + hidden-until-shipped kinds), `WorldEntity`, `Character`, `Location` (+ tree selectors, move), `LocationRoute`, `Item`, `Faction`, `LoreEntry`, custom entities + field schema validation; migration adding `Scene.pov_character` and `Scene.primary_location`; `RelationType` seeds, `EntityRelationship` (tick bounds only; event bounds in 007), family tree; `SceneEntityLink` rules; mentions in editor and descriptions; `MentionIndex` + backlinks; merge (job) and purge-mentions (job); Bible hub, entity pages (Profile, Appearances, Backlinks, Relationships), relationship graph; scene inspector "Cast & Tags"; POV/location pickers in outliner/editor; golden builder §3.2 (core parts).
- **Out:** Species/culture/language/religion/magic/titles, looks, arcs, notes (005); galleries (006).
- **Read first:** `docs/04-story-bible-and-galleries.md` §1–§4; `docs/12-universe-and-world.md` §3; `docs/domain/04-world.md` §1–§9, §12, §15–§16; `docs/domain/02-manuscript.md` §14–§15; `docs/domain/03-richtext.md` §5; `docs/13-api.md` §7.3 (rows for 004); `docs/adr/0009-world-entity-base-and-custom-types.md`; `docs/guides/04-testing-and-golden-universe.md` §3.2.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `ux-architect`.
- **Acceptance:** Golden Bible builds; nested locations with routes; `@Maya` in S2 links her as mentioned, then marked present; renaming Maya updates mention display everywhere; merging "Maya" duplicate into Maya Rao moves links and mentions; custom type "Spell" with a select field validates; tree cycle rejected; family tree shows Old Bansi → Meera.

### 005 · Story Bible II — Worldbuilding Depth, Looks, Arcs, Glossary, Notes Inbox
- **Goal:** The depth big fantasy worlds need, plus a place for loose ideas.
- **Scope:** `Species`, `Culture`, `Language`, `Religion`, `MagicSystem`, `Title` (+ Character species/culture FKs, Location dominant culture); `GlossaryTerm`; `EntityLook` (+ `Character.default_look` FK); `CharacterArc`, `ArcBeat`; `Note` (+ mentions/backlinks, inbox); UI for all; golden builder §3.2 (Slice 005 parts).
- **Out:** Images on looks/notes (006), lifecycle (007).
- **Read first:** `docs/04-story-bible-and-galleries.md` §3; `docs/12-universe-and-world.md` §3, §9; `docs/domain/04-world.md` §10–§11, §13–§14; `docs/domain/07-knowledge.md` §1; `docs/13-api.md` §7.3 (rows for 005), §7.6 (notes).
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`.
- **Acceptance:** Author creates a culture with a language and 3 glossary terms, a magic system with rules, two looks for Maya, an arc for Maya in Book 1 with beats linked to scenes, and a note in the Inbox that mentions Devgarh (shows in Devgarh's backlinks).

### 006 · Media Library & Galleries (images + documents)
- **Goal:** Upload once, reuse everywhere, privately.
- **Scope:** `MediaAsset` (images + documents only), processing task, private serving (Caddy `X-Accel-Redirect`, with `ops-gate-engineer`), duplicates by sha256, new-version flow, `AssetAttachment` (all targets), `AssetRegion` editor, `GenerationRecord` (+ `generation.json` sidecar on upload), `MediaCollection`; primary images (entity avatars, work/universe covers, look references); storage meter; galleries on entity/scene/chapter/work/look/note pages; Corkboard/Binder thumbnails; golden §3.7.
- **Out:** Audio/video/SVG (rejected with codes), map images use (009), comic use (014).
- **Read first:** `docs/15-media-and-ai-policy.md`; `docs/domain/05-media.md` (all); `docs/04-story-bible-and-galleries.md` §5; `docs/13-api.md` §7.4, §9; `docs/adr/0005`, `docs/adr/0011-media-scope-no-video-ai-off-server.md`; `docs/09-ops.md` §2, §5.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` + `ops-gate-engineer` → `frontend-engineer`; audit `qa-security-reviewer`.
- **Acceptance:** PNG/JPEG/WebP upload makes thumbnails asynchronously; a video/SVG upload is refused with the right code; unauthenticated or non-member file requests fail; same image attached to Maya and S2 with no duplicate file; re-uploading the same file returns the existing asset; "new version" moves attachments; face region saved; PDF opens inline sandboxed.

### 007 · Timeline I — Calendars, Events, Scene Sync, Lifecycle, Swimlanes
- **Goal:** Place the story in time effortlessly, from scenes or directly.
- **Scope:** `TimelineConfig`, `Calendar` (story days, gregorian, custom with eras), `time_math`, `parse-time`/`format-ticks`, relative resolution with cycle detection, `TimelineEvent` (kinds, nesting, periods, memories), participants/items/entities/plotlines, scene sync and managed rows, "turn into scene", lifecycle endpoints, event bounds on relationships, `LoreEntry.period_event`, `AssetAttachment.event`; journey and location history tabs; swimlanes (by character/location/plotline, zoom, drag, time windows) + list view; scene inspector Timeline tab; `create_project` step 3; golden §3.3–§3.4.
- **Out:** Conflict detection (008), world state/facts/playhead/maps (009).
- **Read first:** `docs/05-timeline-and-continuity-engine.md` §1–§4; `docs/domain/06-timeline.md` §1–§8, §10, §13; `docs/domain/04-world.md` §12 (event bounds); `docs/13-api.md` §7.5 (rows up to lifecycle); `docs/adr/0004`, `docs/adr/0010-timeline-single-source-of-truth-and-world-state.md`; `docs/guides/04-testing-and-golden-universe.md` §3.3–§3.4.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `story-domain-expert`.
- **Acceptance:** All golden events created through the API with the exact ticks in the table; calendar formula tests (story days, gregorian, custom era); relative cycle rejected; syncing 5 scenes takes < 1 minute in E2E; changing S2's cast updates its event participants; swimlanes switch views and drag reschedules dependents; Maya's journey lists events in order.

### 008 · Continuity Engine & Inspector (rules 1–6)
- **Goal:** Automatic, deterministic, low-noise contradiction detection.
- **Scope:** `continuity.py` rules 1–6, `min_travel`, sort key, fingerprints and lifecycle, incremental triggers, full-run job, `ContinuityConflict`, summary/list/dismiss/reopen/quick-fix endpoints, top-bar badge, scene banner, inspector page, conflict glow on swimlanes and outliner; scale seed + budgets.
- **Read first:** `docs/05-timeline-and-continuity-engine.md` §6–§7; `docs/domain/06-timeline.md` §11–§12 (and §2, §8 for precision and lifecycle); `docs/13-api.md` §7.5 (continuity rows); `docs/guides/04-testing-and-golden-universe.md` §4.1, §5.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `story-domain-expert`.
- **Acceptance:** Golden universe produces **exactly** the 6 conflicts of §4.1 and none of the safeguard cases; dismissal survives re-runs; the fix-and-resolve E2E passes; scale budgets met.

### 009 · World State, Facts Over Time, Scene Context & Maps
- **Goal:** The timeline becomes the writer's guide: where everyone is, what they wear, carry and are, at any moment.
- **Scope:** `EntityFact` (+ event-anchored sync), `world_state`, `/world-state/`, `/scenes/{id}/context/` with "changes since previous POV scene", Context tab in the editor, timeline playhead drawer, facts tab on entity pages; `WorldMap`, `MapPin`, `MapArea`, positions and journeys, map page with time slider, `MatterPage.map`; golden §3.8.
- **Read first:** `docs/12-universe-and-world.md` §4–§5, §8; `docs/domain/06-timeline.md` §9; `docs/domain/04-world.md` §17; `docs/07-ui-and-information-architecture.md` §4.1, §4.4; `docs/13-api.md` §7.3 (maps), §7.5 (facts, world-state); `docs/guides/04-testing-and-golden-universe.md` §4.2.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `ux-architect`.
- **Acceptance:** Every row of golden §4.2 passes as an API test; the S5 Context tab shows the expected card and changes; dragging the map slider to tick 3420 shows Maya on Devgarh.

### 010 · Knowledge (Secrets, Rule 7) & Story Threads
- **Goal:** Track who knows what and every promise made to the reader.
- **Scope:** `Secret`, `SecretSubject`, `KnowledgeEvent` (incl. `tells` auto-learn), `ReaderReveal`, knowledge in world state, knowledge matrix, secrets report (dramatic irony), continuity rule 7; `StoryThread`, `ThreadAnchor`, thread report; Knowledge page; Threads tab in editor; readers never see secrets; golden §3.5.
- **Read first:** `docs/12-universe-and-world.md` §6–§7; `docs/domain/07-knowledge.md` §2–§7; `docs/domain/06-timeline.md` §9.2 (knowledge row), §11 (rule 7); `docs/13-api.md` §6 (secrets row), §7.6.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `story-domain-expert`.
- **Acceptance:** Golden totals become 4 errors · 2 warnings · 1 info; the knowledge matrix at tick 5000 shows Aarav "doesn't know" and at 5300 "knows"; the thread report lists "The locked drawer"; a reader member gets 404 on secrets.

### 011 · Exports, Manuscript Import, Offline Project Folder & Hardcopy Pack
- **Goal:** Get everything out (publisher formats, print pack, offline folder) and back in (DOCX/MD manuscripts, offline edits) safely.
- **Scope:** Exporters (DOCX, EPUB + epubcheck in gate, PDF book/manuscript, Markdown, Bible PDF/MD, timeline CSV, hardcopy pack); manuscript import with preview; Project Folder export (volumes) and import (browser folder picker, hashing worker, needed-paths upload, analyzer, review screen, apply, report); new universe from folder; Backup page; confirm folder layout DRAFT v0 with the owner at kickoff.
- **Read first:** `docs/14-offline-project-folder.md` (all); `docs/domain/08-jobs-exports-imports.md` (all); `docs/domain/03-richtext.md` §4, §6; `docs/13-api.md` §7.7, §9; `docs/07-ui-and-information-architecture.md` §4.5; `docs/adr/0012-offline-project-folder.md`.
- **Agents:** `story-domain-expert` → `ops-gate-engineer` (WeasyPrint/fonts/epubcheck in images) + `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer` (import = hostile input).
- **Acceptance:** Golden Work 1 + Hindi S9 export to valid DOCX, EPUB (epubcheck clean) and PDF with shaped Devanagari; a DOCX with 3 chapters imports as 3 chapters with correct scene splits; folder export → edit one scene and one character offline → import shows 2 clean changes and applies them; editing the same scene on the server first produces a conflict resolved by "keep both" with no loss; a crafted folder with `../` paths is rejected; folder export → new universe import reproduces counts and the golden continuity results.

### 012 · Production Ops & Launch on `home-cloud`
- **Goal:** Live privately at `https://studio.malayonlineclasses.in` without affecting `malayonlineclasses.in`.
- **Scope:** `compose.prod.yml` (`studio-prod`), `.env.prod.example`, `Caddyfile.prod`, `scripts/prod/{smoke.sh,restore-check.sh}`; `home-cloud` coordination: `studio_db`/`studio_user`, backups (pgBackRest, `pg_dump`, restic incl. media), media virtiofs mount, `edge.json` ingress on tunnel `moc-prod`, deploy/rollback commands, `hc-watch`, restore drill, RAM measurement (≤ 1.5 GiB). Can run any time after 003 so the owner writes live early.
- **Read first:** `docs/09-ops.md`; `docs/01-architecture.md` §2, §5; `docs/adr/0002`, `0003`, `0007`, `0011`; `/home/malay-dixit/AI_Lab/home-cloud/docs/07-coordination.md`.
- **Agents:** `ops-gate-engineer` (lead); audit `qa-security-reviewer`.
- **Acceptance:** HTTPS with strict CSP and login gate; Google OAuth + 2FA work; `malayonlineclasses.in` unaffected across deploy and reboot; restore drill proves no data loss; steady-state RAM ≤ 1.5 GiB measured.

### 013 · Collaboration, Roles & Review Comments
- **Goal:** Invite editors, illustrators and beta readers to one universe with exact permissions, and let them comment.
- **Scope:** Invitations via Brevo SMTP (time-limited tokens), member management, role enforcement per `docs/13-api.md` §6 (already coded; add invite flows and UI hiding), `authorComment` mark + comment threads on scenes and gallery items, audit trail of collaborator changes.
- **Read first:** `docs/13-api.md` §6; `docs/domain/01-accounts-projects.md` §3–§5; `docs/domain/03-richtext.md` §1 (`authorComment`); `docs/00-vision.md` (personas).
- **Agents:** `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`.
- **Acceptance:** Owner invites an illustrator and an editor to Aryavarta; each sees only that universe with exact rights (matrix tests); reader sees no secrets; comments anchor to text and survive edits around them.

### 014 · Comic I — Adaptation Script & Visual Matching
- **Goal:** Turn finalized scenes plus their media into an editable comic script with chosen art, automatically.
- **Scope:** `comic_series` works visible when the comic module is on; `AdaptationScript`, `AdaptationSource`, `ScriptBeat`, `ScriptBeatCharacter`, `ScriptLine`; extractor (English + Hindi verbs, speaker attribution, captions), drift detection, visual matcher (look/time-aware, regions, moods), script table UI, comic script Markdown export; golden fixtures for S2/S3/S9.
- **Read first:** `docs/06-comic-creator.md`; `docs/domain/09-comics.md` §1–§6; `docs/domain/05-media.md` §7–§8; `docs/domain/06-timeline.md` §9.2 (looks); `docs/13-api.md` §7.8 (script rows); `docs/07-ui-and-information-architecture.md` §4.6; `docs/adr/0013-adaptation-script-and-server-lettering.md`.
- **Agents:** `story-domain-expert` + `ux-architect` → `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `story-domain-expert`.
- **Acceptance:** Extracting golden S2 + S3 gives the fixture's expected beats, lines and speakers; Hindi S9 attributes the line to Meera; S2's first beat matches `s2-panel.png` (tier 1) with the reason shown; changing S2's prose shows a drift warning; locked beats survive re-extract.

### 015 · Comic II — Auto Layout, Lettering & Canvas Editor
- **Goal:** Pages that lay themselves out, with balloons placed and lettered, then polished by hand.
- **Scope:** `ComicIssue`, `ComicPage`, `ComicPanel`, `PanelOverlay`; templates; DP paginator; crops from shot size + regions; lettering `fit` + fonts (server + web copies); balloon placement and tails; locks; canvas editor (page strip, template switch, drag art, crop, split/merge, balloons, text edit, locks).
- **Read first:** `docs/06-comic-creator.md` §2; `docs/domain/09-comics.md` §7–§11; `docs/13-api.md` §7.8 (issue/page/panel/overlay rows); `docs/guides/03-frontend-playbook.md` §7.
- **Agents:** `story-domain-expert` + `ux-architect` → `ops-gate-engineer` (fonts, raqm) + `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `story-domain-expert`.
- **Acceptance:** A 1,000-word finalized scene with linked art lays out in < 5 s deterministically (same input → identical JSON); a reveal beat lands first on an even page; balloons avoid the marked face region and tails point at it; Hindi balloon text fits with shaped conjuncts; locked page survives re-layout.

### 016 · Comic III — Comic Exports & Webtoon
- **Goal:** Print- and screen-ready comics.
- **Scope:** Pillow renderer (shapes, text from `fitted`), PNG ZIP, CBZ + ComicInfo.xml, PDF via `img2pdf` (bleed option), Webtoon strips; reference-only block; golden visual regression images.
- **Read first:** `docs/domain/09-comics.md` §12; `docs/domain/05-media.md` §3 (`source_kind`); `docs/13-api.md` §7.8 (export row).
- **Agents:** `ops-gate-engineer` + `backend-engineer` → `frontend-engineer`; audit `qa-security-reviewer`, `story-domain-expert`.
- **Acceptance:** Export of the golden issue produces 300 DPI PDF/CBZ/PNG/Webtoon matching golden images within tolerance; Devanagari balloons render identically to the canvas lines; a panel with reference-only art blocks export with a clear list.

### 017–019 · Film I–III *(deferred)*
Screenplay editor and adapter; breakdown, look/state continuity sheets, stripboard, DOOD, call sheets; storyboard, image-only in-browser animatic, prompt package. **Read first when un-deferred:** `docs/11-film-and-screenplay.md`, `docs/domain/10-film-reserved.md` §1. Advisors: `film-domain-expert`.

### 020 · AI Node on a Second PC *(deferred — needs owner approval and a capable second PC)*
Job packages for local AI tools on another PC (manual first; automatic pull worker only on a trusted PC). **Read first:** `docs/15-media-and-ai-policy.md` §2–§4, `docs/domain/10-film-reserved.md` §2, `docs/adr/0011-media-scope-no-video-ai-off-server.md`.

### 021 · Video & Audio Media *(blocked)*
Only after the owner has a static IP and the site is served without Cloudflare Tunnel. **Read first:** `docs/domain/10-film-reserved.md` §3.
