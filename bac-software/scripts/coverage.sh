#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Measure line coverage of both nodes and check it against the per-file ceilings on a ref.
# Usage: scripts/coverage.sh [small] [large] [--ref <ref>] [--strict]
# Needs Linux (native_sim, setarch), the west workspace, the F Prime tools and gcovr.
# WEST_CMD overrides the west invocation, for a workspace outside the checkout.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

NODES=()
REF=origin/main
STRICT=()
while [ $# -gt 0 ]; do
    case "$1" in
        small | large) NODES+=("$1"); shift ;;
        --ref) REF="$2"; shift 2 ;;
        --strict) STRICT=(--strict); shift ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done
[ ${#NODES[@]} -gt 0 ] || NODES=(small large)

WEST_CMD="${WEST_CMD:-west}"
OUT=build/coverage
UT_DIR=large-node/fprime/build-fprime-automatic-native-ut
STATUS=0
mkdir -p "$OUT"

small() {
    local suites=()
    rm -rf "$OUT/small"
    for suite in small-node/tests/*/testcase.yaml; do
        local dir name
        dir="$(dirname "$suite")"
        name="$(basename "$dir")"
        $WEST_CMD build -b native_sim/native/64 "$dir" --build-dir "$OUT/small/$name" --pristine \
            -- -DCONFIG_COVERAGE=y
        "$OUT/small/$name/zephyr/zephyr.exe" \
            || { echo "FAILED: small node unit tests, suite $name"; exit 1; }
        suites+=("$name")
    done
    echo "PASSED: small node unit tests, suites ${suites[*]}"
    gcovr --root . --filter small-node/app/src/ \
        --json-summary "$OUT/small.json" --txt "$OUT/small.txt" "$OUT/small"
    python3 scripts/check-coverage.py --report "$OUT/small.json" \
        --baseline small-node/tests/coverage.toml --ref "$REF" "${STRICT[@]}" || STATUS=1
}

large() {
    rm -rf "$UT_DIR"
    (
        cd large-node/fprime
        fprime-util generate --ut -DBAC_ENABLE_NATIVE_LIBCSP=ON
        setarch "$(uname -m)" -R fprime-util check --coverage \
            || { echo "FAILED: large node unit tests"; exit 1; }
    )
    echo "PASSED: large node unit tests"
    gcovr --root . --filter large-node/fprime/BacSbc/Components/ \
        --exclude '.*/test/.*' --exclude '.*/socketcan-shim/.*' \
        --exclude-throw-branches --exclude-unreachable-branches \
        --json-summary "$OUT/large.json" --txt "$OUT/large.txt" "$UT_DIR"
    python3 scripts/check-coverage.py --report "$OUT/large.json" \
        --baseline large-node/fprime/coverage.toml --ref "$REF" "${STRICT[@]}" || STATUS=1
}

for node in "${NODES[@]}"; do
    "$node"
done
exit "$STATUS"
