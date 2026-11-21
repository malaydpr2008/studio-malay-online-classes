# Domain 09 · Comics (Adaptation Script, Visual Matching, Auto Layout, Lettering)

> Read first: `docs/domain/00-conventions.md`, `docs/domain/03-richtext.md`, `docs/domain/05-media.md` §7–§8, `docs/domain/06-timeline.md` §9. Product behaviour: `docs/06-comic-creator.md`. Decision: ADR-0013 (script layer + server lettering), ADR-0006 (structured comic data).
> Built in: Slice 014 (§1–§6), Slice 015 (§7–§11), Slice 016 (§12 exports).

## 1. Pipeline (no manual arranging needed; manual fixes always possible)
```text
Scenes (finalized prose) ──extract──▶ AdaptationScript (beats + lines, editable table)
                                         │ match visuals (rules, timeline-aware)
                                         ▼
                                   ComicIssue ──auto-layout──▶ Pages ▶ Panels ▶ Overlays (balloons)
                                                                        │ lettering fit (server)
                                                                        ▼
                                                          Canvas fixes (locks) ▶ Export
```
Every automatic step is **deterministic** (same input → same output) and **respects locks** (`is_locked` rows are never changed by a re-run).

## 2. `AdaptationScript`
| Field | Type | Rules |
|---|---|---|
| `project` | fk CASCADE | soft delete, revision |
| `title` | `str(300)` | |
| `target_medium` | `enum(comic\|storyboard)` | `storyboard` is **reserved** for Film (reject until Film slices). |
| `work` | `fk?(manuscript.Work)` | The `comic_series` work this script feeds. |
| `status` | `enum(draft\|in_review\|locked)` | `locked` = no extractor re-runs. |

`AdaptationSource`: `script CASCADE`, `scene fk(manuscript.Scene) PROTECT`, `block_from int?`, `block_to int?` (inclusive top-level block indexes; NULL = whole scene), `source_hash str(64)` (sha256 of the plain text of that range at extraction time), `sort_order`. Unique `(script, scene, block_from)`.
**Drift:** selector compares `source_hash` with the current text; changed sources show "Source prose changed since extraction" with a diff and a "Re-extract this source" button (re-extract replaces only **unlocked** beats of that source).

