# Novel Studio (`novel.malayonlineclasses.in`)

A self-hosted, professional novel-writing, worldbuilding, timeline-continuity, and visual-storytelling studio — designed to take a story from initial outline and text-first Story Bible with visual galleries, through conflict-free timeline plotting and full-length drafting, all the way to publisher-ready book exports and automated comic page creation.

## Status
- **Phase:** Architecture, constitution, and vertical slice roadmap complete (**Planning ✅**).
- **Next:** Slice `000` — Foundation & Local CI Gate (`just gate` + multi-repo `hc-gate`).

## Architecture & Planning Docs
| Document | Covers |
|---|---|
| [Constitution](.specify/memory/constitution.md) | Non-negotiable engineering, privacy, Unicode, and local-CI principles (I–IX) |
| [00 · Vision & Scope](docs/00-vision.md) | Mission, personas, full scope, success metrics |
| [01 · Architecture](docs/01-architecture.md) | Next.js 16 + Django 5.2/DRF + PostgreSQL 17 + Celery + Caddy, RAM budget, AWS portability |
| [02 · Novel Writing & Outliner](docs/02-novel-writing-and-outliner.md) | Series/Book/Part/Chapter/Scene hierarchy, Binder, Outliner, Corkboard, TipTap Editor, Snapshots |
| [03 · Domain Model](docs/03-domain-model.md) | Complete PostgreSQL 17 schema & ER diagram across all modules |
| [04 · Story Bible & Galleries](docs/04-story-bible-and-galleries.md) | Characters, Hierarchical Locations + Travel Routes, Unique Items, Factions, Lore, Shared Media Library |
| [05 · Timeline & Continuity Engine](docs/05-timeline-and-continuity-engine.md) | 4 Story-Time modes, bidirectional Scene sync, Swimlanes, and 5 deterministic conflict rules |
| [06 · Comic Creator (Final Phase)](docs/06-comic-creator.md) | Auto beat extraction from Finalized prose, visual matching, smart page layout, Canvas Editor, PDF/CBZ/PNG/Webtoon |
| [07 · UI & Information Architecture](docs/07-ui-and-information-architecture.md) | Routes, 3-pane studio shell, Light/Sepia/Dark tokens, typography, shortcuts |
| [08 · Vertical Slice Roadmap](docs/08-slice-roadmap.md) | Dependency-ordered delivery plan (Slices `000`–`012`) |
| [09 · Operations](docs/09-ops.md) | Shared `apps` VM deployment, `novel_db`, `/srv/hdd` backups, Cloudflare Tunnel, local `hc-gate` CI |
| [10 · Agent Team Playbook](docs/10-agent-team.md) | 1 Lead Coordinator + 6 specialized subagents (Antigravity plugin + Claude Code mirror) |
| [ADRs](docs/adr/) | Architecture Decision Records (`0001`–`0006`) |

## Workflow
Built slice by slice with **GitHub Spec Kit** (`.specify/`, `.agents/skills/`, `.claude/skills/`):
1. Kick off a slice: `/slice-kickoff 000`
2. Implement story by story after spec/plan approval: `/speckit-implement`
3. Verify locally via `just gate` (`hc-gate`, 0 GitHub Actions minutes) and ship: `/slice-wrapup`
