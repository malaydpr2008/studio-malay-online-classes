# ADR-0005 · Shared Project Media Library & Auth-Gated Private Serving

- **Status:** Accepted — amended by ADR-0011 (media kinds, no SVG, versions, regions, generation records; current tables: `docs/domain/05-media.md`).
- **Date:** 2026-11-20

## Context
Novels and comics frequently reuse the same character sheets, location paintings, and storyboards across Story Bible entries, Scenes, Timeline Events, and Comic Panels. Uploading private manuscript art directly into public static folders would leak unpublished creative work, while duplicating images per entity wastes disk space and breaks updates.

## Decision
Store every uploaded image once as a project-scoped `MediaAsset` on `/srv/hdd/media/studio-malay-online-classes/<project_id>/` (preserving the high-res original for 300 DPI comic export while generating `web` and `thumb` WebP derivatives via Celery + Pillow). Link assets polymorphically via `AssetAttachment` to any entity, scene, timeline event, or comic panel, with `focal_x`/`focal_y` subject hints and an `art_prompt_notes` field (keeping a clean seam for optional future local/BYOK image generation). Serve all media strictly behind Django `ProjectMember` authentication using Caddy internal redirects (`X-Accel-Redirect`).

## Consequences
- **Positive:** Zero file duplication, fast gallery loading via WebP thumbnails, crisp print-ready originals preserved for comics, strict privacy for unpublished artwork, and ₹0 external storage or AI API cost.
- **Trade-off:** Media requests hit Django for lightweight auth verification before Caddy streams the bytes; mitigated with short private browser cache headers (`Cache-Control: private, max-age=3600`).
