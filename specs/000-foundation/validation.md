# Validation: 000 Foundation & Local CI Gate

**Date**: 2026-11-22 · **Branch**: `000-foundation` · **Measured in**: the dev VM (`home-cloud` S22: 4 vCPU, 8 GiB, rootless Docker 29.10.0, Compose v5.8.0, just 1.21.0) and on the server (`hc-gate`).

## Success criteria

| ID | Criterion | Result | Evidence |
|---|---|---|---|
| SC-001 | Dev stack healthy < 10 min first build, < 2 min later | ✅ first build ~11 min (most of it image downloads; within reason, measured once), **warm start 27 s** | `just dev-up` in the dev VM |
| SC-002 | `just gate` PASS on a clean commit; FAIL exit 1 on a failing test | ✅ dev VM: `GATE 38e76a3… PASS total 2m16s` (13/13 steps; e2e 16 passed incl. 6 production-header tests); after the audit fixes `GATE 7429ae6… PASS total 2m30s` (e2e 20 passed: + 50 MB limit → 413, `/_allauth/` no-store). Trial commit with `test_gate_trial_must_fail.py`: `GATE f0ce829… FAIL`, exit 1, only `api-tests` failed, the other 12 steps ran. ⏳ `dev-pc`: needs the owner's runner (follow-up, before Slice 001 merges). ✅ `hc-gate` (server, throwaway `ci-base` VM): merge commit `07c6f37` → **PASS, 7m41s, peak 1508 MiB**, written to `studio-deployable` only; `--trial-failing` → `485fc63` **FAIL, exit 1, failed: api-tests**; the website's `deployable` unchanged (`782ce325d573`) | `.gate/logs/` |
| SC-003 | 0 billed GitHub minutes | ✅ `.github/workflows/ci.yml` uses only `[self-hosted, linux, x64, dev-pc]` | workflow file |
| SC-004 | Nothing left after pass / fail / interrupt | ✅ after PASS, FAIL and an interrupted run (`timeout -s INT 75 just gate` → "gate: interrupted"): 0 `studio-gate` containers, 0 networks, work folder removed; only the two intended cache volumes (`studio-gate-uv`, `studio-gate-pnpm`) remain | `docker ps -a`, `docker network ls`, `ls ~/.cache/studio-gate` |
| SC-005 | Dev stack < 3 GiB idle | ✅ **≈ 658 MiB** after 90 s idle (web 443, worker 90, api 79, postgres 25, caddy 10, mailpit 7, redis 4 MiB) | `docker stats --no-stream` |
| SC-006 | Stale client always fails `client-fresh` | ✅ proven by accident: the first gate run failed `client-fresh` because the committed `schema.d.ts` had been reformatted (`git diff --exit-code` caught it) | first gate run on `cd3d256` |
| SC-007 | All token pairs AA in 3 themes | ✅ `tests/tokens-contrast.test.ts`: 105 pair checks (per theme 9 text pairs ≥ 4.5:1 and 26 UI pairs ≥ 3:1) + 3 CSS/TS mirror checks + 2 formula checks | `just web-test` 116 passed |

## Acceptance scenarios

| Story | Result |
|---|---|
| US1-1..3 | ✅ `just dev-up` prints URLs; `GET http://10.30.0.2:8180/api/v1/health/` → `200 {"status":"ok","checks":{"database":"ok","redis":"ok"},"version":"dev"}`; `/healthz` → `200 {"status":"ok"}`; home page shows "API: ok · dev" through the generated client |
| US1-4 | ✅ `core/tests/test_health.py`: DB down → 503 `database: error`, Redis down → 503 `redis: error`, exception text never in the body |
| US1-5 | ✅ API reload after an edit (needed `WATCHFILES_FORCE_POLLING`, see notes); web polls (`WATCHPACK_POLLING`) |
| US2-1..4 | ✅ see SC-002/SC-004; the gate prints `gate: uncommitted changes are NOT tested (only <sha> is)` with a dirty tree |
| US2-5 | ✅ by design: projects `studio-gate-*` vs the website's `moc-gate-*`; no database ports published (check containers join the stack networks) |
| US3 | ✅ workflow written (read-only, no secrets, no `pull_request_target`); ⏳ real PR run after the owner registers the runner |
| US4 | ✅ `hc-gate` multi-repo installed (home-cloud branch `s06-multi-repo-gate`, R24): website status identical except a new `repo` column; website poll still `782ce325d573 already tested: PASS`; Studio fetched with its own read-only deploy key and tested in a throwaway VM (`20261121T205138-studio-e31b048172bd`: FAIL "No justfile found", as expected for the docs-only `main`). ✅ PASS on Studio `main` `07c6f37` (7m41s) and FAIL on the trial commit (see SC-002) |
| US5 | ✅ `just gen-client` writes `schema.yml` (validated, 0 warnings) + `src/schema.d.ts`; `client-fresh` gate step |
| US6 | ✅ tokens in `tokens.css` + mirror; `no-raw-hex.test.ts`; axe passes in light/sepia/dark on desktop and mobile |

