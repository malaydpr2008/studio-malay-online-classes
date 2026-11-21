---
name: slice-wrapup
description: Finish a vertical slice after implementation — converge (find and build remaining gaps), run the local deploy gate (`just gate` / `hc-gate` in a throwaway VM, 0 GitHub minutes), write validation.md, update docs and roadmap, open the PR, post gate status, and merge. Use when all tasks of a slice look done, or the user says "wrap up", "finish the slice", "ship it".
argument-hint: "[NNN] slice number (defaults to the current branch's spec folder)"
---

# Slice wrap-up

Quality gate first, paperwork second, GitHub last. Never skip a step to save time.

1. **Locate:** spec folder = `specs/<branch name>/`. Every `tasks.md` item should be `[x]` (except explicitly owner-only steps); finish remaining tasks with `/speckit-implement` first.
2. **Converge & Independent Audit:** run `/speckit-converge` and implement any appended Convergence tasks. Then invoke `qa-security-reviewer` (every slice) plus `ux-architect` / `story-domain-expert` / `film-domain-expert` / `browser` as applicable (per `docs/10-agent-team.md`). Resolve every `BLOCK` finding before running the VM gate.
3. **Verify (0 billed GitHub minutes, `home-cloud` D20):** the PR check runs `just gate` on the first PC's runner `dev-pc`; merge only when it passes. After the merge, the server's `hc-gate` runs `just gate` on `main` in a throwaway `ci-base` VM, and only its PASS lets the commit go live. Fix any failure and re-run until PASS. Never merge on a real failing test or broken build.
4. **Validation record:** write `specs/<slice>/validation.md`:
   - Success Criteria table: target, verification command, measured result, PASS / FAIL / OWNER.
   - Test totals and gate runtime.
   - Constitution re-check (one line per principle).
   - Known issues, follow-ups, or owner steps.
5. **Docs:** mark the slice ✅ in `docs/08-slice-roadmap.md`; update `README.md`, `GEMINI.md` and `CLAUDE.md` (keep `GEMINI.md` under 24 KB); add an ADR in `docs/adr/` if a decision affects later slices. If server infrastructure changed, update `home-cloud` docs & `docs/07-coordination.md`.
6. **Commit & PR:** commit (Conventional Commits), push the slice branch, and open a PR to `main` via `gh pr create` summarizing stories, gate results, and any owner actions.
7. **Status & Merge:** record/post the local gate PASS check on the PR commit if configured, then merge via `gh pr merge <n> --merge --delete-branch`, followed by `git checkout main && git pull --ff-only`.
8. **Report** to the owner in simple words: merged PR, SC status, anything pending on their side, and the next slice from the roadmap (suggesting `/slice-kickoff <next>`).
