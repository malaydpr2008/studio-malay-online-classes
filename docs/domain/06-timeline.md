# Domain 06 · Timeline, Calendars, Facts Over Time, World State & Continuity

> Read first: `docs/domain/00-conventions.md`, `docs/domain/04-world.md` §5–§8. Product behaviour: `docs/05-timeline-and-continuity-engine.md`. Decisions: ADR-0004 (ticks + deterministic engine), ADR-0010 (timeline is the single source of truth; facts over time; world state).
> Built in: Slice 007 (§1–§8, §10), Slice 008 (§11–§12), Slice 009 (§9 facts + world state). Rule 7 (knowledge) is added in Slice 010.

## 1. Big picture
- Every story happening is a `TimelineEvent` with an interval `[start_tick, end_tick)` in **story minutes** (`1 tick = 1 minute`), plus a `precision` saying how exact that interval is.
- The interval is **half-open**: an event `[600, 660)` and an event `[660, 720)` do **not** overlap.
- Calendars only change how ticks are **typed and shown**. Changing the primary calendar never changes stored ticks.
- All computing is in `apps/api/timeline/`: `time_math.py` (calendars, parsing, formatting), `resolution.py` (relative anchors), `world_state.py`, `continuity.py`. Pure Python functions over plain data (dataclasses), so they are fast and easy to unit-test without the database.

## 2. Precision values
| `precision` | Meaning | Interval stored |
|---|---|---|
| `exact` | Start time to the minute, with a duration | `[start, start + duration)`; duration default = `TimelineConfig.default_event_minutes` (60) |
| `time_of_day` | A day plus a slot (Dawn, Morning, …) | `[slot_start, next_slot_start)` of that day, unless a duration is given |
| `day` | Only the day is known | `[day_start, day_start + 1440)` |
| `month` | Only month (custom/gregorian calendars) | whole month |
| `year` | Only year | whole year |
| `relative` | Placed relative to another event | Ticks are **derived** from the anchor (§5); `resolved_precision` = anchor's resolved precision |
| `unplaced` | Order known, time unknown | `start_tick = end_tick = NULL`; ordered by `sequence_order` only |

`resolved_precision` (stored) = `precision`, except for `relative` where it is copied from the anchor chain. **Rules use `resolved_precision`.**

## 3. `TimelineConfig` (1:1 with Project)
| Field | Type | Rules |
|---|---|---|
| `project` | `o2o(Project)` primary key | |
| `primary_calendar` | `fk(Calendar)` | Used for display and input by default. |
| `default_event_minutes` | `int` default 60 | |
| `state_continuity_gap_minutes` | `int` default 120 | Rule 6 window. |
| `days_per_year_for_age` | `int` default 365 | Used for ages when the primary calendar has no years (story days). |

## 4. `Calendar`
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `name` | `str(100)` | "Story Days", "Gregorian", "Shire Reckoning". |
| `calendar_kind` | `enum(story_days\|gregorian\|custom)` | |
| `tick_offset` | `bigint` default 0 | The master tick where **this** calendar's zero point is. Lets several calendars describe the same moments. |
| `epoch_label` | `str?(100)` | Display only. |
| `time_of_day_presets` | `json` list | Ordered list of `{"key": "dawn", "label": "Dawn", "minute": 360}`. Default: dawn 360, morning 540, noon 720, afternoon 900, evening 1140, night 1320. Minutes strictly increasing, all `0 ≤ m < 1440`. |
| `gregorian_epoch_date` | `date?` | Required for `gregorian`: the real date at this calendar's zero (00:00). |
| `custom_schema` | `json` dict | Required for `custom` (shape below). |
| `sort_order` | `ord` | |

All calendars use **1440 minutes per day** (no custom day lengths in v1).

### 4.1 Conversions (implement in `time_math.py`, unit-test every formula)
Let `local = tick - calendar.tick_offset`.

**story_days**: Day numbers start at 1. `day = floor(local / 1440) + 1`, `minute_of_day = local mod 1440` (Python `divmod` handles negatives: day 0, −1 … are "before Day 1"). Input `Day N, minute m` → `tick = tick_offset + (N - 1) * 1440 + m`.

