#!/usr/bin/env bash
# Print the brief for a single slice from docs/08-slice-roadmap.md.
# Usage: bash scripts/slice-brief.sh 000
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <NNN>" >&2
  exit 2
fi

SLICE="$1"
ROADMAP="docs/08-slice-roadmap.md"

if [ ! -f "$ROADMAP" ]; then
  echo "Roadmap not found: $ROADMAP" >&2
  exit 1
fi

echo "=== Roadmap row ==="
grep -E "^\|[[:space:]]*${SLICE}[[:space:]]*\|" "$ROADMAP" || {
  echo "Slice ${SLICE} not found in roadmap table." >&2
  exit 1
}

echo ""
echo "=== Slice brief ==="
awk -v s="^### " -v id="${SLICE}" '
  $0 ~ (s id " ") { found=1; print; next }
  found && /^### / { exit }
  found { print }
' "$ROADMAP"
