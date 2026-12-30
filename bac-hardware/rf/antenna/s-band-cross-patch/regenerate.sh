#!/usr/bin/env bash
# Regenerate everything derived in this folder (drawings, charts, boards, README, docs/simulation.md).
# Resolves the tool checkout from antenna.toml's tool_project; override with TOOL=/path/to/bac-antenna-optimizer.
set -euo pipefail
cd "$(dirname "$0")"
TOOL=${TOOL:-$(sed -n 's/^tool_project *= *"\([^"]*\)".*/\1/p' antenna.toml)}
[ -f "$TOOL/pyproject.toml" ] || { echo "tool checkout not found at $TOOL – clone bac-utils next to bac-hardware or set TOOL=…"; exit 1; }
uv run --project "$TOOL" --extra report bac-antenna report antenna.toml