**gregorian** (proleptic Gregorian, no time zones, no leap seconds): `date = gregorian_epoch_date + timedelta(days=floor(local / 1440))`, `minute_of_day = local mod 1440`. Input `(Y, M, D, minute)` → `tick = tick_offset + (date(Y, M, D) - epoch).days * 1440 + minute`. Python `date` supports years 1–9999 only; earlier/later years raise `time_out_of_range` (use a custom calendar for deep history).

**custom** schema:
```json
{
  "first_year": 1,
  "months": [{"name": "Frostmoon", "days": 30}, {"name": "Thawmoon", "days": 30}],
  "weekdays": ["Sunday", "Moonday"],
  "eras": [{"name": "Second Age", "abbr": "S.A.", "start_year": 1}, {"name": "Third Age", "abbr": "T.A.", "start_year": 3442}]
}
```
`days_per_year = sum(month.days)` (no leap years in v1). Absolute year index `y0 = floor(local_days / days_per_year)`; `year = first_year + y0`; remaining days walk through `months`. Input `(year, month_index 1-based, day 1-based, minute)` → `local_days = (year - first_year) * days_per_year + days_before(month) + (day - 1)`. **Era display:** the era with the greatest `start_year ≤ year`; era year = `year - era.start_year + 1`. Eras are labels only; typing an era year converts with the same rule.

### 4.2 Labels
`format_label(start_tick, end_tick, precision, calendar) -> str`:
- story_days: `Day 4 · Evening` (time_of_day), `Day 4 · 18:30` (exact), `Day 4` (day).
- gregorian: `1947-08-15 · 18:30`, `1947-08-15 · Evening`, `1947-08-15`, `August 1947`, `1947`.
- custom: `14 Frostmoon T.A. 3018 · Dusk`, `Frostmoon T.A. 3018`, `T.A. 3018`.
- Durations longer than one day append ` → <end label>`.
Stored in `TimelineEvent.display_label` as a cache; recomputed by the service whenever ticks, precision, or the event's calendar change. The primary calendar change triggers a Celery task that recomputes all labels (ticks untouched).

## 5. Time input object (API) and resolution
Clients never send raw ticks. They send a `time_input`:
```json
{
  "calendar_id": "uuid or null (= primary)",
  "precision": "exact | time_of_day | day | month | year | relative | unplaced",
  "year": 3018, "month": 3, "day": 14,
  "time_of_day": "evening",
  "hour": 18, "minute": 30,
  "duration_minutes": 90,
  "relative": {"anchor_event_id": "uuid", "offset_minutes": 120, "same_time": false}
}
```
- story_days uses `day` only (no year/month).
- `POST /timeline/parse-time/` returns `{start_tick, end_tick, resolved_precision, display_label}` **without saving**, for live preview in the UI.
- The event stores the original `time_input` (json) so the form can be shown again exactly.

