# ADR-0008 · Universe → Series → Work Hierarchy

- **Status:** Accepted
- **Date:** 2026-11-22
- **Amends:** the Book-only hierarchy in the original `docs/03-domain-model.md`

## Context
The first plan had `Project → Book → Part → Chapter → Scene`, with Chapter required. The owner wants universes the size of the wizarding world or Middle-earth: series of novels, novellas, short stories, anthologies, appendices, then comics and films, all sharing one canon. Short stories without chapters, anthologies sharing stories, and comic series had no place to live.

## Decision
1. Keep the `Project` model (UI name **Universe**) as the top container.
2. Replace `Book` with **`Work`** (`work_kind`: novel, novella, short_story, anthology, comic_series, film, tv_series) and add optional **`Series`** (ordered works) and **`AnthologyEntry`** (story ↔ anthology, many-to-many).
3. Structure rules per work kind (`docs/domain/02-manuscript.md` §1): novels need chapters for scenes; short stories/novellas may hold scenes directly; chapter kinds (prologue, epilogue, interlude, appendix); **`MatterPage`** for front/back matter.
4. Film/TV kinds exist in the enum but are rejected until the Film slices.

## Consequences
- One model serves every medium; Bible, media, timeline and maps stay universe-wide.
- `Scene` gets `work_id` (required) and `chapter_id` (nullable), so "which work" queries need no joins.
- Slice numbering changed (see `docs/08-slice-roadmap.md`); nothing was implemented yet, so there is no migration cost.
