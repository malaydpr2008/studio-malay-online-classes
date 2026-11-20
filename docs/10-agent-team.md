# 10 · Specialized Agent Team Playbook

Story Studio is built by **1 Lead Coordinator + 7 Non-Overlapping Specialist Subagents** (4 strictly read-only advisors/auditors + 3 write-enabled engineers, plus Antigravity's built-in `browser` and `research` helpers). The exact same 7 specialists are packaged for both:
- **Antigravity (Gemini):** `.agents/plugins/novel-team/` (`plugin.json` + `agents/*.md`, also registered via `/home/malay-dixit/AI_Lab/.agents/plugins.json`)
- **Claude Code:** `.claude/agents/*.md`

## Team Roster & Exclusive File Ownership

| Role | Name | Access | Owns Exclusively | Never Touches |
|---|---|---|---|---|
| **Lead / Docs / Git** | **Main Session** | Full | `docs/`, `specs/`, `GEMINI.md`, `CLAUDE.md`, `README.md`, Git/PRs/merges | Delegates deep layer code cleanly to specialists |
| **1. Novel & Comic Craft** | `story-domain-expert` | Read-only | Advisory only *(Novel & Comic slices `002`–`008`, `011`–`012`)* | Never writes code; skipped on `000`, `001`, `009`, `010`, `013`–`015` |
| **2. Film & Screenplay Craft** | `film-domain-expert` | Read-only | Advisory only *(Film Phase 3 slices `013`–`015` & Film docs)* | Never writes code; skipped on Novel/Comic/infra slices (`000`–`012`) |
| **3. UX & Visual Planner** | `ux-architect` | Read-only | UI specs & pass/fail UI/a11y audits | Never writes code |
| **4. Backend & Domain** | `backend-engineer` | Read/Write + Shell | `apps/api/**`, `packages/api-client/schema.yml` | `apps/web/**`, `infra/**`, `scripts/**` |
| **5. Frontend Studio** | `frontend-engineer` | Read/Write + Shell | `apps/web/**`, regenerated `packages/api-client/**` | `apps/api/**`, `infra/**`, `scripts/gate/**` |
| **6. Ops & Local CI** | `ops-gate-engineer` | Read/Write + Shell | `infra/**`, `scripts/**`, `justfile`, coordinated `home-cloud/infra/**` | App domain logic inside `apps/api/` or `apps/web/` |
| **7. QA & Security Audit** | `qa-security-reviewer` | Strictly Read-only | Adversarial review (`APPROVE` / `BLOCK` verdict) | Never writes code |

*(Built-in helpers `browser` and `research` are reused directly for live visual UI verification and broad read-only lookups rather than duplicated.)*

## Per-Slice Delegation Matrix

| Slice | Planning Advisors | Implementation Owners | Pre-Gate Verification |
|---|---|---|---|
| `000` Foundation & Local CI | — | `ops-gate-engineer` (lead) + `backend-engineer` + `frontend-engineer` | `qa-security-reviewer` → `hc-gate` |
| `001` Auth & Projects | `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `browser` → `hc-gate` |
| `002` Hierarchy, Binder, Outliner | `story-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `ux-architect` + `browser` → `hc-gate` |
| `003` TipTap Editor, Beats, Snapshots | `story-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `story-domain-expert` + `browser` → `hc-gate` |
| `004` Story Bible | `story-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `ux-architect` → `hc-gate` |
| `005` Shared Media Library & Galleries | `story-domain-expert` + `ux-architect` | `backend-engineer` + `ops-gate-engineer` (Caddy `X-Accel-Redirect`) → `frontend-engineer` | `qa-security-reviewer` + `browser` → `hc-gate` |
| `006` Timeline Editor & Swimlanes | `story-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `story-domain-expert` + `browser` → `hc-gate` |
| `007` Continuity Conflict Engine | `story-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `story-domain-expert` → `hc-gate` |
| `008` Exports & Project ZIP | `story-domain-expert` | `ops-gate-engineer` (WeasyPrint/Noto pkgs) + `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `story-domain-expert` → `hc-gate` |
| `009` Production Ops on `home-cloud` | — | `ops-gate-engineer` (lead) | `qa-security-reviewer` + live restore/smoke checks |
| `010` Collaboration & Roles | `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` → `hc-gate` |
| `011` Comic I — Auto-Beats & Pages | `story-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `story-domain-expert` → `hc-gate` |
| `012` Comic II — Canvas & Exports | `story-domain-expert` + `ux-architect` | `ops-gate-engineer` (fonts/Raqm) + `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `story-domain-expert` + `browser` → `hc-gate` |
| `013` Film I — Screenplay & Adapter *(deferred)* | `film-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `film-domain-expert` → `hc-gate` |
| `014` Film II — Breakdown, Continuity & Stripboard *(deferred)* | `film-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `film-domain-expert` → `hc-gate` |
| `015` Film III — Storyboard, Animatic & Prompts *(deferred)* | `film-domain-expert` + `ux-architect` | `backend-engineer` → `frontend-engineer` | `qa-security-reviewer` + `film-domain-expert` + `browser` → `hc-gate` |

## Handoff & Parallelism Rules
1. **Contract-first handoff:** `backend-engineer` locks `packages/api-client/schema.yml` + passing `pytest` before `frontend-engineer` runs `just gen-client` and integrates real endpoints (frontend may scaffold UI shells in parallel from the `ux-architect` spec).
2. **Execution mode:**
   - Default to `invoke_subagent` for focused single-specialist delegation (low token overhead).
   - Use `/teamwork` (`swarm` with `workspace: "share"`) on heavy parallel slices (`004`, `006–007`, `011–012`) whenever two write-enabled specialists work concurrently.
3. **Never skip the independent audit:** `qa-security-reviewer` runs **before** every `hc-gate` throwaway VM run so subtle security, continuity, or Devanagari defects are caught in seconds rather than after a full VM cycle.
4. **Live documentation stays with the Lead:** Only the Main Coordinator updates `docs/08-slice-roadmap.md`, `specs/NNN-*/validation.md`, `GEMINI.md`, `CLAUDE.md`, and merges PRs.
