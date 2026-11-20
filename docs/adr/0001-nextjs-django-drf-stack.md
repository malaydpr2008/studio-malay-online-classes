# ADR-0001 · Next.js 16 + Django 5.2 / DRF (No Wagtail) Monorepo

- **Status:** Accepted
- **Date:** 2026-11-20

## Context
`studio.malayonlineclasses.in` requires a rich interactive desktop-class web studio (TipTap prose editor, Outliner, Corkboard, Swimlane Timeline canvas, Comic Page canvas) paired with a rigorous domain backend (multi-tenant ownership, deterministic Continuity Conflict Engine with graph shortest-path travel times, Unicode/Devanagari PDF/DOCX/EPUB export, and high-res 300 DPI Comic rendering), all staying within ≤ 1.5 GiB steady-state RAM on `home-cloud`.

## Decision
Use a pnpm + uv monorepo with **Next.js 16** (App Router, strict TypeScript, Tailwind v4, TipTap, HTML5/SVG canvas) for `apps/web`, **Django 5.2 + DRF + drf-spectacular + Celery** (explicitly **without** Wagtail) for `apps/api`, and a generated OpenAPI client in `packages/api-client`.

## Consequences
- **Positive:** Matches `malay-online-classes` tooling, auth (`django-allauth` headless + 2FA), OpenAPI client generation, and `just gate` discipline. Unlocks mature, zero-cost Python libraries (`python-docx`, `ebooklib`, `WeasyPrint` with HarfBuzz/Pango, `Pillow` + `libraqm0`) for flawless English + Devanagari book/comic rendering and clean unit-tested continuity algorithms. Dropping Wagtail and ML search keeps steady-state RAM around ~650 MiB idle (≤ 1.5 GiB active).
- **Trade-off:** Two runtimes (Node + Python) instead of one; mitigated because both run cleanly in Docker Compose and match our existing `home-cloud` skill set.
