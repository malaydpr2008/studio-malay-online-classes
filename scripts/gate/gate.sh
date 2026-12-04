#!/usr/bin/env bash
# `just gate` — the one CI definition (Constitution VIII; docs/09-ops.md §3.B; specs/000-foundation).
# Checks the committed HEAD on a machine with only Docker (with compose), git and `just`:
#   1. clones HEAD into a work folder on local disk (uncommitted changes are NOT tested: the gate checks a commit)
#   2. builds the pinned toolbox image (infra/docker/gate/Dockerfile)
#   3. starts throwaway Postgres + Redis (compose.ci.yml, project studio-gate-svc)
#   4. runs every step of scripts/gate/steps.sh in the toolbox; e2e starts and seeds the compose.ci.yml stack first
#   5. prints a summary ("GATE <sha> PASS|FAIL", read by home-cloud's hc-gate) and removes everything it started
# Exit: 0 all passed · 1 a step failed · 2 setup error (Docker missing, clone or image build failed, interrupted).
# Logs: .gate/logs/<step>.log in the repo (hc-gate copies them from there).
# Check containers join the throwaway stacks' own Docker networks and use service names (postgres, redis,
# caddy), so the gate publishes no database ports and works with rootless Docker (the dev VM), Docker in WSL
# (GitHub-hosted runners) alike. Project names differ from the main site's gate (research R2);
# the CI stack's published web/mail ports (GATE_HTTP_PORT=8090, GATE_MAILPIT_PORT=8035) are only for looking.
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "gate: run inside the repo" >&2; exit 2; }
cd "$ROOT" || exit 2
command -v docker >/dev/null 2>&1 || { echo "gate: Docker is not installed" >&2; exit 2; }
docker compose version >/dev/null 2>&1 || { echo "gate: the Docker compose plugin is missing" >&2; exit 2; }

SHA="$(git rev-parse HEAD)"
LOGS="$ROOT/.gate/logs"
# The clone lives on local disk, not in the repo folder: in the dev VM the repo is a shared folder where
# databases (mypy's cache) and programs (a .venv) don't work (specs/000-foundation/validation.md).
GATE_HOME="${GATE_WORK_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/studio-gate}"
WORK="$GATE_HOME/work"
IMAGE="studio-gate:${SHA:0:12}"
export CI_HTTP_PORT="${GATE_HTTP_PORT:-8090}"
export CI_MAILPIT_PORT="${GATE_MAILPIT_PORT:-8035}"
SVC="docker compose -p studio-gate-svc -f infra/docker/compose.ci.yml"
SVC_NET="studio-gate-svc_default"
E2E_NET="studio-gate-e2e_default"
START=$SECONDS

box() { # box <log file> <command>: run a command in the toolbox, in the clone, on a stack's network
  docker run --rm --network "${BOX_NET:-$SVC_NET}" \
    -v "$WORK":/work -w /work \
    -v studio-gate-uv:/cache/uv -v studio-gate-pnpm:/cache/pnpm \
    -e CI=true -e CI_GATE=1 \
    -e npm_config_store_dir=/cache/pnpm \
    -e UV_PROJECT_ENVIRONMENT=/work/apps/api/.venv \
    -e DJANGO_SECRET_KEY=ci-only-not-secret-0123456789-abcdefghijklmnopqrstuvwxyz \
    -e DJANGO_ALLOWED_HOSTS=localhost \
    -e DATABASE_URL="postgres://studio:studio@postgres:5432/studio_db" \
    -e CACHE_URL="redis://redis:6379/3" \
    -e CELERY_BROKER_URL="redis://redis:6379/4" \
    -e E2E_BASE_URL="http://caddy" \
    "$IMAGE" bash -c "$2" >>"$1" 2>&1
}

remove_work() {
  # The toolbox runs as root, so the clone's build output is root-owned: remove it from a container.
  [ -d "${WORK:?}" ] || return 0
  docker run --rm -v "${GATE_HOME:?}":/out alpine:3.22 rm -rf /out/work >/dev/null 2>&1
  rm -rf "${WORK:?}" 2>/dev/null
  return 0
}

cleanup() {
  # By project name only, so it also removes stacks left by a run that was killed outright (no compose file needed)
  docker compose -p studio-gate-e2e down -v --remove-orphans >/dev/null 2>&1
  docker compose -p studio-gate-svc down -v --remove-orphans >/dev/null 2>&1
  remove_work
}
trap cleanup EXIT
trap 'echo "gate: interrupted" >&2; exit 2' INT TERM

fmt() { printf '%dm%02ds' $(($1 / 60)) $(($1 % 60)); }

echo "gate: checking $SHA"
[ -n "$(git status --porcelain)" ] && echo "gate: uncommitted changes are NOT tested (only $SHA is)"
cleanup
mkdir -p "$LOGS" "$GATE_HOME"
find "${LOGS:?}" -maxdepth 1 -name '*.log' -type f -delete
git clone --quiet --no-hardlinks "$ROOT" "$WORK" && git -C "$WORK" checkout --quiet "$SHA" \
  || { echo "gate: could not clone HEAD" >&2; exit 2; }

