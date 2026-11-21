# ADR-0010 · Timeline as the Single Source of Truth, Facts Over Time, and World State

- **Status:** Accepted
- **Date:** 2026-11-22
- **Amends:** ADR-0004 (adds rules 6–7, sort key, precision handling)

## Context
The first plan stored the same truth in several places: `Character.birth_tick/death_tick` vs events with "dies"; `StoryItem.current_owner` vs event holders; scene cast in both `SceneEntityLink` and `EventParticipant`. Facts that change over time (titles, allegiances, conditions such as a broken sword) had no home. The owner wants the timeline to act as a guide that reminds them of each character's situation while writing.

## Decision
1. **Lifecycle** (born/dies/returns) lives only on `EventParticipant.state_effect`. **Item holders** come only from `EventItem.holder` + `EntityFact(owner)`. **Scene cast** lives on `SceneEntityLink` + `Scene.pov_character`; the primary event mirrors it (`managed_by_scene`).
2. **`EntityFact`** stores attribute values with time bounds (event-anchored when possible).
3. **`EntityLook`** generalizes looks to any entity (outfits, location variants, item conditions).
4. A pure function **`world_state(project, at_tick)`** computes location, age, alive, look, state, items, facts and knowledge, and powers the Scene Context panel, the timeline playhead and the map time slider.
5. Calendars are display-only; ticks never change when the primary calendar changes. Several calendars per universe; custom calendars with eras; negative ticks for deep history.

## Consequences
- No contradictions between pages; every "current" value is computed.
- Rules and world state are pure Python over loaded data, so they are easy to test with the golden universe (`docs/guides/04-testing-and-golden-universe.md`).
- Some screens need a computed call instead of reading a column (acceptable; budgets are in the testing guide).
