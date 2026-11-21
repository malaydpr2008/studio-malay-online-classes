# ADR-0007 · Unified Story Studio Subdomain (`studio.malayonlineclasses.in`)

- **Status:** Accepted — slice numbers below are historical (renumbered by ADR-0008): novel phase `000`–`013`, comics `014`–`016`, film `017`–`019`, AI node `020`, video `021`.
- **Date:** 2026-11-20

## Context
Capacity analysis on the home Ubuntu server (Intel Core i7-4770K 4C/8T, 30 GiB RAM, running live `malayonlineclasses.in` plus the 7 GiB `hc-gate` VM) shows safe headroom for 3–4 separate full-stack apps alongside the main site. Meanwhile, future creative mediums — specifically **Film / Screenplay & Storyboard** — share ~85% of the exact same core domain as **Novels** and **Comics**: the same Universe (`Project`), Story Bible (`world`), Shared Visual Media Library (`media_lib`), and Timeline Continuity Conflict Engine (`timeline`).

## Decision
1. Serve the application at **`https://studio.malayonlineclasses.in`** under the brand **Story Studio** (with runtime identifiers `studio_db`, `studio_user`, `studio-prod`, `/srv/hdd/media/studio-malay-online-classes/`).
2. Unify creative storytelling mediums as pluggable domain modules inside this single application — building **Novel Writing + Story Bible + Galleries + Timeline/Continuity + Exports (Slices `000`–`009`)** and **Collaboration + Comic Studio (Slices `010`–`012`)** first, while reserving a clean deferred seam for **Film / Screenplay, Breakdown, Stripboard, Storyboard & In-Browser Animatic (Slices `013`–`015`, `docs/11-film-and-screenplay.md`)** on top of the same shared core.
3. Keep unrelated domains (such as public education at `malayonlineclasses.in` or future non-story apps) in separate subdomain applications.

## Consequences
- **Positive:** Saves ~1.0–1.5 GiB RAM and an entire second stack/CI pipeline compared to deploying a separate film app; lets one Story Universe adapt seamlessly across Novel → Comic → Screenplay/Storyboard with zero duplicated Characters, Environments, Galleries, or Continuity rules; client-side `<canvas>` animatics respect Cloudflare Tunnel's no-video rule.
- **Trade-off:** None to the near-term roadmap — Film/Screenplay slices (`013`–`015`) remain strictly deferred until Novels and Comics are delivered (YAGNI).