# Steps and versions come from the clean clone, so uncommitted edits can never change what is tested.
# shellcheck source=scripts/gate/steps.sh
source "$WORK/scripts/gate/steps.sh" || { echo "gate: no scripts/gate/steps.sh in $SHA" >&2; exit 2; }
PW_VERSION="$(grep -A2 "'@playwright/test':" "$WORK/pnpm-lock.yaml" | sed -n 's/ *version: *//p' | head -1)"
PNPM_VERSION="$(sed -n 's/.*"packageManager": *"pnpm@\([^"]*\)".*/\1/p' "$WORK/package.json")"
echo "gate: building the toolbox (Playwright $PW_VERSION, pnpm $PNPM_VERSION)"
docker build --progress=plain -t "$IMAGE" \
  --build-arg PLAYWRIGHT_VERSION="$PW_VERSION" --build-arg PNPM_VERSION="$PNPM_VERSION" \
  "$WORK/infra/docker/gate" >"$LOGS/setup.log" 2>&1 || { echo "gate: toolbox build failed (see $LOGS/setup.log)" >&2; exit 2; }

echo "gate: starting throwaway Postgres and Redis"
( cd "$WORK" && $SVC up -d --wait postgres redis ) >>"$LOGS/setup.log" 2>&1 \
  || { echo "gate: services failed to start (see $LOGS/setup.log)" >&2; exit 2; }

echo "gate: installing dependencies"
box "$LOGS/setup.log" "(cd apps/api && uv sync --frozen --group dev) && pnpm install --frozen-lockfile" \
  || { echo "gate: dependency install failed (see $LOGS/setup.log)" >&2; exit 2; }

declare -a NAMES RESULTS TIMES
failed=0
build_ok=1
for entry in "${GATE_STEPS[@]}"; do
  name="${entry%%|*}"
  cmd="${entry#*|}"
  log="$LOGS/$name.log"
  t0=$SECONDS
  result=PASS
  if [ "$name" = e2e ]; then
    if [ "$build_ok" -eq 0 ]; then
      result=SKIP
    else
      echo "gate: e2e (starting the CI stack; this is the slow step)"
      if ( cd "$WORK" && APP_VERSION="$SHA" timeout 1800 bash -c "$GATE_E2E_UP" ) >>"$log" 2>&1 \
        && ( cd "$WORK" && APP_VERSION="$SHA" timeout 600 bash -c "${GATE_E2E_SEED:-true}" ) >>"$log" 2>&1 \
        && BOX_NET="$E2E_NET" box "$log" "timeout 1800 bash -c '$cmd'"; then
        result=PASS
      else
        result=FAIL
        ( cd "$WORK" && eval "$GATE_E2E_LOGS" ) >>"$log" 2>&1
      fi
      ( cd "$WORK" && eval "$GATE_E2E_DOWN" ) >>"$log" 2>&1
    fi
  else
    echo "gate: $name"
    box "$log" "timeout 1800 bash -c '$cmd'" || result=FAIL
  fi
  [ "$result" = FAIL ] && failed=1
  [ "$name" = web-build ] && [ "$result" = FAIL ] && build_ok=0
  NAMES+=("$name"); RESULTS+=("$result"); TIMES+=($((SECONDS - t0)))
done

# Keep only this run's toolbox image; older ones (other commits) would pile up on the machine.
docker images studio-gate --format '{{.Repository}}:{{.Tag}}' | grep -v ":${SHA:0:12}\$" \
  | xargs -r docker rmi >/dev/null 2>&1

overall=PASS; [ "$failed" -eq 1 ] && overall=FAIL
echo
echo "GATE $SHA $overall  total $(fmt $((SECONDS - START)))"
for i in "${!NAMES[@]}"; do
  note=""
  [ "${RESULTS[$i]}" = FAIL ] && note="   (see .gate/logs/${NAMES[$i]}.log)"
  printf '  %-4s  %-16s %8s%s\n' "${RESULTS[$i]}" "${NAMES[$i]}" "$(fmt "${TIMES[$i]}")" "$note"
done
# On GitHub the .gate/logs files are gone with the runner, so print the end of each failed step's log.
# The workflow has no secrets; these logs hold only test output (E2E accounts are public test fixtures).
if [ "${GITHUB_ACTIONS:-}" = true ]; then
  for i in "${!NAMES[@]}"; do
    [ "${RESULTS[$i]}" = FAIL ] || continue
    echo "::group::.gate/logs/${NAMES[$i]}.log (health polls dropped, first 4000 lines)"
    grep -v -E 'GET /(api/v1/health/|healthz) ' ".gate/logs/${NAMES[$i]}.log" 2>/dev/null | head -n 4000 \
      || echo "(log missing)"
    echo "::endgroup::"
  done
fi
exit "$failed"
