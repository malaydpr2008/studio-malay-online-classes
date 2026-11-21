# ADR-0013 · Adaptation Script Layer, Deterministic Auto-Layout, and Server-Side Lettering

- **Status:** Accepted
- **Date:** 2026-11-22
- **Amends:** ADR-0006

## Context
The owner wants comics built automatically from stories, their media and a script, without arranging panels by hand, and wants comics to double as storyboards for films. The first plan went straight from prose to panels with an unsaved "beat review sheet", so edits were lost on re-runs, and the canvas and the exporter could wrap balloon text differently.

## Decision
1. A saved, editable **`AdaptationScript`** (script beats + lines) sits between prose and pages. Comics read it now; film storyboards will read the same table later.
2. Extraction, visual matching (timeline- and look-aware) and page layout (dynamic programming over a template library) are **deterministic** and **respect locks** on beats, pages, panels and overlays.
3. **The server fits all balloon text** (Pillow + Raqm/HarfBuzz) and stores the lines; the canvas and every export draw exactly those lines with the same font files.
4. One exporter (Pillow raster at 300 DPI → PNG/CBZ/PDF via `img2pdf`/Webtoon strips), so outputs never drift from each other.

## Consequences
- Re-running automation is safe; manual fixes survive.
- The canvas calls a `fit` endpoint after text edits (debounced); small latency is acceptable.
- PDF text is raster (300 DPI), which is fine for print comics; vector text is not a goal.
