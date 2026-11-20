# Novel App (`novel.malayonlineclasses.in`) — Agent Guide (Gemini / Antigravity)

Subdomain application for `https://novel.malayonlineclasses.in` (`malaydpr2008/novel-malay-online-classes`), developed on the home Ubuntu 26.04 server alongside `home-cloud` and `malay-online-classes`.

The project constitution lives at `.specify/memory/constitution.md` (to be finalized during planning) and wins over everything else. Keep `GEMINI.md` (strictly under 24 KB) and `CLAUDE.md` in sync.

## Current status (2026-11-20)
- **Phase:** Repository & Spec Kit workflow initialized; ready for **Planning & Architecture**.
- **Slice 0 (next after planning):** Walking skeleton + `just gate` + multi-repo `hc-gate` integration on `home-cloud` (proved green before Feature Slice 1).

## Read before touching
| Area | Doc |
|---|---|
| Constitution & non-negotiable rules | `.specify/memory/constitution.md` |
| Architecture, domain, roadmap, ops | `docs/` (created during planning) |
| Server infrastructure, Cloudflare Tunnel, PostgreSQL, `hc-gate` | `/home/malay-dixit/AI_Lab/home-cloud/docs/07-coordination.md` |
| Measured results / known issues | `specs/*/validation.md` |

## Workflow & Skills (automatic, don't wait to be asked)
1. Work slice by slice with **GitHub Spec Kit**: specs live in `specs/NNN-name/`, branch = `NNN-name`. Open a PR to `main` and merge only after the local gate passes.
2. Skills in `.agents/skills/` (mirrored in `.claude/skills/`):
   - `/speckit-constitution`: establish or update `.specify/memory/constitution.md`.
   - `/slice-kickoff NNN`: run `specify → clarify → plan → checklist → tasks → analyze`, wait for approval, then implement story by story.
   - `/slice-wrapup`: `converge` → local gate (`just gate` / `hc-gate`) → `validation.md` → docs → PR → merge.
   - `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-checklist`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-implement`, `/speckit-converge`.

## CI & Development Policy
- **Local CI only (0 GitHub Actions minutes):** Do not rely on GitHub-hosted runners. Every check runs locally via `just gate` inside an isolated throwaway Incus VM (`ci-base` / `br-ci`) via `hc-gate`, sharing the server's single-run lock and low CPU/disk priority so live `https://malayonlineclasses.in` is never impacted.
- **Keep the Ubuntu host clean:** Heavy dev toolchains and Docker run inside Incus VMs, not directly on the production host.
- **No paid services / no credit card** unless explicitly approved by the owner.
- **Secrets:** Never commit `.env` files, keys, or tokens. Production secrets live only on the server (mode 600).
- **Simple words** in every report to the owner. Ask before anything that costs money, needs a card, exposes a new public endpoint, or deletes data.
- **GitHub:** Conventional Commits, small PRs to `main`, permanent `gh` OAuth auth configured for `malaydpr2008`.
