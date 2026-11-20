# 05 · Timeline Editor & Continuity Conflict Engine

This is the signature differentiator of **Story Studio**: making it **effortless** for a novelist to feed story events into a timeline from anywhere in the app, visualize where every character and unique item is across story time, and automatically catch continuity bugs before they slip into a finished draft or comic.

## 1. Unified Story-Time Model (Powerful Under the Hood, Simple on Screen)
Authors should never have to fight rigid calendar pickers if their novel doesn't use real dates — yet the Continuity Engine still needs mathematically comparable time intervals to detect overlaps!

**Design:** Every `TimelineEvent` stores an internal comparable integer interval `[start_tick, end_tick]` (where `1 tick = 1 story minute` by default) PLUS the author-friendly `display_time_label` and `time_precision`. Each project chooses one of **4 natural Time Modes** (changeable anytime):

| Mode | What the Author Types / Picks | Internal Mapping (`start_tick`, `end_tick`) | Best For |
|---|---|---|---|
| **Story Days + Time-of-Day** *(Default — easiest!)* | `Day 1 · Morning`, `Day 3 · Evening`, optional duration (`1 hour`, `30 min`) | `Day N * 1440 + preset_minute` (Dawn 360, Morning 540, Noon 720, Afternoon 900, Evening 1140, Night 1320) | Most fiction, thrillers, mysteries, YA, contemporary novels |
| **Real Calendar** | Standard date + optional time (`1947-08-15`, `18:30`, duration `2h`) | Minutes relative to project epoch | Historical fiction, contemporary, sci-fi with real dates |
| **Custom Era / Fantasy Calendar** | Named eras/years/months/days defined in Project Timeline Settings (`Year 412 · Frostmoon 14 · Dusk`) | Deterministic tick conversion from `calendar_schema` | Epic fantasy, sci-fi worlds |
| **Relative / Quick Sequence** | Drag events into order; optionally set `"Same time as Event X"` (`simultaneous_group_id`) or `"2 hours after Event X"` (`relative_anchor_event_id`) | Derived topological ticks; events in the same simultaneous group share identical `[start_tick, end_tick]`! | Early plotting / discovery writers who haven't locked down dates yet |

**Fuzzy time handling:** If an author only enters `Day 4` (precision = `day`) with no time-of-day yet, the engine treats two `Day 4` events at different cities as a soft **Warning** (*"Both occur on Day 4 — refine time-of-day to confirm no overlap"*) rather than a harsh false Error, while two overlapping exact/time-of-day events (`Day 4 · Evening` at Tavern and `Day 4 · Evening` at Docks) trigger a clear **Error**!

---

## 2. Effortless Input: Feed the Timeline from Everywhere
To avoid double data-entry, timeline data flows **bidirectionally** across the entire app:

1. **One-Click "Place on Timeline" inside Scene Editor & Outliner:**
   - Every Scene has a compact Timeline strip at the top/inspector: pick the time (e.g., `Day 3 · Evening`, `Duration: 1 hr`) and click **Sync to Timeline**.
   - It automatically creates/updates the linked `TimelineEvent` and pre-populates the Scene's **Location**, **POV & Present Characters**, **Items**, and **Plotlines** — zero re-typing!
   - If syncing creates a continuity conflict, a clear inline banner appears right inside the Scene Editor immediately (*"⚠ Conflict: Maya is also in Port Samudra during Day 3 · Evening (Chapter 2, Scene 4)"*).
2. **Direct Creation on the Visual Swimlane Timeline:**
   - Need an **off-screen background event** (e.g., *"The Villain's army departs the Capital — Day 2 · Dawn"*, not tied to a scene)? Click directly on any swimlane to add a pure Timeline Event! Later, click **"Turn into Scene"** if you decide to write it.
3. **Interactive Swimlane Canvas:**
   - Switch horizontal lanes with one click:
     - **By Character** → Instantly see every character's chronological path across locations; overlapping conflicts glow red right on that character's lane!
     - **By Environment / Location** → Instantly see everyone occupying a city or room at the same time (great for staging multi-character convergences!).
     - **By Plotline** → Classic narrative-arc view across Acts/Books.
   - Zoom smoothly (Era → Year → Day → Hour), drag an event horizontally to reschedule (auto-recalculates relative dependents & conflicts!), drag vertically across Location lanes to relocate, or filter by Book / Character / Location / Plotline.
4. **Auto-Populated Character Journey & Location History:**
   - Every Character page shows their timeline journey (`Day 1 Morning: Devgarh Observatory → Day 2 Evening: Cedar Ridge Pass → Day 4 Noon: Port Samudra`).
   - Every Location page shows every event that ever took place there.

---

