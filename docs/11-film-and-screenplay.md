# 11 · Film, Screenplay, Pre-Production & Storyboard Studio (Future Phase 3)

> **Roadmap timing:** deferred **Film slices `017`, `018`, `019`** (after the novel phase 000–013 and comics 014–016). AI filmmaking is Slice `020` (AI node on a second PC); video/audio media is Slice `021` (blocked until a static IP without Cloudflare).
>
> **⚠ Read `docs/domain/10-film-reserved.md` first.** It maps this vision onto the current data model and **overrides** names below: a "Production" is a `Work` of kind `film`/`tv_series`; `CharacterLook` is now `EntityLook`; storyboards reuse the comic `AdaptationScript`/`ScriptBeat`; film timelines differing from the book use `TimelineBranch`. This page describes the product vision; its field lists are not build instructions.

## 1. Vision & Shared Universe Integration
Every Film or Web-Series lives inside a **Story Studio `Project` (Universe)** — either as a **standalone Film/Series project** (`enabled_modules: ["film"]`) OR alongside a **Novel & Comic** (`enabled_modules: ["novel", "comic", "film"]`) sharing the exact same Story Bible, Shared Media Library, and Continuity Engine!

```mermaid
flowchart LR
    Bible["Shared Story Bible (Characters · CharacterLook · Locations · Props)"] --> Script["1. Screenplay Editor (Feature & Series)"]
    Novel["Optional: Finalized Novel Scenes"] -->|"Adapter"| Script
    Script --> Break["2. Color-Coded Script Breakdown"]
    Break --> Strip["3. Stripboard · DOOD · Call Sheets"]
    Script --> Shots["4. Shot List & Visual Storyboard"]
    Media["Shared Media Library (/srv/hdd WebP + Originals)"] --> Shots
    Shots --> Anim["5. In-Browser Timed Animatic (Canvas · 0 Server Video)"]
    Shots --> Prompt["6. Crew / AI Video Prompt Shot-Package Export"]
```

---

## 2. Production Formats (Feature, Short & Episodic Series)
A Project can contain one or more **Productions**:
- **Feature Film / Short Film:** `Production` → optional `Act / Sequence` → `ScriptScene`
- **Episodic Web / TV Series:** `Production` → `Season` → `Episode` → `ScriptScene` (all episodes share one master Cast, Location tree, `CharacterLook` library, and cross-episode Timeline & Continuity Engine!)

---

## 3. Industry-Standard Screenplay Editor (Slice `017`)
Built on a dedicated **TipTap Screenplay Mode** inside the same 3-pane Studio Shell:
- **Standard Screenplay Blocks (fast Tab / Enter keyboard cycle):**
  1. **Scene Heading / Slugline** (`INT. OLD OBSERVATORY - NIGHT` or `EXT. PORT SAMUDRA - CONTINUOUS`) — autocompletes directly from Story Bible **Locations** and sets `int_ext` (`INT|EXT|INT/EXT`) + `time_of_day` (`DAY|NIGHT|DAWN|DUSK|CONTINUOUS|LATER`).
  2. **Action / Description** (visual present-tense beat lines).
  3. **Character Cue** — autocompletes from Story Bible **Characters** + quick extensions `(V.O.)`, `(O.S.)`, `(CONT'D)`, `(SUBTITLE)`.
  4. **Parenthetical** (`(whispering)`, `(beat)`).
  5. **Dialogue** (supports **Dual Dialogue** side-by-side columns + full Unicode/Devanagari dialogue with `Courier Prime` / `Noto Sans Devanagari` fallback).
  6. **Transition** (`CUT TO:`, `SMASH CUT TO:`, `MATCH CUT TO:`, `FADE OUT.`).
  7. **Shot Callout** (`CLOSE ON — THE BRASS COMPASS`).
- **Industry Timing & Pagination:**
  - Standard 12pt monospaced margins (`1 page ≈ 1 minute` screen time) + automatic **`1/8th-page` scene length** (`1 3/8 pgs`, `4/8 pgs`) required by 1st ADs for Stripboard scheduling!