## 3. `ScriptBeat` (one future panel / shot)
| Field | Type | Rules |
|---|---|---|
| `script` | `fk(AdaptationScript)` CASCADE | |
| `source` | `fk?(AdaptationSource)` SET_NULL | NULL = beat added by hand. |
| `sort_order` | `ord` | Reading order. |
| `beat_kind` | `enum(establishing\|action\|dialogue\|reaction\|reveal\|transition\|splash\|insert)` | |
| `description` | `text` | Art direction (auto-filled, editable). |
| `shot_size` | `enum?(ews\|ws\|ms\|mcu\|cu\|ecu\|ots\|pov\|insert)` | Used for crop zoom and future storyboards. |
| `location` | `fk?(world.Location)` | |
| `at_tick` | `bigint?` | Story time of the beat (from the source scene's primary event start). Drives look/time-aware image matching. |
| `mood` | `str?(60)` | e.g. `angry`, `tense`; matched against image tags. |
| `importance` | `int` 1–5 | Bigger → bigger panel. |
| `page_turn_reveal` | bool | Wants to be the first panel on an even page. |
| `force_new_page` | bool | |
| `chosen_asset` | `fk?(media_lib.MediaAsset)` SET_NULL | Result of matching (or the author's pick). |
| `match_reason` | `str?(200)` | Plain English: "Scene gallery, tagged panel-ready". |
| `is_locked` | bool | |
| `notes` | `text` | |

`ScriptBeatCharacter`: `beat CASCADE`, `character fk(world.Character) CASCADE`, `look fk?(world.EntityLook)` (auto = character's look at `at_tick` from world state), `expression str?(60)`, `is_focus bool`. Unique `(beat, character)`.

## 4. `ScriptLine` (balloon text)
| Field | Type | Rules |
|---|---|---|
| `beat` | `fk(ScriptBeat)` CASCADE | |
| `sort_order` | `ord` | Reading order inside the panel. |
| `line_kind` | `enum(speech\|thought\|shout\|whisper\|caption\|sfx)` | |
| `speaker` | `fk?(world.Character)` SET_NULL | Required for speech/thought/shout/whisper before layout; extractor may leave NULL → flagged "Who speaks?". |
| `text` | `str(1000)` | |
| `lang` | `str?(16)` | From the `lang` mark or the work language. |

## 5. Extractor (`comics/extractor.py::extract(script, sources) -> list[BeatDraft]`)
Walk each source's top-level blocks in order. Pure function over the rich-text JSON + the scene's links/aliases.
1. **New beat** at: the start of each source; a `sceneBreak`; a narration paragraph following dialogue; when the current beat already has 3 speech-type lines; when caption text in the beat would exceed 45 words.
2. **First beat of a source** → `beat_kind=establishing`, `importance=4`, `shot_size=ws`, `location=scene.primary_location`, `at_tick=primary event start`, characters = scene's `present` characters.
3. **Quoted speech** inside a paragraph: segments between `“…”` or `"…"` (also «…»). Single quotes are **not** used (they clash with apostrophes).
4. **Speaker** (first rule that gives exactly one character wins):
   a. the `dialogue` mark's `speakerId` on the segment;
   b. names/aliases of the scene's linked characters found in the **non-quoted** text of the same paragraph (case-insensitive, whole word; Devanagari matched as exact substring with word boundaries on spaces/punctuation);
   c. alternation: if the previous two speech lines in this source had speakers X then Y, and this paragraph has no attribution, use X;
   d. otherwise `speaker = NULL`.
5. **Line kind** from the speech verb next to the quote (lists in `comics/verbs.py`, English + Hindi): whisper verbs (`whispered`, `murmured`, `फुसफुसाया`, `फुसफुसाई`) → `whisper`; shout verbs (`shouted`, `yelled`, `screamed`, `चिल्लाया`, `चिल्लाई`) → `shout`; thought verbs (`thought`, `wondered`, `सोचा`) → `thought`; else `speech`.
6. **Narration:** non-quoted text, with the attribution clause removed when it is ≤ 8 words ("Maya whispered,"), becomes `caption` lines (split at sentence ends `. ! ? ।`).
7. **Description** (auto art direction): `"{location}, {time label}. {characters with look names}. {first narration sentence}"`.
8. Defaults: dialogue beats `importance=3`, `beat_kind=dialogue`; narration-only beats `action`, `importance=3`. SFX are not auto-detected in v1.
9. Golden tests: an English and a Hindi fixture scene with expected beats/lines/speakers (in `comics/tests/fixtures/`).

## 6. Visual matcher (`comics/matcher.py`)
For each unlocked beat, walk these tiers in order and take the **first unused** candidate (an asset already chosen by an earlier beat in this script is "used"; reuse is allowed only in tier 4–5 when nothing else exists). Inside a tier, order by gallery `sort_order`, then `created_at`.
1. Images attached to the source **scene** with tag `panel-ready` or `storyboard`.
2. Other images attached to the source scene.
3. For beats with one focus character (the speaker, or the only present character): images attached to that character's **look at `at_tick`** (`EntityLook` gallery + `reference_asset`); then the character's gallery where the attachment's `[from_tick, to_tick)` contains `at_tick` (or is open); prefer images that have an `AssetRegion` for that character, and images whose tags include the beat `mood`.
4. Images of the beat's **location** (or nearest ancestor with images), same time-range preference; `establishing`-tagged first for establishing beats.
5. Nothing → no asset; panel shows the description as a "needs art" card.
`reference_only` assets may be matched (with a red "reference only — cannot export" badge). `match_reason` is always filled.

## 7. `ComicIssue`, `ComicPage`, `ComicPanel`, `PanelOverlay`
`ComicIssue`: `project` CASCADE, `work fk(manuscript.Work)` (kind `comic_series`), `issue_number int`, `title str(300)`, `script fk?(AdaptationScript)`, `reading_direction enum(ltr|rtl)`, `page_format enum(us_comic|manga_b5|a4|webtoon)`, `max_panels_per_page int` default 6 (2–9), `default_font_key str(40)`, `status enum(draft|lettering|final)`, soft delete, revision. Unique `(work, issue_number)`.

Page sizes (points, 72 pt = 1 in; trim size, bleed 9 pt added at export when requested): `us_comic` 477×738, `manga_b5` 516×729, `a4` 595×842. `webtoon` has no pages (vertical strip; §12).

`ComicPage`: `issue CASCADE`, `page_number int` (1-based, unique per issue), `template_key str(64)`, `is_locked bool`, `background color` default `#FFFFFF`, `gutter_pt float` default 9, `margin_pt float` default 27, revision.
`ComicPanel`: `page CASCADE`, `panel_index int` (reading order), `slot_key str(32)`, `rect json` `{x,y,w,h}` (0..1 of the live area inside margins), `beat fk?(ScriptBeat) SET_NULL`, `asset fk?(MediaAsset) SET_NULL`, `crop json` `{zoom: 1.0–8.0, cx: 0..1, cy: 0..1}` (center of view in image coords), `border_style enum(solid|none_bleed|jagged|rounded)`, `is_locked bool`, revision.
`PanelOverlay`: `panel CASCADE`, `line fk?(ScriptLine) SET_NULL`, `overlay_type enum(speech|thought|shout|whisper|caption|sfx)`, `speaker fk?(Character)`, `text str(1000)`, `lang str?(16)`, `rect json` (0..1 of the panel), `tail json?` `{x, y}` (0..1 of the panel; NULL for captions/sfx), `style json` (`{"font_key", "rotation_deg", "fill", "stroke"}`), `fitted json` (§10 output), `reading_order int`, `needs_attention bool`, `is_locked bool`, revision.

## 8. Panel templates (`comics/templates.py`, code constants)
Each template: `key`, `slots: [{"key", "x", "y", "w", "h"}]` in LTR reading order (RTL mirrors `x' = 1 - x - w` and reverses order within rows). Minimum set: `splash_1`, `duo_h` (2 stacked), `duo_v` (2 side by side), `trio_top_wide`, `trio_bottom_wide`, `quad_grid`, `five_top_wide`, `six_grid`, `three_tiers` (3 full-width rows), `four_l_shape`. Each slot gets `area = w*h` and `aspect = (w*W)/(h*H)` for the page size.

## 9. Auto-layout (`comics/paginator.py::layout(issue, beats) -> list[PagePlan]`)
Dynamic programming over the beat list, so the result is the lowest total cost and always the same:
- `best[i][parity]` = lowest cost to lay out beats `i..n-1` starting on a page with that parity (page 1 is odd).
- For each `k in 1..max_panels_per_page` and each template with exactly `k` slots: `cost(page) + best[i+k][flip(parity)]`.
- `cost(page)` = sum over beats assigned to slots in reading order of:
  - `(norm_importance(beat) - norm_area(slot))²` where both are scaled to 0..1 within the page;
  - `+ abs(ln(asset_aspect / slot_aspect))` when the beat has an image;
  - `+ 2` if estimated text area (lines × average size) exceeds 35% of the slot area;
  - `+ 1` if an `establishing` beat sits in a slot narrower than half the page;
  - `+ 5` if a `page_turn_reveal` beat is not the first panel of an **even** page;
  - plus `0.5` per page (prefers fewer, fuller pages without cramming).
- Hard rules: a `splash` beat always gets `splash_1` alone; `force_new_page` starts a page.
- **Locked pages** split the beat list into runs; each run is laid out separately with the correct starting parity; locked pages keep their beats and geometry.
- Crops: `zoom` from `shot_size` (`ews/ws` 1.0, `ms` 1.4, `mcu` 1.8, `cu` 2.4, `ecu` 3.2, else 1.0); center = the focus character's face region center, else figure region, else the asset's `focal_x/focal_y`; clamp so the view stays inside the image.

## 10. Lettering (server is the single authority; `comics/lettering.py`)
Both the canvas and the export draw **exactly the lines the server returns**. Never re-wrap text in the browser.
- `fit(text, font_key, lang, box_w_pt, box_h_pt, overlay_type) -> {"font_size": float, "lines": [str], "line_height": float, "overflow": bool}`.
- Font files live in `apps/api/comics/fonts/` and the **same files** (WOFF2) in `apps/web/public/fonts/comics/`. Font keys: `comic_latin` (an OFL comic font chosen in Slice 015 plan), `noto_sans`, `noto_sans_devanagari`. Choose by `lang` (`hi`, `mr`, `sa`, `ne` → Devanagari).
- Measuring: Pillow `ImageFont.truetype(..., layout_engine=ImageFont.Layout.RAQM)`, `font.getlength()`. Greedy line break on spaces; binary search `font_size` from 12 pt down to 7 pt; usable box = balloon rect × 0.78 (ellipses) or × 0.92 (captions).
- Endpoint `POST /overlays/{id}/fit/` (debounced by the canvas after text/size edits) stores `fitted` and returns it.
- **Balloon placement** (initial, unlocked only): candidate anchors in reading order (LTR: top-left, top-center, top-right, middle-left, middle-right, bottom-left, bottom-center, bottom-right; RTL mirrored). For each line in order, choose the first anchor whose rect does not overlap any **face** region (mapped through the crop), the panel border (inset 4%), or earlier balloons, and that keeps reading order (not above-left of the previous balloon in LTR). None fits → first anchor + `needs_attention = true`.
- **Tail:** toward the speaker's face region center (bottom-middle of the face box) when present in the panel's image; else toward the speaker's figure region; else bottom-center. Captions/SFX have no tail.

## 11. Re-run behaviour summary
| Action | Changes | Never changes |
|---|---|---|
| Re-extract | Unlocked beats of the chosen sources | Locked beats, hand-added beats |
| Re-match | `chosen_asset` of unlocked beats | Locked beats |
| Re-layout | Unlocked pages after the first edited page | Locked pages, locked panels, locked overlays |
| Re-fit | `fitted` of overlays whose text/rect changed | — |

## 12. Exports (Slice 016)
- Renderer: Pillow only (one renderer = no drift). 300 DPI raster per page, one page in memory at a time; panels drawn with crop, borders, balloons (ellipse/cloud/burst/dashed/rectangle shapes from `comics/shapes.py`), text drawn line by line from `fitted`.
- Outputs: PNG ZIP, CBZ (ZIP of `001.png` …, plus `ComicInfo.xml`), PDF (pages assembled with `img2pdf`, lossless), Webtoon (panels stacked at 800 px width with 80 px gaps, sliced into ≤ 1280 px tall PNGs).
- Blocked with a list if any panel uses a `reference_only` asset (`reference_only_in_export`). Overflowing balloons produce warnings, not blocks.
