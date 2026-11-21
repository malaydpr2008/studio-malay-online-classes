# ADR-0006 · Structured Comic Pipeline Built on Finalized Prose (Final Phase)

- **Status:** Accepted — amended by ADR-0013 (saved adaptation script, server lettering, single Pillow exporter). Slice numbers below are historical; current slices 014–016.
- **Date:** 2026-11-20

## Context
The Comic Creator is planned as the final roadmap milestone (Slices 011–012), yet it must transform finalized novel scenes and attached visuals into editable multi-panel comic pages automatically — without forcing a data-model rewrite later and while supporting both classic print/digital comic pages (English & Devanagari) and future vertical Webtoon strips.

## Decision
1. Store scene prose as structured TipTap ProseMirror JSON (with an optional non-intrusive Dialogue Speaker mark) and track scene readiness via the `status` pipeline (`idea → outline → first_draft → revised → finalized`), plus store focal-point hints (`focal_x/focal_y`) on every `MediaAsset`.
2. Model comics as normalized vector/layout records (`ComicIssue → ComicPage → ComicPanel → PanelOverlay` with `0..1` panel/bubble coordinates), never baking text onto bitmaps until export time.
3. Render final exports (300 DPI PDF, CBZ, PNG, and pluggable Vertical Webtoon Strip) server-side in Celery using `Pillow` + `libraqm0` (HarfBuzz) / `WeasyPrint` with bundled Latin + Devanagari comic fonts.

## Consequences
- **Positive:** Zero schema rework when Slices 011–012 begin; original novel prose stays untouched when adapted into comics; normalized panel/overlay geometry allows 1-click template switching and pluggable Webtoon strip export; server-side rendering guarantees identical, properly shaped Devanagari lettering on every export.
- **Trade-off:** Requires keeping the TipTap JSON schema cleanly versioned and maintaining an SVG/HTML5 interactive canvas on the frontend in Slice 012.
