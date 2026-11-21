# Cross-Artifact Analysis: 000-foundation (2026-11-22)

| ID | Category | Severity | Location | Finding | Resolution |
|---|---|---|---|---|---|
| A1 | Inconsistency | MEDIUM | contracts/env.md | Dev `ALLOWED_HOSTS` used IP wildcards Django can't match | Dev uses `*` (dev.py only); prod refuses `*` — fixed |
| A2 | Ambiguity | LOW | plan.md New Dependencies | django-filter listed then excluded in the same row | Row rewritten — fixed |
| A3 | Coverage | INFO | spec FR-008 vs contracts/just-recipes.md | Contract has extra recipes (`ps`, `shell`, `api-format`, …) | Superset is fine; FR-008 lists the minimum |
| A4 | Dependency | INFO | tasks T034, T038 | Need the owner's runner and a merged `main` | Tracked as follow-ups per Clarifications |

**Coverage:** FR-001…FR-017 each map to ≥ 1 task (FR-001 T001–T004 · FR-002 T005–T006 · FR-003 T007 · FR-004 T013–T014 · FR-005 T015 · FR-006 T019–T020 · FR-007 T021–T022 · FR-008 T017 · FR-009 T016/T026/T029 · FR-010 T025 · FR-011/012 T030 · FR-013 T032 · FR-014 T028 · FR-015 T035–T039 · FR-016 T040 · FR-017 T016/T018). Every user story has a test task.
**Constitution:** no violations. **CRITICAL/HIGH:** none.
