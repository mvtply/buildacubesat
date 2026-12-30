#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Usage: RENODE_VERSION=1.17.1 fsw_orbit.sh RUN_DIR START_H HOURS EPS_ELF [RENODE_DIR]
# A failed step exits 1 and leaves sim/viewer/data/fsw_eps.js and sim/results/fsw-orbit.json as they were.
set -euo pipefail
RUN=$(realpath "$1") START=$2 HOURS=$3 ELF=$(realpath "$4") RENODE_DIR=${5:-}
cd "$(dirname "$0")/../.."
OUT=sim/build/fsw-orbit
fail() {
    echo "FSW ORBIT FAILED: $1" >&2
    exit 1
}
rm -rf "$OUT"
mkdir -p "$OUT" sim/viewer/data sim/results
python3 sim/fsw/to_schedule.py "$RUN/ts.csv" "$START" "$HOURS" "$OUT/schedule.jsonl" || fail "schedule"
MOUNT=() LAUNCHER=renode
if [ -n "$RENODE_DIR" ]; then
    MOUNT=(-v "$(realpath "$RENODE_DIR")":/renode:ro) LAUNCHER=/renode/renode
fi
rc=0
# The bash 3.2 of macOS takes an empty "${MOUNT[@]}" for an unset variable under set -u.
docker run --rm --cap-add NET_ADMIN -e HOST_ID="$(id -u):$(id -g)" -v "$PWD":/work -v "$ELF":/eps.elf:ro \
    ${MOUNT[@]+"${MOUNT[@]}"} -w /work "${BAC_E2E_IMAGE:-bac-e2e:local}" \
    bash -c 'python3 small-node/renode/tools/eps_sensors.py play "$0" \
    --out "$1" --elf /eps.elf --renode "$2" --quantum 0.0001; rc=$?; chown -R "$HOST_ID" sim/build; exit $rc' \
    "$OUT/schedule.jsonl" "$OUT/run" "$LAUNCHER" || rc=$?
echo "PLAY rc=$rc"
[ "$rc" -eq 0 ] || fail "playback exited with $rc"
python3 sim/fsw/fsw_export.py "$OUT/run" "$OUT/schedule.jsonl" "$OUT/fsw_eps.js" "$OUT/fsw-orbit.json" \
    "${RENODE_VERSION:-1.16.1}" || fail "export"
cp "$OUT/fsw_eps.js" sim/viewer/data/fsw_eps.js
cp "$OUT/fsw-orbit.json" sim/results/fsw-orbit.json
echo "FSW ORBIT END"