- **Bidirectional Timeline Sync:**
  - Just like Novel Scenes, every `ScriptScene` can sync to a `TimelineEvent` in one click — inheriting its Location, Speaking/Present Cast, Props, and Time-of-Day so the Continuity Engine checks **both** script and novel timelines!
- **Novel-to-Screenplay Adapter (`screenplay/adapter.py`):**
  - Select one or more **`Finalized`** Novel scenes → deterministically generates draft `ScriptScene`s (Slugline from scene's Primary Location + Timeline Time-of-Day; prose narration → concise Action blocks; dialogue + speaker tags → Character + Dialogue blocks) while keeping the original Novel 100% immutable!
- **Industry Screenplay Exports:**
  - **Fountain (`.fountain`)** — universal plain-text screenplay interchange format.
  - **Final Draft XML (`.fdx`)** — opens directly in Final Draft, Fade In, WriterSolo, and StudioBinder.
  - **Production PDF** (`WeasyPrint` + Pango/HarfBuzz) — clean title page, scene numbers (optional draft lock), page headers, `(MORE)` / `(CONT'D)` page-break markers, and intact Hindi/Devanagari shaping.

---

## 4. Color-Coded Script Breakdown & Film Continuity (Slice `018`)

### Industry Color-Coded Breakdown Tags (`BreakdownTag`)
Highlight any phrase inside a `ScriptScene` (or attach directly in the right Breakdown Inspector) using standard film department color codes — auto-linking to Story Bible entities wherever they exist:

| Category | Standard Color | Story Bible Link | Examples |
|---|---|---|---|
| **Cast (Speaking)** | Red | `Character` (auto-detected from Dialogue cues!) | Maya, Aarav |
| **Props / Set Dressing** | Purple | `StoryItem` | Brass Compass, Stolen Ledger |
| **Wardrobe / Costumes** | Brown / Circle | `CharacterLook` | Torn Blue Coat, Rain-Soaked Kurta |
| **Makeup / Hair / Injury** | Pink / Asterisk | `state_tags` | Bandaged Left Hand, Forehead Cut |
| **Locations / Sets** | Slate | `Location` (auto-linked from Slugline!) | Devgarh > Old Observatory |
| **Extras / Background** | Yellow | Freeform count + note | 15 Market Vendors |
| **SFX (Practical)** | Blue | Freeform | Rain Rig, Smoke Machine |
| **VFX (Digital)** | Green | Freeform | Glowing Astrolabe Hologram |
| **Stunts** | Orange | Freeform | Rooftop Leap (wire rig) |
| **Vehicles / Animals** | Teal | Freeform | Steam Locomotive #4 |
| **Sound / Music** | Grey | Freeform | Distant Temple Bell, Score Cue |

### Continuity Rule 6 — Costume & Physical-State Continuity (`state_continuity`)
Movies and series are almost **never** filmed in story order (e.g., Scene 42 and Scene 5 share a location and get shot on the same day!). To protect visual continuity:
- **`CharacterLook` (Story Bible):** Optional named appearance/outfit presets on any Character (`name`, `description`, `reference_asset_id` pointing to their wardrobe test photo in the Shared Media Library).
- **`EventParticipant.look_id` & `state_tags`:** Optional active look and physical state tags (`injured:left_arm`, `muddy_boots`, `wet_hair`) on any Timeline Event or ScriptScene.
- **Automatic Continuity Check (Rule 6):** Within continuous story sequences (`CONTINUOUS` sluglines or adjacent events on the same story day with no explicit wardrobe-change/recovery event), flags an abrupt unexplained `look_id` swap or vanished injury tag — while staying completely silent for writers who leave looks blank!
- **Out-of-Order Shooting Continuity Sheet:** Generated automatically for every Shooting Day, listing for each actor: *Story Day/Time · Required `CharacterLook` + reference photo thumbnail · Active `state_tags` (injuries/wetness) · Required Props carried*.

---

## 5. Stripboard Scheduling, DOOD & Call Sheets (Slice `018`)
- **Color-Coded Stripboard:** Every `ScriptScene` appears as a draggable production strip colored by industry convention:
  - White = `INT. DAY` · Yellow = `EXT. DAY` · Blue = `INT. NIGHT` · Green = `EXT. NIGHT`
- **Smart Grouping (Shooting Order ≠ Story Order):** Group and reorder strips by **Location** and **Day/Night** into numbered **`ShootingDay`** banners showing live rolled-up `1/8th-page` totals per day (e.g., warning when a shoot day exceeds 5–6 pages!).
- **Automatic Reports (PDF / CSV):**
  - **Day-out-of-Days (DOOD):** Grid of Cast Members × Shooting Days (`SW` Start/Work, `W` Work, `H` Hold, `WF` Work/Finish) to minimize actor booking days.
  - **Daily Call Sheet PDF:** Shoot Date, Location(s) & notes, Scenes scheduled, Cast list, Department Breakdown summary (Props, Wardrobe, SFX/VFX), and embedded **Shooting Continuity Sheet**.

---

## 6. Shot List, Visual Storyboard, In-Browser Animatic & AI Prompt Package (Slice `019`)

### Shot List & Visual Storyboard (`ShotCard`)
Inside every `ScriptScene`, break the action into ordered visual shots (`1A`, `1B`, `2A`, …):
- **Camera & Framing Fields:** `shot_size` (`EWS|WS|MLS|MS|MCU|CU|ECU|OTS|POV|INSERT`), `camera_angle` (`eye|low|high|dutch|overhead`), `camera_movement` (`static|pan|tilt|dolly|track|handheld|crane|zoom`), `lens_mm` (e.g. `35mm`, `85mm`), `axis_note` (180°-rule camera side note), `lighting_note`, `audio_dialogue_cue` (linked dialogue lines or J-cut/L-cut note), `duration_seconds`.
- **Visual Frame:** Attach any sketch, concept frame, or location photo directly from the **Shared Project Media Library** (`MediaAsset`, reusing `focal_x`/`focal_y` crop framing!) with drag-drop reordering.
- **Storyboard PDF Export:** Clean 2×3 or 2×2 landscape printable storyboard sheets with frame image, shot badge, camera/lens specs, duration, and dialogue underneath.

### In-Browser Timed Storyboard Animatic (Zero Server Video · Cloudflare Safe!)
To preview pacing and timing **without violating Cloudflare Tunnel's no-video policy** (`home-cloud` C13 / ADR-0002) and **without adding an `ffmpeg` transcoding worker** or server RAM overhead:
1. **100% Client-Side Playback (`<canvas>`):** Sequences the scene/episode's existing private WebP `ShotCard` frames at each shot's exact `duration_seconds`, rendering subtle Ken Burns pan/zoom cues (matching `camera_movement`), burnt-in shot-number/timecode overlay, and dialogue/action subtitles (Unicode + Devanagari crisp in browser!).
2. **Recommended Scratch Audio Mode:**
   - **Default (Zero Server Storage):** Timed frames + burnt-in subtitles + optional **browser Web Speech API** quick read-through OR **local drag-and-drop scratch audio track** (`.mp3`/`.wav`/`.ogg` read locally in the browser memory without uploading to the server!).
   - Clean extension seam to optionally store small private scratch voice notes later if ever needed.
3. **Client-Side Export:** One-click **"Record & Download Animatic (.webm)"** using browser `canvas.captureStream()` + `MediaRecorder` — saves directly to the author's computer with **0 server CPU, 0 server video storage, and 0 Cloudflare video traffic**!

### Crew / AI Video Prompt Shot-Package Export (100% Free)
Exports a clean **JSON + Markdown Shot Package** per scene or episode that compiles, for every `ShotCard`:
- Shot size, angle, movement, lens, and duration
- Environment `Location` description + `atmosphere_notes` (lighting, weather, palette)
- Every present Character's visual description + active `CharacterLook` + `state_tags` (wardrobe/injuries)
- Dialogue/action beat and linked reference image filenames (from the Project Media Library)

Useful both as a **human director/cinematographer packet** and as structured, continuity-consistent prompts for any external AI video/image tool at **₹0 API cost**.
