#!/usr/bin/env sh
# Validate both Caddyfiles (gate step `router-config`). Uses a local `caddy` when present (the gate
# toolbox), otherwise the same image compose runs.
set -eu
dir="$(cd "$(dirname "$0")/../infra/docker/caddy" && pwd)"
for file in Caddyfile.prod Caddyfile.dev; do
  if command -v caddy >/dev/null 2>&1; then
    caddy validate --config "$dir/$file" --adapter caddyfile
  else
    docker run --rm -v "$dir:/etc/caddy:ro" caddy:2-alpine caddy validate --config "/etc/caddy/$file" --adapter caddyfile
  fi >/dev/null 2>&1 || {
    echo "router: $file is invalid" >&2
    exit 1
  }
done
echo "router: Caddyfile.prod and Caddyfile.dev are valid"