## 3. Deterministic Continuity Conflict Engine
Runs in pure Python (`apps/api/timeline/continuity.py`) over the project's timeline graph in milliseconds. Triggered automatically whenever a `TimelineEvent`, `EventParticipant`, `EventItem`, `LocationRoute`, or `Character` lifecycle changes, plus via an explicit **"Run Continuity Check"** button.

### Five Core Continuity Rules

| Rule | Severity | Detection Logic | False-Positive Safeguards |
|---|---|---|---|
| **1. Simultaneous Location Overlap** (`location_overlap`) | **Error** (exact/slot overlap) / **Warning** (day-only fuzzy overlap) | Same Character has `presence_role IN (pov, present)` in Event A (`loc_A`, `[sA, eA]`) and Event B (`loc_B`, `[sB, eB]`), intervals overlap (`sA < eB` and `sB < eA`), AND `loc_A` and `loc_B` are **incompatible** | 1) `presence_role = mentioned` is **ignored** (being talked about doesn't place you physically there!).<br>2) **Location Tree Containment:** if `loc_A` is an ancestor or descendant of `loc_B` (e.g., `Devgarh` and `Devgarh > Old Observatory`), they are **compatible** — NO conflict!<br>3) Same location → NO conflict. |
| **2. Impossible Travel Gap** (`impossible_travel`) | **Error** (impossible by any configured route) / **Warning** (possible only via faster mode than usual) | Character's consecutive *Present* events A (`loc_A`, ends `eA`) and B (`loc_B`, starts `sB`, `eA <= sB`) are at incompatible locations. Compute shortest travel duration `min_travel(loc_A, loc_B)` via Dijkstra over `LocationRoute` (inheriting routes up the location tree if room-level routes aren't defined!). If `(sB - eA) < min_travel`, flag conflict with exact gap vs required travel time! | 1) Only fires when a route exists connecting the locations (or their ancestor cities/regions).<br>2) Mobile locations (`is_mobile=True`, e.g., a ship) skip static travel-time errors unless anchored. |
| **3. Character Lifespan / Status Conflict** (`lifespan_violation`) | **Error** | Character marked `pov` or `present` in an event with `end_tick < birth_tick` OR `start_tick > death_tick` (or after an event with `state_effect = dies_exits`). | `presence_role = mentioned` stays 100% valid after death or before birth! |
| **4. Unique Item Overlap** (`unique_item_overlap`) | **Error** | A `StoryItem` with `is_unique = True` is marked `present` in two overlapping events at incompatible locations OR held simultaneously by two different `holder_character_id`s. | Non-unique items (`is_unique = False`, e.g. "Standard Sword") and `mentioned` references are never flagged. |
| **5. Manuscript vs Chronology Order** (`chronology_order`) | **Info** | Scene S2 appears *after* Scene S1 in the Book's manuscript order, yet S2's linked event occurs strictly *before* S1's event (`S2.start_tick < S1.start_tick`) AND `S2.is_flashback = False`. | One-click **"Mark Scene as Flashback"** sets `is_flashback = True` and clears the notice cleanly! |
| **6. Costume / Physical-State Continuity** (`state_continuity`) *(Optional — Comic & Film)* | **Warning** | Character's `look_id` (`CharacterLook`) or physical `state_tags` (e.g., `injured:left_arm`, `wet`) changes abruptly between consecutive continuous events (`CONTINUOUS` slugline or same-day adjacent events with no `wardrobe_change`/`recovered` transition). | 100% opt-in: stays completely silent when `look_id`/`state_tags` are unset; zero noise for prose-only novelists! Also powers Film **Out-of-Order Shooting Continuity Sheets** (Slice `014`). |

### Conflict Inspector UX (Clear, Actionable, Never Annoying)
- Top bar badge shows live open conflict count (`2 Errors · 1 Warning`).
- Clicking opens the **Continuity Inspector Drawer**:
  - Plain-English explanation: *"Maya is present in **Old Observatory (Devgarh)** during `Day 3 · Evening` (Ch 2 · Sc 1) and also in **Harbor Warehouse (Port Samudra)** during `Day 3 · Evening` (Ch 3 · Sc 2)."*
  - Quick actions right on the card:
    - **Jump to Event A / Event B** (opens directly in Timeline or Scene Editor)
    - **Change Maya to "Mentioned Only"** (1 click if it was just a reference!)
    - **Dismiss as Intentional** (requires a short reason like *"Body double / Twin deception"* or *"Time-loop chapter"*; saved by stable `fingerprint` so re-running checks never resurfaces a dismissed intentional twist!).
- **Strict Separation:** Continuity checks **advise** and **protect** the writer — they NEVER lock you out of saving a draft or exporting!
