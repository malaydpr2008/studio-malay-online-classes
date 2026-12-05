# Story Studio task runner — `just` lists everything. Contract: specs/000-foundation/contracts/just-recipes.md
# Every recipe except `gate` runs INSIDE the dev VM:  sudo hc-dev exec studio-malay-online-classes -- just <recipe>
# `gate` needs only Docker, git and just (dev VM, GitHub-hosted runners).
set shell := ["bash", "-cu"]

export APP_VERSION := `git describe --tags --always --dirty 2>/dev/null || echo dev`

dc := "docker compose -p studio-dev -f infra/docker/compose.dev.yml"

# The dev VM's address: printed URLs, Next.js dev origins and SITE_URL (reset-password links in Mailpit)
dev_ip := `hostname -I 2>/dev/null | awk '{print $1}' | grep . || echo localhost`
# Same values for every `up`, so a later `up` never recreates containers just because these changed
dev_env := 'DEV_ORIGIN_HOSTS="' + dev_ip + '" SITE_URL="${SITE_URL:-http://' + dev_ip + ':${DEV_HTTP_PORT:-8180}}"'

# List all recipes
default:
	@just --list --unsorted

# ── Dev stack (dev VM) ──────────────────────────────────────────────────────────────────────

# Build and start the dev stack, wait until healthy, print URLs
dev-up:
	{{dev_env}} {{dc}} up -d --build --wait
	{{dc}} exec -T api python manage.py migrate --noinput
	@echo ""
	@echo "Story Studio dev stack is healthy · version $APP_VERSION"
	@echo "  web     http://{{dev_ip}}:${DEV_HTTP_PORT:-8180}/"
	@echo "  health  http://{{dev_ip}}:${DEV_HTTP_PORT:-8180}/api/v1/health/"
	@echo "  mail    http://{{dev_ip}}:${DEV_MAILPIT_PORT:-8125}/"

# Stop the dev stack (data volume kept)
dev-down:
	{{dc}} down

# Restart web/api/worker (after a branch switch or a dependency change)
dev-restart: _require-up
	{{dc}} restart web api worker
	{{dev_env}} {{dc}} up -d --wait

# Service status
ps:
	{{dc}} ps

# Follow logs of one service (default: api)
logs svc="api":
	{{dc}} logs -f --tail 100 {{svc}}

# ── Database ────────────────────────────────────────────────────────────────────────────────

# Apply database migrations
migrate: _require-up
	{{dc}} exec -T api python manage.py migrate --noinput

# Create migrations (optionally for one app)
makemigrations app="": _require-up
	{{dc}} exec -T api python manage.py makemigrations {{app}}

# Django shell
shell: _require-up
	{{dc}} exec api python manage.py shell

# Interactive when run from a terminal (create_user asks for a password); -T otherwise.
# Any manage.py command in the api container (e.g. `just manage create_user --email a@studio.test`)
manage *args: _require-up
	{{dc}} exec $([ -t 0 ] || echo -T) api python manage.py {{args}}

# Load the golden universe "Aryavarta" for an existing user (docs/guides/04-testing-and-golden-universe.md)
seed-golden owner="owner@studio.test": _require-up
	{{dc}} exec -T api python manage.py seed_golden --owner {{owner}}

# ── API checks ──────────────────────────────────────────────────────────────────────────────

# API tests (args go to pytest, e.g. `just api-test core/tests/test_health.py -x`)
api-test *args: _require-up
	{{dc}} exec -T api pytest {{args}}

# API lint, format check and types
api-lint: _require-up
	{{dc}} exec -T api sh -c "ruff check . && ruff format --check . && mypy ."

# Format API code and apply safe lint fixes
api-format: _require-up
	{{dc}} exec -T api sh -c "ruff format . && ruff check --fix ."

# Fail if models changed without a migration
migrations-check: _require-up
	{{dc}} exec -T api python manage.py makemigrations --check --dry-run

# Export the OpenAPI schema to packages/api-client/schema.yml (validated, warnings fail)
schema: _require-up
	{{dc}} exec -T api python manage.py spectacular --validate --fail-on-warn --file /packages/api-client/schema.yml

# Export the schema and allauth's headless spec (auth.json, Prettier-formatted), regenerate the typed client
gen-client: schema
	{{dc}} exec -T api python manage.py export_auth_schema --file /packages/api-client/auth.json
	{{dc}} run --rm --no-deps -T web sh -c "pnpm exec prettier --write packages/api-client/auth.json && pnpm --filter @studio/api-client generate"

# ── Web checks ──────────────────────────────────────────────────────────────────────────────

# Web checks run in a throwaway web container, not next to the running dev server: both together
# exceed the web container's memory limit (dev VM budget, spec FR-017).
web := dc + " run --rm --no-deps -T web"

# Web lint, format check and types
web-lint:
	{{web}} sh -c "pnpm --filter web lint && pnpm --filter web typecheck && pnpm exec prettier --check 'apps/web/**/*.{ts,tsx,mjs,json,css}' 'packages/api-client/**/*.{ts,mjs,json}'"

# Format web and client code with Prettier
web-format:
	{{web}} pnpm exec prettier --write "apps/web/**/*.{ts,tsx,mjs,json,css}" "packages/api-client/**/*.{ts,mjs,json}"

# Web unit tests (Vitest)
web-test:
	{{web}} pnpm --filter web test

# Seeds the E2E users first (`seed_e2e`). Playwright runs in its official image, started with
# `node …/cli.js`: programs can't be executed from the dev VM's shared folder ("Bad address").
# Browser tests against the running dev stack (seeds the E2E users first)
web-e2e *args: _require-up
	{{dc}} exec -T api python manage.py seed_e2e
	PW="$(grep -A2 "'@playwright/test':" pnpm-lock.yaml | sed -n 's/ *version: *//p' | head -1)"; \
	docker run --rm --network host -v "$PWD":/work -w /work/apps/web -e CI=1 \
	  -e E2E_BASE_URL="http://127.0.0.1:${DEV_HTTP_PORT:-8180}" \
	  "mcr.microsoft.com/playwright:v${PW}-noble" node node_modules/@playwright/test/cli.js test {{args}}

# ── Gate ────────────────────────────────────────────────────────────────────────────────────

# The one CI definition: test the committed HEAD in a clean copy (docs/09-ops.md §3.B)
gate:
	bash scripts/gate/gate.sh

_require-up:
	@{{dc}} ps --status running --services 2>/dev/null | grep -qx api || { echo "dev stack is not running: just dev-up"; exit 1; }
