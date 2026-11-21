# Domain 07 · Knowledge (Notes, Secrets & Who-Knows-What, Story Threads)

> Read first: `docs/domain/00-conventions.md`, `docs/domain/06-timeline.md` §1–§7. Product behaviour: `docs/12-universe-and-world.md` §6–§7.
> Built in: Slice 005 (`Note`), Slice 010 (everything else + continuity rule 7).

## 1. `Note` (ideas inbox, research, to-dos) — Slice 005
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | `SoftDeleteModel`, `RevisionedModel` |
| `title` | `str(300)` | |
| `note_kind` | `enum(idea\|research\|todo\|clip\|reference)` | |
| `content` | `rich` | Mentions allowed → `MentionIndex.source_note` (backlinks). |
| `source_url` | `str?(2000)` | `http(s)` only. |
| `is_inbox` | bool default true | Unsorted notes; the UI "Inbox" view lists these. Linking or filing a note sets false. |
| `is_pinned` | bool | |
| `is_done` | bool | For `todo`. |
| `tags` | `tags` | |
| `work` | `fk?(manuscript.Work)` | Optional: note belongs to one book. |
Attachments (PDF clippings, images) use `AssetAttachment.note` (Slice 006).

## 2. `Secret` — Slice 010
Something true in the story that some characters (and/or the reader) do not know yet: a hidden identity, a prophecy, a murderer's name, a false belief.
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | soft delete, revision |
| `title` | `str(300)` | Short handle, e.g. "Ravi is the thief". |
| `truth` | `rich` | What is actually true. |
| `secret_kind` | `enum(secret\|mystery\|prophecy\|hidden_identity\|false_belief\|plan\|other)` | |
| `importance` | `int` 1–5 | |
| `canon_status` | enum | |
`SecretSubject`: `secret CASCADE`, `entity fk(world.WorldEntity) CASCADE` (who/what the secret is about). Unique pair.

## 3. `KnowledgeEvent` — who learns/acts on a secret, and when
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | |
| `secret` | `fk(Secret)` CASCADE | |
| `character` | `fk(world.Character)` CASCADE | |
| `event` | `fk(timeline.TimelineEvent)` CASCADE | When it happens. Can be a scene's primary event or an off-screen event. |
| `action` | `enum(learns\|suspects\|believes_false\|acts_on\|tells\|forgets)` | `tells` also needs `told_to`; the service then creates a `learns` row for `told_to` on the same event (unless one exists). |
| `told_to` | `fk?(world.Character)` SET_NULL | |
| `notes` | `str?(300)` | |
`UniqueConstraint(secret, character, event, action)`.

## 4. Knowledge state at a tick
`knowledge.selectors.known_secrets(character, at_tick)`: secrets where the character has a `learns`, `suspects` or `believes_false` event with `start_tick ≤ at_tick` and no later `forgets` event ≤ `at_tick`. Each result carries the state (`knows`, `suspects`, `believes_false`). Used by `world_state` (`06-timeline.md` §9.2) and the **Knowledge Matrix** (characters × secrets at a chosen time).

## 5. `ReaderReveal` — when the *reader* learns
| Field | Type | Rules |
|---|---|---|
| `secret` | `fk(Secret)` CASCADE | |
| `scene` | `fk(manuscript.Scene)` CASCADE | |
| `reveal_kind` | `enum(hint\|partial\|full\|misdirect)` | |
| `notes` | `str?(300)` | |
Report `GET /secrets/report/?work=`: for each secret, the first `full` reveal in reading order, the hints before it, and **dramatic irony spans** (scenes where the reader already knows but the POV character does not, computed from `known_secrets` at each scene's primary event).

## 6. `StoryThread` — setups and payoffs (Chekhov's gun, promises, mysteries)
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | soft delete, revision |
| `work` | `fk?(manuscript.Work)` | Empty = spans the universe (series-long thread). |
| `title` | `str(300)` | "The locked drawer in Ch 2". |
| `thread_kind` | `enum(setup_payoff\|promise\|mystery\|foreshadowing\|chekhov\|open_question\|motif)` | |
| `status` | `enum(open\|paid_off\|abandoned\|carried_forward)` | `carried_forward` = deliberately left for a later book. |
| `importance` | `int` 1–5 | |
| `description` | `text` | |
| `secret` | `fk?(Secret)` SET_NULL | Optional link when the thread is about a secret. |

`ThreadAnchor`: `thread CASCADE`, `scene fk(manuscript.Scene) CASCADE`, `anchor_kind enum(setup|reminder|payoff|red_herring)`, `quote str?(500)` (short excerpt for context), `note str?(300)`, `sort_order`.

**Thread report** (`GET /threads/report/?work=`), shown in the Outliner and before export:
- `open` threads with a `setup` but no `payoff` → "unpaid setups" (warning when the work's status is `revising` or later).
- Payoff anchor that comes **before** its setup in reading order → "payoff before setup".
- Setups with no reminder for more than N chapters (N = 10, constant) → "long silence".
These are **advice** in a report; they are not `ContinuityConflict` rows.

## 7. Delete rules
| Action | Effect |
|---|---|
| Trash secret | Hidden; knowledge events ignored by rule 7 and world state. |
| Purge secret | Cascades knowledge events, reader reveals, subjects; threads' `secret` → NULL. |
| Purge scene | Its `ThreadAnchor`s and `ReaderReveal`s are deleted. |
| Purge event | Its knowledge events are deleted (CASCADE) — the UI warns first with a count. |
