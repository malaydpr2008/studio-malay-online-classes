---
name: slice-kickoff
description: Start or continue a vertical slice from docs/08-slice-roadmap.md through the Spec Kit flow (specify → clarify → plan → checklist → tasks → analyze), then implement story by story. Use when the user says "start slice 001", "next slice", or "kick off <slice name>".
argument-hint: "<NNN> slice number, e.g. 001"
---

# Slice kickoff

1. Locate the slice brief and dependencies in `docs/08-slice-roadmap.md` (use a brief helper script if present; avoid reading unrelated docs).
2. Check slice dependencies: every dependency should be ✅. If one is not, tell the user and stop unless they confirm.
3. Read only the architecture/domain docs the slice touches (see the "Read before touching" table in `GEMINI.md` / `CLAUDE.md`).
4. Invoke `/speckit-specify` with explicit branch/spec folder `specs/<NNN>-<slug>` (`GIT_BRANCH_NAME=<NNN>-<slug>`, `SPECIFY_FEATURE_DIRECTORY=specs/<NNN>-<slug>`), the brief, relevant rules, and the project constitution (`.specify/memory/constitution.md`).
5. Run `/speckit-clarify` and resolve open product or design questions with the user in simple words.
6. Run `/speckit-plan`. Include Constitution Check, data/API contracts, test plan proving every acceptance criterion, performance/security considerations, and any `home-cloud` server/ops impacts. On Novel/Comic slices (`002`–`008`, `011`–`012`), invoke `story-domain-expert`; on Film slices (`013`–`015`), invoke `film-domain-expert`; on UI slices, invoke `ux-architect` to lock the UI/a11y spec (see `docs/10-agent-team.md`).
7. Run `/speckit-checklist` (security, reliability, or domain-focused), then `/speckit-tasks` and `/speckit-analyze`. Resolve CRITICAL/HIGH findings.
8. Set the slice status in `docs/08-slice-roadmap.md` to 🟨, commit the spec on the slice branch, and summarize key decisions for the user. **Wait for user approval before running `/speckit-implement`.**
9. After approval, implement story by story with `/speckit-implement`, delegating strictly by ownership boundary (`backend-engineer` locks `schema.yml` + `pytest` → `frontend-engineer` builds `apps/web/` + E2E; `ops-gate-engineer` for `infra/`/`scripts/`): after each story run fast local checks (lint, types, unit tests), commit (`feat: … (NNN USx)`), and continue to the next story without waiting for "continue".
10. When all tasks are `[x]`, run `/slice-wrapup`.
