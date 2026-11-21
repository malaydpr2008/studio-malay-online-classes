---
name: slice-kickoff
description: Start or continue a vertical slice from docs/08-slice-roadmap.md through the Spec Kit flow (specify → clarify → plan → checklist → tasks → analyze), then implement story by story. Use when the user says "start slice 001", "next slice", or "kick off <slice name>".
argument-hint: "<NNN> slice number, e.g. 001"
---

# Slice kickoff

1. Run `bash scripts/slice-brief.sh <NNN>`: it prints the slice row, brief, **Read first** list (the complete context pack), and acceptance. Avoid reading unrelated docs or other slices' briefs.
2. Check slice dependencies: every dependency should be ✅. If one is not, tell the user and stop unless they confirm.
3. Read `docs/guides/00-start-here.md`, `docs/guides/01-glossary.md`, and exactly the files/sections in the slice's **Read first** list (plus the playbook for each layer involved). Never read or build anything marked **Reserved**.
4. Invoke `/speckit-specify` with explicit branch/spec folder `specs/<NNN>-<slug>` (`GIT_BRANCH_NAME=<NNN>-<slug>`, `SPECIFY_FEATURE_DIRECTORY=specs/<NNN>-<slug>`), the brief, relevant rules, and the project constitution (`.specify/memory/constitution.md`). The spec MUST have a **Source documents** section listing every Read-first doc as `path §section`, and every functional requirement cites one of them. Golden-universe expectations for the slice (`docs/guides/04-testing-and-golden-universe.md`) become acceptance scenarios.
5. Run `/speckit-clarify` and resolve open product or design questions with the user in simple words.
6. Run `/speckit-plan`. Include Constitution Check (I–X), a **Data model** table copying exact fields from `docs/domain/*`, the list of endpoints this slice owns from `docs/13-api.md` §7, a **New dependencies** table, data/API contracts, test plan proving every acceptance criterion, performance/security considerations, and any `home-cloud` server/ops impacts. On Novel/Comic slices (`002`–`011`, `014`–`016`), invoke `story-domain-expert`; on Film slices (`017`–`019`), invoke `film-domain-expert`; on UI slices, invoke `ux-architect` to lock the UI/a11y spec (see `docs/10-agent-team.md`).
7. Run `/speckit-checklist` (security, reliability, or domain-focused), then `/speckit-tasks` and `/speckit-analyze`. Resolve CRITICAL/HIGH findings. Each task names the doc section it implements and the files it touches. Any doc gap found goes into the spec's **Open questions** / **Doc issues** and is resolved with the user before implementation.
8. Set the slice status in `docs/08-slice-roadmap.md` to 🟨, commit the spec on the slice branch, and summarize key decisions for the user. **Wait for user approval before running `/speckit-implement`.**
9. After approval, implement story by story with `/speckit-implement`, delegating strictly by ownership boundary (`backend-engineer` locks `schema.yml` + `pytest` → `frontend-engineer` builds `apps/web/` + E2E; `ops-gate-engineer` for `infra/`/`scripts/`): after each story run fast local checks (lint, types, unit tests), commit (`feat: … (NNN USx)`), and continue to the next story without waiting for "continue".
10. When all tasks are `[x]`, run `/slice-wrapup`.
