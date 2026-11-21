# 05 · Timeline Editor, World State & Continuity Engine

> Product behaviour. Exact fields, formulas and rule algorithms: `docs/domain/06-timeline.md` (read it before coding anything here). Decisions: ADR-0004, ADR-0010.
> Slices: 007 (calendars, events, scene sync, swimlanes), 008 (continuity engine & inspector), 009 (facts over time, world state, scene context, maps), 010 (knowledge rule 7).

## 1. Purpose
The timeline is the author's **guide**: it records when and where things happen, shows where every character is at any moment, reminds the writer of each character's situation while writing, and catches contradictions automatically. It never blocks saving or exporting.

## 2. Time that fits any story
- Internally every event is a span of **story minutes** (ticks) plus a **precision** (exact, time of day, day, month, year, relative, unplaced). Authors never type ticks.
- **Calendars** (several per universe; one is primary): *Story Days* ("Day 3 · Evening", the default), *Gregorian* ("1947-08-15 · 18:30"), *Custom* (months, eras like "14 Frostmoon T.A. 3018 · Dusk"). Switching the primary calendar only changes labels.
- **Relative placement:** "same time as X", "2 hours after Y", or just "somewhere after Z" (unplaced, ordered). Moving an anchor moves its dependents.
- **Deep history:** negative ticks and year precision let the timeline hold ages and eras; `period` events (an Age, a war, a reign) show as background bands; events can nest (battles inside a war).
- Fuzzy times are handled kindly: two "Day 4" events in different cities give a **warning** ("refine the time of day"), not an error.

## 3. Feeding the timeline (no double entry)
1. **From a scene:** Timeline tab in the inspector (or `Ctrl/Cmd+Shift+T`): type a time, click **Place on timeline**. The scene's location, POV, cast, items and plotlines flow into its timeline event automatically and stay in sync afterwards. The author can add per-character timeline details right there: outfit/look, injuries/state, born/dies/returns, item holder.
2. **Off-screen events** directly on the swimlanes ("The army leaves the capital — Day 2 · Dawn"); later **Turn into scene**.
3. **Sub-events and memories:** a scene can have extra events (things happening during it) and *memory* events (a flashback recalled in the scene; it never places the character there).
4. **Lifecycle from the character page:** "Born" / "Died" fields create the matching events.

## 4. Swimlane view (`/projects/[slug]/timeline`)
- Lanes **by character**, **by location** (tree-aware), or **by plotline**; filters by work, kind, importance, canon status; zoom from ages to minutes.
- Drag an event sideways to reschedule (dependents follow), vertically between location lanes to move it.
- Conflicts glow on the bars; clicking opens the inspector.
- **Playhead:** a draggable "now" line; the side drawer shows the **world state** at that moment.
- Accessible alternative: a **list view** of the same data (keyboard and screen reader friendly).

## 5. World state & Scene Context (Slice 009)
At any story moment: each character's place (or last known place), age, alive or not, look, injuries, items carried, titles and allegiances, and known secrets. Shown in the editor's **Context** tab (with "what changed since this POV's previous scene"), on the timeline playhead, and on maps with a time slider. Details: `docs/12-universe-and-world.md` §5.

## 6. Continuity rules
| # | Rule | Example | Severity |
|---|---|---|---|
| 1 | Two places at once | Maya in the Observatory and at the docks, both Day 3 · Evening | Error (exact times) / Warning (day only) |
| 2 | Impossible travel | Devgarh → Port Samudra in 3 hours when the fastest route is 6 | Error |
| 3 | Outside lifespan | Ravi present on Day 6, died Day 5 (and no "returns") | Error |
| 4 | Unique item in two places / two hands | The Brass Compass held by Maya and Aarav at the same time | Error |
| 5 | Story order vs time order | Ch 5 happens before Ch 4 without a flashback flag | Notice |
| 6 | Look / injury jump | Left-arm injury vanishes between two events 30 minutes apart | Warning (only when looks/tags are used) |
| 7 | Acting on a secret before learning it | Aarav uses the ledger's code before he finds it | Warning (Slice 010) |
Safeguards: *mentioned* characters never count as present; a place and its sub-places are compatible (Devgarh vs Devgarh › Observatory); mobile places skip travel checks; trashed, retired and alternate items are ignored; memories never place anyone.

## 7. Continuity Inspector
- Top-bar badge (`2 errors · 1 warning`), inline banner in the scene editor, full page at `/projects/[slug]/continuity`.
- Each card: plain-English explanation, both events with jump links, quick fixes (**Change to mentioned only**, **Mark scene as flashback**), **Dismiss as intentional** with a reason (twins, time loop…). Dismissals survive re-runs; if the problem goes away the card is resolved; if it comes back it reopens.
- Checks run automatically after every relevant change (only the affected characters/items) and on demand for the whole universe.
