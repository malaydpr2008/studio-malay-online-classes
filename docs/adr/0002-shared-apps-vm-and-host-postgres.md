# ADR-0002 · Shared `apps` VM + Dedicated Host PostgreSQL Database (`studio_db`)

- **Status:** Accepted
- **Date:** 2026-11-20

## Context
The Ubuntu 26.04 `home-cloud` server has 30 GiB RAM total, running native PostgreSQL 17, the `apps` VM (12 GiB RAM hosting live `malayonlineclasses.in`), and on-demand 7 GiB `hc-gate` throwaway CI VMs. Adding a second dedicated VM for `studio.malayonlineclasses.in` would add ~1 GiB of OS/Docker overhead plus a second `cloudflared` tunnel and squeeze peak RAM when `hc-gate` runs.

## Decision
Run `studio-malay-online-classes` as an isolated Docker Compose project (`studio-prod`) inside the existing **`apps` VM** (`10.10.0.10`), backed by its own least-privilege database (`studio_db`, role `studio_user`) on the host's native PostgreSQL 17 (`10.10.0.1:5432`), its own HDD media folder (`/srv/hdd/media/studio-malay-online-classes/`), and a second hostname (`studio.malayonlineclasses.in`) on the existing Cloudflare Tunnel (`moc-prod`) via a shared Docker edge network (`hc-edge-net`).

## Consequences
- **Positive:** Saves ~1 GiB RAM, avoids managing a second VM & second Cloudflare Tunnel, gets automatic `pgBackRest` PITR + `restic` backups immediately, and keeps containers, env files, media folders, and databases strictly isolated from `malay-online-classes`.
- **Trade-off:** Both apps share one Docker daemon inside `apps`; mitigated by strict Compose memory limits (`studio-prod` capped at ~2 GiB total), independent deploy scripts, and clean portability to move `studio-prod` to its own VM or AWS anytime with zero code changes.
