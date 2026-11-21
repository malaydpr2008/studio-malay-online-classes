# Research: Foundation & Local CI Gate

Each decision: what, why, alternatives rejected.

## R1 · Copy the sibling's gate design
- **Decision:** `scripts/gate/gate.sh` + `steps.sh` with the same flow as `malay-online-classes` (clone HEAD → toolbox image → throwaway services → steps → summary `GATE <sha> PASS|FAIL` → cleanup; exit 0/1/2).
- **Why:** `hc-gate` already parses exactly this summary line and exit codes (`interpret()` in `home-cloud/infra/gate/bin/hc-gate`); the design survived 3 weeks of real runs.
- **Rejected:** GitHub-Actions-only multi-job workflow (would duplicate the CI definition, Constitution VIII).

## R2 · Separate names and ports from the sibling
- **Decision:** projects `studio-gate-svc` / `studio-gate-e2e`; image `studio-gate:<sha12>`; volumes `studio-gate-uv`, `studio-gate-pnpm`. Check containers join the stacks' networks (`studio-gate-svc_default`, `studio-gate-e2e_default`) and use service names, so no database ports are published; the CI stack publishes only web 8090 and Mailpit 8035 on loopback (for looking). Dev stack project `studio-dev`, HTTP port 8180, Mailpit 8125.
- **Why:** `dev-pc` runs both repos' PR checks (R23) and the dev VM may run both dev stacks.
- **Changed during implementation (2026-11-22):** the first design published Postgres/Redis on loopback (25432/26379) like the sibling, with `compose.gate.yml`. With rootless Docker in the dev VM, a `--network host` container can't reach those ports, so the gate now joins the compose networks instead; `compose.gate.yml` was removed.

## R3 · Gate steps
- **Decision:** `router-config, api-lint, api-types, api-migrations, api-tests, api-schema, web-lint, web-format, web-types, web-unit, web-build, client-fresh, e2e`.
- **Why:** exactly `docs/09-ops.md` §3.B; `router-config` = `caddy validate` on both Caddyfiles (sibling lesson: a broken Caddyfile only shows at deploy otherwise).
- **Rejected:** sibling's `parity` step (Studio's workflow has one job that runs `just gate`; nothing can drift); `i18n` (UI is English only).

## R4 · Toolbox contents
- **Decision:** base `mcr.microsoft.com/playwright:v<lockfile version>-noble`; Node 24.18.0 verified by SHA-256; pnpm from `packageManager`; uv 0.11; Python 3.13; `libraqm0`, `fonts-noto-core`, `git`, `curl`; Caddy binary; Docker CLI + compose plugin (e2e step only gets the socket).
- **Why:** same pins as the dev VM (S22 measured versions); Devanagari shaping libraries present from day one so 011/015 only add tests.
- **Rejected:** ffmpeg, Google Chrome, ML model (no video/AI — ADR-0011).

## R5 · Workflow on `dev-pc`
- **Decision:** one job `gate`, labels `[self-hosted, linux, x64, dev-pc]`, `permissions: contents: read`, triggers `pull_request` (opened/synchronize/reopened), `push` to `main`, `workflow_dispatch`; `concurrency: ci-${{ github.head_ref || github.ref_name }}`, cancel in progress; `timeout-minutes: 60`.
- **Why:** ADR-0003 Amendment; D16 (no secrets); identical labels to the sibling so the same runner machine can serve both repos once the owner registers a runner for this repo.
- **Note:** a GitHub runner is registered per repo (personal account, no org). The owner registers a second runner on the same WSL distro or a second distro; see quickstart §4. Jobs of both repos may then run in parallel → R2's separate ports are required.

## R6 · Health check shape
- **Decision:** `{"status":"ok|error","checks":{"database":"ok|error","redis":"ok|error"},"version":"<APP_VERSION>"}`; 200/503; 2 s timeouts; never exception text.
- **Why:** `home-cloud` Contract health row; `hc-watch` only needs the status code.

## R7 · Settings safety
- **Decision:** `config/settings/prod.py` raises `ImproperlyConfigured` on: `DEBUG=True`; `SECRET_KEY` shorter than 50 chars or containing `ci-only`/`insecure`; `DATABASE_URL` without `sslmode=require`; `ALLOWED_HOSTS` containing `*`; email backend not SMTP. Tests import prod settings with bad env and expect the error.
- **Why:** `docs/09-ops.md` §5 checklist.

## R8 · Tokens and contrast
- **Decision:** `tokens.css` holds three theme blocks; `tokens.ts` mirrors the values for tests (a test asserts the two files agree by parsing the CSS). Pairs: text-primary/bg-paper, text-primary/bg-canvas, text-primary/bg-panel, text-muted/bg-paper, text-muted/bg-panel, accent-ink/bg-paper (4.5:1); border-subtle/bg-paper, focus-ring/bg-paper, status-*/bg-paper, conflict-*/bg-paper (3:1 UI).
- **Why:** `docs/07` §5; one source (CSS) with a checked mirror avoids drift.

## R9 · `hc-gate` multi-repo
- **Decision:** `infra/gate/repos.json` (installed to `/usr/local/lib/home-cloud/gate/repos.json`):
  ```json
  {"app":    {"url": "git@github.com:malaydpr2008/malay-online-classes.git", "key": "/etc/home-cloud/gate-deploy-key", "deployable": "/var/lib/home-cloud/deployable", "trial_test": "apps/api/core/tests/test_gate_trial_must_fail.py"},
   "studio": {"url": "git@github.com:malaydpr2008/studio-malay-online-classes.git", "key": "/etc/home-cloud/gate-deploy-key-studio", "deployable": "/var/lib/home-cloud/studio-deployable", "trial_test": "apps/api/core/tests/test_gate_trial_must_fail.py"}}
  ```
  Per repo: mirror `/var/lib/home-cloud/gate/<repo>.git` (app keeps `app.git`), state `state.json` (app) / `state-<repo>.json`; run id `<utc>-<repo>-<sha12>` (app keeps the old form so S11 and history are unchanged); `gate.log` entries get `"repo"`. `poll` loops repos in file order under one lock, at most one test per repo per poll. `status` shows every repo. `--repo` on `run`, default `app`.
- **Why:** owner's decision (Clarifications); smallest change that keeps app behaviour byte-identical in state and deploy files.
- **Rejected:** a second `hc-gate` copy/service for Studio (two locks, double maintenance).
