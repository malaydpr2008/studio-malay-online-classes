# Guide 00 · Start Here (for every implementing agent)

You are implementing **Story Studio**: a private novel-writing, worldbuilding, timeline-continuity and comic studio. The planning is finished and written down. **Your job is to build exactly what the docs say, slice by slice.** You do not redesign. When the docs are unclear, you stop and ask (§6).

## 1. Which document wins (authority order)
1. `.specify/memory/constitution.md` — non-negotiable principles.
2. `docs/adr/*.md` — decisions (newer ADRs win over older ones they amend).
3. `docs/domain/*.md` — exact tables, fields, rules, algorithms. **The most important files for coding.**
4. `docs/13-api.md` — URLs, errors, permissions, endpoint list.
5. Feature docs `docs/02`, `04`, `05`, `06`, `07`, `12`, `14`, `15` — what the user sees and why.
6. `docs/08-slice-roadmap.md` — what belongs to which slice, and the **Read first** list for each slice.
7. The slice's own `specs/NNN-name/{spec,plan,tasks}.md`.
If two documents disagree, follow the higher one **and** write the disagreement in the spec's "Doc issues" section so the planner fixes the docs.

## 2. Map of the docs
```text
.specify/memory/constitution.md     principles I–X
CLAUDE.md / GEMINI.md               short agent guide (same content)
docs/
  guides/00-start-here.md           ← you are here
  guides/01-glossary.md             one word = one meaning
  guides/02-backend-playbook.md     how to write Django models/services/views/tests here
  guides/03-frontend-playbook.md    how to write Next.js pages/components/hooks/tests here
  guides/04-testing-and-golden-universe.md   test rules + the shared sample universe
  00-vision.md  01-architecture.md
  02-novel-writing-and-outliner.md  04-story-bible-and-galleries.md
  05-timeline-and-continuity-engine.md  06-comic-creator.md
  07-ui-and-information-architecture.md
  08-slice-roadmap.md               slices + Read-first lists + acceptance
  09-ops.md  10-agent-team.md  11-film-and-screenplay.md (reserved)
  12-universe-and-world.md  13-api.md  14-offline-project-folder.md  15-media-and-ai-policy.md
  03-domain-model.md                index of the domain files
  domain/00-conventions.md … domain/10-film-reserved.md
  adr/0001 … 0014
```

## 3. How to start a slice (exact steps)
1. Run `bash scripts/slice-brief.sh NNN`. It prints the slice's goal, scope, out-of-scope, **Read first** list, and acceptance.
2. Read **only** the files and sections in the Read-first list, plus this guide, the glossary, and the playbook for your layer. Do not read other slices' sections or reserved docs "for context"; they will mislead you.
3. Check that every dependency slice is ✅ in the roadmap table.
4. Follow `/slice-kickoff NNN` (Spec Kit). The spec MUST contain a **"Source documents"** section listing each doc path + section it implements, e.g. `docs/domain/06-timeline.md §6 Scene sync`. Every functional requirement in the spec cites one of these.
5. In `plan.md`, copy the exact model fields from the domain doc into a table, and list every endpoint from `docs/13-api.md` §7 that the slice owns.

## 4. How to cite docs (in specs, plans, tasks, code comments, PRs)
Use `path §section` exactly as the headings are numbered: `docs/domain/04-world.md §6`, `docs/13-api.md §7.3`. In code, put a one-line comment above non-obvious rules: `# Rule: docs/domain/06-timeline.md §11 rule 2 (min_travel)`.

## 5. Things you must never do
- Build anything marked **Reserved** or listed as "Out" for the current slice.
- Invent fields, enum values, endpoints, or error codes not in the docs. (Need one? Stop and ask, §6.)
- Put business rules in React, in serializers only, in `save()`, or in signals (`docs/domain/00-conventions.md` §2, §12).
- Use `GenericForeignKey`, raw string `entity_type` links, or `localStorage` for auth.
- Hand-edit `packages/api-client/` (regenerate with `just gen-client`).
- Add a dependency not listed in the slice plan's "New dependencies" table.
- Skip, delete, or weaken a failing test to get green. Fix the code or ask.
- Upload, serve, or plan video/audio; run AI models on the server (ADR-0011).
- Commit `.env` files or secrets.

## 6. When the docs are silent or unclear: stop and ask
Write the question in the spec/plan under **"Open questions"** with: what you need, which doc/section is silent, two or three concrete options, and your recommended option. Then ask the user (in simple words) and wait. Typical triggers: a field type missing, an algorithm edge case not covered, a UI state not described, a dependency choice, anything touching security or money.

## 7. Definition of done for any task
- Code follows the playbook for its layer.
- Tests written per `docs/guides/04-testing-and-golden-universe.md` (happy path, at least one denied permission, each listed edge case).
- `just gate` passes locally (in the dev VM) before the PR.
- OpenAPI regenerated and client rebuilt if the API changed.
- The slice's `validation.md` has measured numbers for every acceptance item.
- Docs updated in the same PR if behaviour or a field changed (and only by the Lead for `docs/08`, `CLAUDE.md`, `GEMINI.md`).

## 8. Common mistakes (read twice)
| Mistake | Correct |
|---|---|
| Storing `birth_tick` on Character | Lifecycle comes from events (`docs/domain/06-timeline.md` §8). |
| Storing `current_owner` on Item | Holder is computed (`06-timeline.md` §9.2). |
| Returning 403 to non-members | Non-members get 404 (`docs/13-api.md` §6). |
| Updating without `revision` | Every revisioned model needs it (`00-conventions.md` §7). |
| Counting words with `split()` | Use `core.wordcount.count_words` (`03-richtext.md` §3). |
| Re-wrapping balloon text in the browser | Draw the server's `fitted.lines` (`09-comics.md` §10). |
| Deleting rows on DELETE | Soft delete; purge only from Trash (`00-conventions.md` §5). |
| Using closed intervals for overlap | Intervals are half-open `[start, end)` (`06-timeline.md` §1). |
| Creating a ZIP upload for folder import | Browser uploads changed files only (`docs/14-offline-project-folder.md` §5). |
| Treating "mentioned" as present | Only `pov`/`present` count for continuity. |
