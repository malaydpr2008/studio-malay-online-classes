# 06 · Comic Creator Studio (Final Phase)

> **Roadmap Timing:** Implemented LAST (**Slices 011 & 012**), after Novel Writing, Outliner, Story Bible + Galleries, Timeline + Continuity Engine, and Novel Exports are rock-solid. We document its exact design now so our Prose JSON, Character speaker metadata, and Media Library focal-point hints feed into it cleanly with zero rewrites!

## Vision
Once a novel chapter or scene is marked **`Finalized`** and its Characters, Environments, and Scenes have curated artwork in their Visual Galleries, the author can select finalized scenes (or specific highlighted passages) and click **"Generate Comic Issue"**. Story Studio automatically extracts comic beats, pairs visuals, lays out structured multi-panel comic pages, and hands the author an interactive visual page editor to polish and export.

## End-to-End Comic Pipeline

```mermaid
flowchart LR
    A["1. Select Finalized Scene(s) / Passages"] --> B["2. Auto Beat Extractor (Narration · Dialogue · SFX)"]
    B --> C["3. Visual Matcher (Scene → Character/Location Galleries)"]
    C --> D["4. Smart Page Auto-Layout (Panel Grid Templates)"]
    D --> E["5. Visual Canvas Editor (Crop · Bubbles · Tails · Order)"]
    E --> F["6. High-Res Export (PDF · CBZ · PNG · Webtoon Strip)"]
```

### Step 1 — Source Selection (Finalized Text Only by Default)
- Create a **Comic Issue** linked to a Project (and optionally a Book).
- Pick one or more **`Finalized`** scenes (with an optional toggle to include `Revised` scenes if prototyping) — OR open a finalized scene and select specific paragraphs/passages to include in the comic adaptation (letting you condense a 2,500-word chapter into a tight 12-page visual comic without altering the original novel!).
- The original novel prose is **never mutated**; comic panels store snapshots + source references (`source_scene_id`, `source_paragraph_range`) so you can inspect the source prose or re-sync if desired.

### Step 2 — Automatic Beat & Dialogue Extraction (`comics/extractor.py`)
Parses the selected TipTap JSON paragraphs deterministically into ordered **Comic Beats**:
- **Dialogue Detection:** Recognizes explicit inline Speaker Marks (if tagged in the editor) as well as standard quoted dialogue (`"…"`, `“…”`, Devanagari/Hindi quotes) with attribution heuristics (`Maya whispered, "..."` → matches Story Bible Character `Maya`!). Produces `speech`, `thought`, `shout`, or `whisper` bubbles linked to `speaker_character_id`.
- **Narration Extraction:** Non-dialogue prose condenses cleanly into crisp **Narration Caption Boxes** (with optional sentence splitting so no single panel is buried under a wall of text; warns if a panel exceeds comfortable comic word density, ~35–45 words/panel).
- **Action / Scene Change Beats:** Paragraph breaks, scene breaks, and location shifts automatically signal new panels or wider establishing panels.
- **Author Beat Review Sheet:** Before (or after) auto-pagination, a clean table lets the author tweak, shorten, split, merge, or delete beats quickly.

### Step 3 — Automatic Visual Pairing
For each beat, the auto-builder selects the best matching artwork from the Project Media Library in priority order:
1. Images explicitly tagged `panel-ready` or `storyboard` attached to that **Scene** (distributed sequentially across the scene's beats).
2. Other visuals attached to that **Scene's Gallery**.
3. Fallback visual suggestions from the **Speaker Character's Gallery** (for dialogue beats) or **Scene's Primary Environment Gallery** (for narration/establishing beats) — clearly marked as *"Suggested — click to swap or upload panel art"* so gaps are immediately obvious!
4. Each panel also stores a `visual_prompt_note` auto-populated from the scene's atmosphere + characters present, ready as an illustrator brief.

### Step 4 — Smart Automatic Page Layout (`comics/paginator.py`)
Groups beats into balanced **Comic Pages** according to `reading_direction` (`ltr` Western or `rtl` Manga) and `page_format` (`us_comic` 6.625×10.25", `manga_b5`, `a4`):
- **Built-in Panel Grid Templates (Normalized `0..1` coordinates):**
  - `splash_1` (full-page dramatic beat / chapter opener)
  - `duo_vertical` / `duo_horizontal` (2 large panels)
  - `trio_top_wide` / `trio_bottom_wide` (1 establishing wide panel + 2 action/dialogue panels)
  - `grid_2x2` (4 balanced panels)
  - `five_cinema` (1 wide establishing + 2×2 below)
  - `grid_3x2` (6 classic comic panels)
- **Layout Heuristics:**
  - Opening beat of a new location prefers a wide top establishing panel (`trio_top_wide` or `five_cinema`).
  - Dialogue-heavy beats get taller/wider panels with smart initial bubble placement (top-left/top-right in LTR, top-right/top-left in RTL) avoiding the image's `focal_x / focal_y` subject area so bubbles don't cover a character's face!
  - Respects image aspect ratio (landscape art → wide panel; portrait art → tall panel).

### Step 5 — Interactive Visual Comic Page Editor
Built with a fast HTML5/SVG hybrid canvas in Next.js:
- **Page Strip:** Reorder pages, add/delete pages, split/merge panels, switch page grid template with 1 click (existing art & bubbles re-flow smoothly).
- **Panel Controls:** Drag-and-drop any image from the Project Media Library sidebar onto a panel; pan & zoom to adjust framing (`crop_json`); toggle panel border style (solid, borderless bleed, jagged action).
- **Bubble & Caption Controls:**
  - Drag to move, corner handles to resize, drag the **bubble tail pointer** directly toward the speaking character's mouth!
  - Switch style: `Speech` (oval + tail), `Thought` (cloud + dots), `Shout` (spiky burst), `Whisper` (dashed outline), `Caption` (tinted rectangle), `SFX` (rotated display text with outline).
  - Double-click to edit comic lettering text directly; supports **English & Devanagari/Hindi** Unicode comic fonts (e.g., bundled open-source comic + Noto Sans Devanagari fonts).

### Step 6 — Crisp Server-Side Export & Pluggable Webtoon Mode
Server-side rendering guarantees identical, razor-sharp 300 DPI output regardless of the user's browser:
- **Classic Comic Exports:**
  - **Print/Digital PDF** (full bleed & margin options, crisp vector text + 300 DPI artwork)
  - **CBZ** (standard ZIP archive of numbered high-res PNG pages for comic readers)
  - **PNG Sequence** (ZIP of individual high-res page PNGs)
- **Pluggable Vertical Webtoon Strip Exporter:**
  - Because `ComicIssue → ComicPage → ComicPanel → PanelOverlay` stores panel art, crops, and bubbles as structured normalized data (not baked bitmaps!), a second layout exporter (`webtoon_strip`) simply stacks selected panels vertically at 800 px width with generous vertical pacing gutters and slices into webtoon-ready vertical PNG strips!
- **Devanagari / Unicode Shaping Guarantee:** Rendering uses **Pillow + `libraqm0` (HarfBuzz)** or **WeasyPrint/Pango** with bundled open-source Devanagari + Latin fonts — tested with golden visual regression tests in `just gate`!
