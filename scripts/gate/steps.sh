# Gate steps (docs/09-ops.md §3.B; specs/000-foundation research R3). Sourced by scripts/gate/gate.sh.
# Each entry is "name|command". Commands run inside the toolbox (infra/docker/gate/Dockerfile) with the clean
# clone as the working directory. `e2e` is special: gate.sh starts compose.ci.yml on the gate machine first
# (GATE_E2E_UP) and seeds the E2E users and golden universe into it (GATE_E2E_SEED).
# client-fresh also exports allauth's headless spec (packages/api-client/auth.json, Prettier-formatted like
# `just gen-client`) and fails on drift or on generated files that were never committed.
# The PR workflow (.github/workflows/ci.yml) runs `just gate` itself, so there is nothing to keep in parity.
# shellcheck disable=SC2034  # GATE_STEPS and GATE_E2E_* are read by gate.sh
GATE_STEPS=(
  "router-config|sh scripts/check-router.sh"
  "api-lint|cd apps/api && uv run ruff check . && uv run ruff format --check ."
  "api-types|cd apps/api && uv run mypy ."
  "api-migrations|cd apps/api && uv run python manage.py makemigrations --check --dry-run"
  "api-tests|cd apps/api && uv run pytest"
  "api-schema|cd apps/api && uv run python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yml"
  "web-lint|pnpm --filter web lint"
  "web-format|pnpm exec prettier --check \"apps/web/**/*.{ts,tsx,mjs,json,css}\" \"packages/api-client/**/*.{ts,mjs,json}\" \"*.json\""
  "web-types|pnpm --filter web typecheck && cd packages/api-client && pnpm exec tsc --noEmit"
  "web-unit|pnpm --filter web test"
  "web-build|pnpm --filter web build"
  "client-fresh|(cd apps/api && uv run python manage.py spectacular --validate --fail-on-warn --file ../../packages/api-client/schema.yml && uv run python manage.py export_auth_schema --file ../../packages/api-client/auth.json) && pnpm exec prettier --write packages/api-client/auth.json && pnpm --filter @studio/api-client generate && git diff --exit-code -- packages/api-client && git status --porcelain -- packages/api-client | (! grep .)"
  "e2e|curl --fail --silent --show-error \"\$E2E_BASE_URL/api/v1/health/\" && pnpm --filter web e2e --workers=2"
)

# Gate-machine commands for the e2e step (kept here next to the steps).
GATE_E2E_UP="docker compose -p studio-gate-e2e -f infra/docker/compose.ci.yml up -d --build --wait"
GATE_E2E_SEED="docker compose -p studio-gate-e2e -f infra/docker/compose.ci.yml exec -T api python manage.py seed_e2e"
GATE_E2E_LOGS="docker compose -p studio-gate-e2e -f infra/docker/compose.ci.yml logs --tail 200"
GATE_E2E_DOWN="docker compose -p studio-gate-e2e -f infra/docker/compose.ci.yml down -v --remove-orphans"
