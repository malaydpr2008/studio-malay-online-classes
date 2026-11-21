# Domain 10 · Film, Screenplay & AI Filmmaking — Reserved Seams

> **Do not build anything in this file** until the owner starts the Film slices (017–019) or the deferred AI/video slices (020–021). It exists so that Novel and Comic work never blocks these features. Product vision: `docs/11-film-and-screenplay.md`. Decisions: ADR-0007, ADR-0011.

## 1. How Film fits the existing model
| Film concept | Existing building block | What Film slices add |
|---|---|---|
| Feature film / short | `Work(work_kind=film)` | Remove the `module_not_available` rejection. |
| TV / web series | `Work(work_kind=tv_series)` | `Season(work, number, title)`, `Episode(season, number, title, synopsis, target_runtime_minutes, sort_order)`. |
| Screenplay scene | — | `ScriptScene` (fields as listed in `docs/11-film-and-screenplay.md` §3), linking `location → world.Location`, `timeline_event → timeline.TimelineEvent`. |
| Cast & props | `world.Character`, `world.Item`, `world.EntityLook` | `BreakdownTag(script_scene, category, label, quantity, entity fk?(WorldEntity), look fk?(EntityLook), text_anchor json, notes)`. |
| Actors (live action) | — | `Talent(project, name, contact_note)` + `CastAssignment(character, talent, work)`; Characters stay story people, Talent are real people. |
| Shooting schedule | — | `ShootingDay`, `StripItem` (as in doc 11 §5). |
| Shot list / storyboard | `comics.AdaptationScript(target_medium=storyboard)` + `ScriptBeat` (shot fields already exist) | `ShotCard(script_scene, beat fk(ScriptBeat), shot_number, camera_angle, camera_movement, lens_mm, axis_note, lighting_note, duration_seconds)`. |
| Adaptation map | `comics.AdaptationSource` (comic side) | `AdaptationLink(source_scene fk(Scene), script_scene fk?(ScriptScene), change_kind enum(kept|condensed|expanded|merged|cut|new), note)`. |
| Different events in the film | `TimelineEvent`, `EntityFact` | `TimelineBranch(project, name, parent_branch, is_canon)`; add `branch` FK (default Canon) to `TimelineEvent` and `EntityFact`; continuity runs per branch; the film branch **inherits** canon events and overrides some. |

## 2. AI filmmaking seams (Slice 020, needs owner approval)
- **Rule (ADR-0011):** no AI model ever runs on this server. AI work runs only on a **second PC** (AI node).
- `GenerationJob(project, job_kind enum(image|video|voice), beat fk?(ScriptBeat), shot fk?(ShotCard), prompt_package json, status, assigned_node str, result_assets M2M MediaAsset)`.
- Two transport options, decided at Slice 020 kickoff:
  1. **Manual (works with an untrusted PC):** download a job package ZIP (prompts + reference images + `job.json`), run it in the local tool, upload results through the browser with the `generation.json` sidecar (`docs/15-media-and-ai-policy.md` §4).
  2. **Automatic pull worker (only on a trusted PC):** a small agent with a revocable, project-scoped token polls `GET /ai-jobs/next/`, downloads references, uploads results. Not allowed on the D16-untrusted first PC.
- Character consistency kit (later): `EntityLook` + `AssetRegion(face)` + `GenerationRecord` already hold what AI tools need (reference faces, outfits, seeds, LoRA names in `params`).

## 3. Video and audio (Slice 021, blocked)
- Blocked until the owner has a static IP and serves the site **without** Cloudflare Tunnel (`home-cloud` C13). Then: enable `media_kind=audio|video`, add an `ffmpeg` worker on a machine with spare RAM, poster frames, range-request serving, and an edit timeline (`EditSequence`, `EditClip` exported as OpenTimelineIO).
- Until then the in-browser animatic in doc 11 §6 uses images only, and scratch audio stays on the author's computer.
