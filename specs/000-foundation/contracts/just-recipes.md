# Contract: `justfile` recipes (fixed names — later slices and agents rely on them)

All recipes except `gate` run **inside the dev VM** (`sudo hc-dev exec studio-malay-online-classes -- just <recipe>`). `gate` needs only Docker, git and just (dev VM, `dev-pc`, `ci-base`).

| Recipe | Does | Slice |
|---|---|---|
| `default` | `just --list` | 000 |
| `dev-up` | Build + start `compose.dev.yml` (`-p studio-dev`), wait healthy, print URLs | 000 |
| `dev-down` | Stop the dev stack | 000 |
| `dev-restart` | Restart web/api/worker after a branch switch | 000 |
| `ps` | Service status | 000 |
| `logs svc="api"` | Follow one service's logs | 000 |
| `migrate` | `manage.py migrate` in the api container | 000 |
| `makemigrations app=""` | `manage.py makemigrations <app>` | 000 |
| `shell` | Django shell in the api container | 000 |
| `api-test *args` | `uv run pytest` in the api container (args passed through) | 000 |
| `api-lint` | ruff check + ruff format --check + mypy | 000 |
| `api-format` | ruff format + ruff check --fix | 000 |
| `migrations-check` | `makemigrations --check --dry-run` | 000 |
| `schema` | Export OpenAPI to `packages/api-client/schema.yml` (validate, fail on warn) | 000 |
| `gen-client` | `schema` then `pnpm --filter @studio/api-client generate` | 000 |
| `web-lint` | eslint + prettier check + typecheck | 000 |
| `web-test` | vitest run | 000 |
| `web-e2e` | Playwright against the running dev stack | 000 |
| `seed-golden` | Prints `nothing to seed until Slice 001` (exit 0) | 000 → real in 001 |
| `gate` | `bash scripts/gate/gate.sh` | 000 |

Environment overrides for `gate`: `GATE_HTTP_PORT` (8090) and `GATE_MAILPIT_PORT` (8035) for the CI stack's loopback ports; `GATE_WORK_DIR` (default `~/.cache/studio-gate`) for the clone.
Web checks (`web-lint`, `web-test`, `web-format`, `gen-client`) run in a throwaway web container (`docker compose run --rm`), not next to the dev server, which would exceed its memory limit.