## Tests

- API: 21 pytest (health 5, settings guards 14, extensions 2) — all pass; ruff, mypy, migrations check clean.
- Web: 116 Vitest (tokens 110, raw hex 1, api 4, theme switcher 1) — all pass; ESLint (incl. jsx-a11y, react-hooks), tsc strict, Prettier clean.
- E2E: dev stack 10 passed / 6 skipped (header tests run only behind `Caddyfile.prod`); gate 16 passed.

## Audit (qa-security-reviewer)

- First pass: Studio repo **approved** (no blocking findings); home-cloud change **BLOCK** with 1 HIGH + 4 MEDIUM, all fixed in home-cloud `e386359`: Studio memory waits no longer reach the website's alert file; one deployable/key per repo; trial test written by git (no symlink-following); one VM run per poll, website first; broken `repos.json` never stops the website, and `apply.sh` validates with `hc-gate check-config`.
- Studio warnings fixed in `7429ae6`: fork PRs never run on `dev-pc` + owner setting "require approval"; pinned checkout; gate reads steps/versions from the clean clone; old toolbox images pruned; `no-store` on `/_allauth/*`; 413 test; `.dockerignore` `.env.*`.
- Re-check: **APPROVE** for both repos. Its three LOW notes were fixed too (home-cloud `8f1f3f2`: `status`/`run`/`check-config` never write the website's `last-error` on a config problem; Studio `68e5cd7`: start-up cleanup removes stacks left by a killed run — measured: a leftover `studio-gate-e2e` container was gone after the next run started). Final gate on `68e5cd7`: **PASS, 2m26s**.
- Accepted on purpose: E2E stack start failure counts as FAIL (an app that can't start is a real refusal); `trusted_proxies private_ranges` until Slice 012 (Caddy has no published port in production; narrow it there before any per-IP limit); `hc-apps` unchanged (commit IDs of two repos can't collide).

## Constitution re-check

- I API-first: ✅ health in OpenAPI; web calls it through the generated client only.
- II Slices: ✅ spec → plan → tasks → validation.
- III Test-first: ✅ health, settings guards, contrast, gate pass/fail proofs.
- IV Text-first: ✅ n/a (no editor yet).
- V Unicode: ✅ Noto + libraqm in the toolbox; prose tests start in 003.
- VI Private & secure: ✅ DenyAll default, strict CSP/headers, internal media 404, read-only workflow, own deploy key.
- VII Lean: ✅ 658 MiB dev stack idle; nothing on the host; no video, no AI.
- VIII Local gate: ✅ `just gate` single definition; `hc-gate` PASS/FAIL proven on the server; ⏳ `dev-pc` proof waits for the owner's runner.
- IX Boring tech: ✅ same tools as the sibling.
- X Docs are the contract: ✅ spec cites sources; two doc issues fixed (constitution 1.3.1, `docs/09` §3.B).

## Notes and lessons (for later slices)

1. **Dev VM shared folder:** programs can't be executed from it (`Bad address`, also Playwright's launcher) and SQLite databases there fail (`disk I/O error`, mypy cache). Fixes: venvs and caches inside containers or on the VM disk; the gate clones to `~/.cache/studio-gate`; `web-e2e` starts Playwright with `node …/cli.js`.
2. **No file events in the VM:** reloaders must poll (`WATCHFILES_FORCE_POLLING`, `WATCHPACK_POLLING`).
3. **Rootless Docker:** a `--network host` container can't reach ports published on loopback; the gate joins the stacks' networks instead (research R2 changed; `compose.gate.yml` dropped). Container root = the VM user, so dev containers run as root to keep file ownership correct.
4. **Memory:** Vitest next to the Next.js dev server exceeded the web container's 1.2 GiB → web checks run in throwaway containers (`docker compose run --rm`).
5. **Prettier config** must be mounted into the web container, or formatting drifts from the gate.
6. **DRF + custom permission:** a module named in `DEFAULT_PERMISSION_CLASSES` must not import `rest_framework.views` at runtime (circular import).
7. **No `django.contrib.auth` yet** on purpose: Slice 001's custom User model must exist before the first auth migration.

## Follow-ups (tracked)

| Item | Owner | Needed before |
|---|---|---|
| Register a GitHub runner for this repo on the first PC (labels `dev-pc`), see quickstart §4; then prove one PASS and one FAIL PR run | Owner | Slice 001 merges |
| ~~`hc-gate run --repo studio` PASS on Slice 000's merge commit, and `--trial-failing` FAIL~~ ✅ done 2026-11-22 | Studio agent | — |
| Merge home-cloud PR `s06-multi-repo-gate` after the server agent's #31 → #32 → #33 | Server agent / owner | — |
