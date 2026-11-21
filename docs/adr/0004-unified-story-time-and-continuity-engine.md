# ADR-0004 · Unified `story_tick` Temporal Model & Deterministic Continuity Engine

- **Status:** Accepted — amended by ADR-0010 (rules 6–7, sort key, single source of truth). Rule count and slice numbers below are historical; current rules: `docs/domain/06-timeline.md` §11.
- **Date:** 2026-11-20

## Context
Novelists write across radically different temporal styles — real calendar dates, informal "Day 1 Morning" slots, fantasy eras/calendars, or loose relative sequencing ("after the ambush, same time as the theft"). If the timeline forces rigid dates, writers abandon it; if it only stores flat sequence numbers, the app cannot detect simultaneous presence conflicts ("character in two places at once") or impossible travel gaps.

## Decision
1. Store every `TimelineEvent` with a canonical comparable integer interval `[start_tick, end_tick]` (1 tick = 1 story minute) alongside `time_precision` (`exact|time_of_day|day|month|year|relative`) and human-readable `display_time_label`, powered by 4 project-selectable time modes (`story_days` default, `real_calendar`, `custom_calendar`, `relative`).
2. Model Environments as a hierarchical tree (`parent_id`) plus weighted `LocationRoute` travel times, and distinguish `EventParticipant.presence_role` (`pov|present|mentioned`) so parent/child containment (`City` vs `City > Room`) and casual mentions never trigger false conflicts.
3. Evaluate all 5 continuity rules deterministically in pure Python (`timeline/continuity.py`) and identify conflicts by a stable `fingerprint` hash so intentional dismissals (e.g., twins, time travel) persist across re-runs.

## Consequences
- **Positive:** Effortless 1-click input from Scenes or Swimlanes with zero date math; mathematically sound, instant (< 30 ms) conflict detection across all 4 time modes; minimal false positives.
- **Trade-off:** Relative-mode events need topological tick resolution when an anchor moves; handled deterministically in Python with cycle detection preventing circular anchors (`A after B after A`).