**Relative resolution** (`resolution.py::resolve_relative(events) -> dict[id, (start, end, precision)]`):
1. Build a graph `event → anchor`. Detect cycles with a DFS; a save that creates a cycle is rejected with `relative_cycle` (409) listing the cycle.
2. Resolve in topological order: `same_time=true` → copy the anchor's interval; else `start = anchor.start + offset`, `end = start + (duration or anchor's length)`.
3. An anchor that is `unplaced` makes the dependent `unplaced` too.
4. When an event's ticks change, the service re-resolves all its descendants in the same transaction and recomputes their labels.

## 6. `TimelineEvent`
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | `SoftDeleteModel`, `RevisionedModel` |
| `title` | `str(300)` | Defaults to the scene title for scene events. |
| `summary` | `text` | |
| `event_kind` | `enum(scene\|offscreen\|birth\|death\|travel\|battle\|meeting\|ceremony\|disaster\|discovery\|period\|historical\|other)` | `period` = a span shown as a background band (an Age, a war, a reign). |
| `scene` | `fk?(manuscript.Scene)` SET_NULL | |
| `scene_role` | `enum?(primary\|sub\|memory)` | Required when `scene` is set. At most one `primary` per scene: partial `UniqueConstraint(scene)` where `scene_role='primary' AND deleted_at IS NULL`. `memory` = a remembered past event shown in the scene (never counts as presence). |
| `work` | `fk?(manuscript.Work)` SET_NULL | Where the event is told. Auto-set from the scene. |
| `location` | `fk?(world.Location)` SET_NULL | For `primary` scene events, mirrored from `Scene.primary_location`. |
| `parent_event` | `fk?(TimelineEvent)` SET_NULL | Nesting: battle inside a war. No cycles (service). |
| `calendar` | `fk(Calendar)` | Calendar used for `time_input`. |
| `time_input` | `json` | See §5. |
| `precision`, `resolved_precision` | enum (§2) | |
| `start_tick`, `end_tick` | `bigint?` | NULL only when `resolved_precision = unplaced`. `CheckConstraint(end_tick >= start_tick)`. |
| `relative_anchor` | `fk?(TimelineEvent)` PROTECT | Set when `precision = relative`. Deleting an anchor requires re-anchoring dependents first (`event_has_dependents`). |
| `sequence_order` | `ord` | Tie-breaker and ordering for unplaced events. |
| `display_label` | `str(200)` | Cache (§4.2). |
| `color` | `color?` | Empty = plotline/kind color. |
| `importance` | `int` default 3 | 1–5. |
| `canon_status` | `enum(canon\|draft\|alternate\|retired)` | Rules consider `canon` + `draft`. |

Indexes: `(project, start_tick, end_tick)`, `(project, scene)`, `(project, location)`, `(project, event_kind)`, `(project, parent_event)`.

**Scene sync** (`timeline/services.py::sync_scene(scene, time_input)`):
1. Find or create the scene's `primary` event; set `event_kind=scene`, `title` (if empty), `work`, `location = scene.primary_location`, ticks from `time_input`.
2. Mirror participants: for every `SceneEntityLink` of a **Character**: upsert `EventParticipant(presence_role = "pov" if character is scene.pov_character else link.role, managed_by_scene=true)`. For every link of an **Item**: upsert `EventItem(presence_role=link.role, managed_by_scene=true)`. For other entity kinds: upsert `EventEntity(role=involved, managed_by_scene=true)`. Delete managed rows whose link no longer exists. **Look, state tags, state effect, item holder are never touched by the mirror.**
3. Mirror plotlines: `EventPlotline` = scene's plotlines.
4. Run continuity for affected subjects (§12).
Afterwards, any change to the scene's links/POV/location/plotlines re-runs steps 1–4 automatically (no button needed once synced). `DELETE /scenes/{id}/timeline-sync/` soft-deletes the primary event.
Adding/removing a participant directly on a `primary` event returns `409 managed_by_scene` → the UI sends the user to the scene's cast. Editing look/state/effect/holder directly on the event is allowed.

**Turn event into scene:** `POST /events/{id}/to-scene/ {chapter_id or work_id}` creates a scene (title, synopsis from summary, POV = the event's `pov` participant, location, links from participants) and makes the event its `primary`.

## 7. `EventParticipant`, `EventItem`, `EventEntity`, `EventPlotline`
`EventParticipant`:
| Field | Type | Rules |
|---|---|---|
| `event` | `fk(TimelineEvent)` CASCADE | |
| `character` | `fk(world.Character)` CASCADE | |
| `presence_role` | `enum(pov\|present\|mentioned)` | At most one `pov` per event. |
| `state_effect` | `enum(none\|born\|dies\|returns\|incapacitated\|recovered\|wardrobe_change\|transforms)` | `returns` = comes back from death/permanent exit. |
| `look` | `fk?(world.EntityLook)` SET_NULL | Must belong to this character. |
| `state_tags` | `json` list of `str(60)` | The **full** physical state at this event (not a change list), e.g. `["injured:left_arm", "wet"]`. Lowercase, `[a-z0-9_:-]`. |
| `managed_by_scene` | bool | Set by scene sync. |
| `notes` | `str?(300)` | |
`UniqueConstraint(event, character)`.

`EventItem`: `event` CASCADE, `item fk(world.Item)` CASCADE, `presence_role enum(present|mentioned)`, `holder fk?(world.Character)` SET_NULL, `managed_by_scene bool`, `notes`. Unique `(event, item)`.
`EventEntity`: `event` CASCADE, `entity fk(world.WorldEntity)` CASCADE (not Character/Item: service check), `role enum(involved|affected|secondary_location)`, `managed_by_scene bool`, `notes`. Unique `(event, entity)`.
`EventPlotline`: `event` CASCADE, `plotline fk(manuscript.Plotline)` CASCADE. Unique pair.

## 8. Lifecycle derived from events (single source of truth)
For a character, collect participant rows with `state_effect in (born, dies, returns)` on non-trashed `canon/draft` events with ticks, sorted by `start_tick`:
- **Alive intervals:** start alive at `-∞` if there is no `born`, else at the first `born` start. `dies` ends the alive interval at that event's `end_tick`; `returns` starts a new one at that event's `start_tick`.
- Character page "Born / Died" values and ages come from this (`world_state.lifespan(character)`).
- Setting "Date of birth" on the character form calls `timeline.services.set_birth(character, time_input)`, which creates/updates an event `event_kind=birth` with that character as `present` + `born`.

## 9. Facts over time and World State (Slice 009)

### 9.1 `EntityFact`
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `entity` | `fk(world.WorldEntity)` CASCADE | |
| `attribute` | `str(64)` | Lowercase key. Suggested keys per kind come from `timeline/fact_keys.py` (`status`, `title`, `occupation`, `allegiance`, `residence`, `owner`, `condition`, `ruler`, `name`, `appearance.hair` …) but any key matching `[a-z0-9_.]+` is allowed. |
| `value_text` | `str?(500)` | |
| `value_entity` | `fk?(world.WorldEntity)` SET_NULL | For entity-valued facts (`allegiance` → Faction, `owner` → Character, `residence` → Location). |
| `from_event`, `to_event` | `fk?(TimelineEvent)` SET_NULL | Preferred: fact starts/ends with an event. |
| `from_tick`, `to_tick` | `bigint?` | Copied from events when set (kept in sync on event move); else typed. NULL = unbounded. `to_tick > from_tick` when both set. |
| `canon_status` | enum | |
| `notes` | `str?(300)` | |
Index `(project, entity, attribute, from_tick)`.

**Value at tick T** (`world_state.fact_at(entity, attribute, T)`): among facts with `(from_tick IS NULL OR from_tick ≤ T) AND (to_tick IS NULL OR T < to_tick)`, pick the one with the greatest `from_tick` (NULL counts as −∞); tie → newest `updated_at`.

### 9.2 `world_state(project, at_tick, subject_ids=None) -> WorldState`
Pure function over data loaded by one selector call. For each Character (or only `subject_ids`):
| Output field | Rule |
|---|---|
| `alive` | `at_tick` inside an alive interval (§8). Unknown if no lifecycle events: `null`. |
| `age_years` | If a `born` event exists with `resolved_precision in (exact, time_of_day, day)`: `floor((at_tick - born.start_tick) / (1440 * days_per_year))` where `days_per_year` = custom calendar year length, 365.2425 for gregorian, `TimelineConfig.days_per_year_for_age` for story days. |
| `location` | The last **presence** (`pov` or `present`, not `memory` scene_role) event with `start_tick ≤ at_tick` and `resolved_precision ≠ unplaced`, ordered by `(start_tick, sequence_order)`. Returns `{location_id, event_id, status}` where `status = "at"` if `at_tick < event.end_tick`, else `"last_seen"`. Fallback: fact `residence` → `status = "lives_at"`. |
| `look` | `look` of the most recent presence event (≤ T) that has a look set; else `Character.default_look`. |
| `state_tags` | `state_tags` of the most recent presence event (≤ T) that has any tags set; cleared if a later presence event has `state_effect=recovered` and empty tags. |
| `items_held` | For each Item: holder at T (below); list those held by this character. |
| `facts` | `fact_at` for every attribute the character has facts for. |
| `knowledge` | Slice 010: secrets with a `learns`/`suspects` KnowledgeEvent at `start_tick ≤ T` (`07-knowledge.md` §4). |

**Item holder at T:** latest of (a) `EventItem.holder` on events with `start_tick ≤ T` (holder NULL = "not held / lying somewhere"), ordered by the sort key below, and (b) fact `owner` valid at T — whichever has the larger tick wins; tie → event wins.
**Location occupants at T:** characters whose `location.status = "at"` and location is this one or a descendant.

**APIs:** `GET /world-state/?at_tick=&ids=` and `GET /scenes/{id}/context/` = `world_state(at_tick = scene's primary event start_tick, subject_ids = scene's linked characters + items)` plus a **"changes since the previous scene of this POV"** diff (location/look/state/items/knowledge). The Scene Context panel shows this while writing.

Scene context rules:
- For every character who is a participant of the scene's **own** primary event, that event wins: location = the event's location, look/state = that participant row (if set). This removes ties when another event starts at the same tick.
- "Previous scene of this POV" = the nearest earlier scene in `reading_order()` of the same work with the same `pov_character` **and** a placed primary event. Its context is computed with the same rules, then the two are compared field by field.
- A scene without a placed primary event returns `{"placed": false}` and the panel shows "Place this scene on the timeline to see context".

## 10. Selectors for views (Slice 007)
- `journey(character, from_tick=None, to_tick=None)` → ordered presence events with location and label.
- `location_history(location, include_descendants=True)` → events at that place, with participants.
- `lanes(project, by="character|location|plotline", ids, from_tick, to_tick, work_ids=None, kinds=None)` → `{"lanes": [{"id", "label", "color"}], "items": [{"event_id", "lane_id", "start_tick", "end_tick", "precision", "label", "conflict_severity"}]}`. Pagination is by **time window**, not by page: the client asks for the visible range plus a margin. Max 2,000 items per response (`truncated: true` beyond).

## 11. Continuity rules (Slice 008; rule 7 in Slice 010)
Common filters for every rule: only events that are not trashed, whose scene (if any) is not trashed, with `canon_status in (canon, draft)`, `scene_role ≠ memory`, and non-null ticks. "Presence" means `presence_role in (pov, present)`.

**Sort key** for "consecutive" events of one subject: `(start_tick, end_tick, sequence_order, id)` — always this, so results never depend on database order. "Consecutive A → B" means B directly follows A in this order **and** `B.start ≥ A.end` (overlapping pairs are handled by rules 1/4, never by 2/6).

Let `hard(p) = p in (exact, time_of_day)` and `soft(p) = p == day`. Events with `month`/`year`/`relative→month/year` precision are **ignored** by rules 1, 2, 4, 6 (too fuzzy to judge).

| # | `rule` | Severity | Exact check |
|---|---|---|---|
| 1 | `location_overlap` | error if both `hard`; warning if either `soft` | Same character present in events A and B; `A.start < B.end and B.start < A.end`; both have a location; `not is_compatible(A.loc, B.loc)`. |
| 2 | `impossible_travel` | error | Consecutive presence events A then B of a character (sorted by start; B.start ≥ A.end); both `hard`; locations not compatible; neither location nor any ancestor `is_mobile`; `min_travel(A.loc, B.loc)` exists and `B.start - A.end < min_travel`. |
| 3 | `lifespan_violation` | error | Presence event E of a character lies completely outside every alive interval (`E.end ≤ alive.start` or `E.start ≥ alive.end` for all). The born/dies/returns events themselves are skipped. `event_a` = E, `event_b` = the `dies` event that ended the nearest earlier alive interval (or the `born` event if E is before birth). |
| 4 | `unique_item_overlap` | error | Item with `is_unique`: (a) `present` in overlapping events A, B (both `hard` → error; else warning) at incompatible locations; or (b) overlapping events with different non-null `holder`s. One finding per (item, event pair); `details.reasons` lists `"location"` and/or `"holder"`. |
| 5 | `chronology_order` | info | Per work, scenes in `reading_order()`; for each scene with a primary event (`hard` or `soft`), keep the running maximum start of earlier non-flashback scenes. If `scene.start < running_max` and `not scene.is_flashback` → notice with `event_a` = this scene's event, `event_b` = the event that set the max. |
| 6 | `state_continuity` | warning | Consecutive presence events A → B of a character with `B.start - A.end ≤ state_continuity_gap_minutes`: (a) both have `look` and they differ, and B's participant has no `wardrobe_change`/`transforms` effect; or (b) both have `state_tags` set and a tag in A with prefix `injured:`, `scar:`, `missing:`, `bandaged:` is absent in B, and B's effect is not `recovered`. Silent when looks/tags are unset. |
| 7 | `knowledge_order` | warning | (Slice 010) A `KnowledgeEvent(action=acts_on)` for (secret, character) whose event starts before the earliest `learns`/`suspects`/`believes_false` event of that pair, or there is none. |

**`min_travel(a, b)`** (`continuity.py`): Build an undirected/directed weighted graph from `LocationRoute` (bidirectional adds both directions). Map `a` to its nearest ancestor-or-self that appears in the graph (`a*`), same for `b` (`b*`). If either is missing → `None` (rule silent). If `a* == b*` → 0 (same city/region; no rule). Else Dijkstra over `travel_minutes` (min over modes). No path → `None`.

**Messages** are plain English, built from templates in `continuity_messages.py`, e.g.: `"Maya is present in Old Observatory (Devgarh) during Day 3 · Evening (Ch 2 · Sc 1) and in Harbor Warehouse (Port Samudra) during Day 3 · Evening (Ch 3 · Sc 2)."` `details` json holds ids, ticks, overlap minutes, required vs actual travel minutes, looks/tags diff.

## 12. `ContinuityConflict`, lifecycle and performance
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `fingerprint` | `str(64)` | `sha256(f"{rule}|{subject_id}|{min(a,b)}|{max(a,b)}")` (b may be empty). `UniqueConstraint(project, fingerprint)`. |
| `rule` | `enum` (7 rules) | |
| `severity` | `enum(error\|warning\|info)` | |
| `subject` | `fk?(world.WorldEntity)` CASCADE | Character or item (NULL for rule 5). |
| `event_a`, `event_b` | `fk?(TimelineEvent)` CASCADE | |
| `message` | `text` | |
| `details` | `json` dict | |
| `status` | `enum(open\|dismissed\|resolved)` | |
| `dismiss_reason` | `str?(500)` | Required to dismiss. |
| `dismissed_by`, `dismissed_at` | | |
| `detected_at`, `last_seen_at`, `resolved_at` | ts | |

**Run** (`continuity.run(project, subjects=None, rules=ALL)`): compute the set of findings for the given subjects (or all). Then, for conflicts in scope:
- finding exists, no row → create `open`.
- finding exists, row `open`/`dismissed` → update message/details/severity/`last_seen_at` (status unchanged).
- finding exists, row `resolved` → set `open` (the problem came back).
- no finding, row `open` or `dismissed` → set `resolved`, `resolved_at = now()`.

**Triggers:** every service that changes events, participants, event items, routes, location parents, scene flashback/order, looks/tags, or knowledge events calls `continuity.run(project, subjects=<affected character/item ids>)` at the end of its transaction (`transaction.on_commit`). Rule 5 runs for the affected work when scene order/flashback/event ticks change. A full run (`POST /continuity/run/`) runs synchronously when the project has ≤ 5,000 events, else as a `BackgroundJob`.
**Budget (tested in Slice 008 with a generated project):** incremental run for one character with 500 events < 50 ms; full run with 5,000 events and 300 characters < 3 s.

## 13. Delete rules
| Action | Effect |
|---|---|
| Trash event | Hidden; excluded from rules and world state; conflicts involving it → `resolved` on next run. Dependents (relative) keep their ticks but show "anchor in trash". |
| Purge event | Blocked while relative dependents exist (`event_has_dependents`). Otherwise cascades participants/items/entities/plotlines/conflicts; facts with `from_event/to_event` keep their copied ticks (FK → NULL). |
| Trash/purge calendar | Blocked if it is primary or used by any event's `calendar` (`calendar_in_use`). |

## 14. Reserved (do not build yet)
- `TimelineBranch` (canon vs film-adaptation timelines). Film slices add `branch fk(TimelineBranch)` to events and facts with default "Canon"; rules then run per branch. See `docs/domain/10-film-reserved.md`.
