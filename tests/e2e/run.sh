#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
#
# End-to-end protocol run: the real EPS firmware in Renode, bridged to a
# virtual CAN bus, against the real F Prime deployment built natively with
# libcsp. See README.md for what this proves and what it does not.
#
# Everything happens inside one network namespace. The vcan interface is
# created here, not on the host, so running this cannot collide with host
# networking or with anything else on the machine.
#
# Usage:
#   run.sh --eps-elf <path> --sbc-bin <path> [--seconds N] [--out DIR]

set -euo pipefail

EPS_ELF=""
SBC_BIN=""
SECONDS_TO_RUN=20
OUT_DIR="./e2e-out"
VCAN="vcan0"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

while [ $# -gt 0 ]; do
    case "$1" in
        --eps-elf) EPS_ELF="$2"; shift 2 ;;
        --sbc-bin) SBC_BIN="$2"; shift 2 ;;
        --seconds) SECONDS_TO_RUN="$2"; shift 2 ;;
        --out)     OUT_DIR="$2"; shift 2 ;;
        --vcan)    VCAN="$2"; shift 2 ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

[ -n "$EPS_ELF" ] || { echo "--eps-elf is required" >&2; exit 2; }
[ -n "$SBC_BIN" ] || { echo "--sbc-bin is required" >&2; exit 2; }
[ -f "$EPS_ELF" ] || { echo "no such file: $EPS_ELF" >&2; exit 2; }

# Renode is invoked from small-node/, because the .resc files reference their
# platform and peripheral files relative to that directory. Resolve the two
# artifact paths first so a caller can pass them relative to wherever it is.
EPS_ELF="$(realpath "$EPS_ELF")"
SBC_BIN="$(realpath "$SBC_BIN")"
[ -x "$SBC_BIN" ] || { echo "not executable: $SBC_BIN" >&2; exit 2; }

mkdir -p "$OUT_DIR"
CANDUMP_LOG="$OUT_DIR/candump.txt"
SBC_LOG="$OUT_DIR/bac-sbc.txt"
RENODE_LOG="$OUT_DIR/renode.txt"

PIDS=()
cleanup() {
    for p in "${PIDS[@]:-}"; do kill "$p" 2>/dev/null || true; done
    wait 2>/dev/null || true
}
trap cleanup EXIT

echo "== 1. virtual bus =="
# The vcan module has to be loaded on the host kernel; the interface itself
# lives in this namespace only.
if ! ip link show "$VCAN" >/dev/null 2>&1; then
    ip link add dev "$VCAN" type vcan
fi
ip link set up "$VCAN"
ip -brief link show "$VCAN"

echo
echo "== 2. capture =="
candump -td "$VCAN" > "$CANDUMP_LOG" &
PIDS+=($!)
sleep 1

echo "== 3. EPS firmware in Renode =="
echo "   $EPS_ELF"
(
    cd "$REPO_ROOT/small-node"
    # Renode's monitor reads commands from stdin. In a non-interactive
    # container stdin is closed, so it reaches EOF right after the -e
    # commands, pauses the machine and disposes it, which from the outside
    # looks exactly like firmware that transmitted nothing. Hold stdin open.
    tail -f /dev/null | renode --console --disable-xwt --plain \
        -e "set bin @$EPS_ELF" \
        -e "set vcan \"$VCAN\"" \
        -e "include @renode/scripts/eps-socketcan.resc" \
        -e "start" \
        > "$RENODE_LOG" 2>&1
) &
PIDS+=($!)

# The EPS brings up CSP and its services before it transmits anything. Wait
# for the bus to show the first frame rather than guessing a duration.
echo "   waiting for the first frame on the bus"
for _ in $(seq 1 180); do
    [ -s "$CANDUMP_LOG" ] && break
    sleep 1
done
if [ ! -s "$CANDUMP_LOG" ]; then
    echo "no CAN traffic after 180s" >&2
    echo
    echo "== renode (last 40 lines) =="
    tail -n 40 "$RENODE_LOG" || true
    exit 1
fi
echo "   first frame seen"

echo
echo "== 4. F Prime deployment =="
echo "   $SBC_BIN -c $VCAN"
"$SBC_BIN" -c "$VCAN" > "$SBC_LOG" 2>&1 &
PIDS+=($!)

echo
echo "== 5. running for ${SECONDS_TO_RUN}s =="
sleep "$SECONDS_TO_RUN"

cleanup
trap - EXIT
sleep 1

echo
echo "== 6. checks =="
rc=0
python3 "$REPO_ROOT/tests/e2e/check_protocol.py"     --candump "$CANDUMP_LOG"     --sbc-log "$SBC_LOG" || rc=$?

if [ "$rc" -ne 0 ]; then
    # The run usually happens inside a --rm container, so anything left only
    # on disk is gone by the time someone reads the failure. Put enough on
    # stdout to tell an empty bus apart from a bad decode.
    echo
    echo "== renode (last 30 lines) =="
    tail -n 30 "$RENODE_LOG" || true
    echo
    echo "== deployment (last 30 lines) =="
    tail -n 30 "$SBC_LOG" || true
    echo
    echo "== bus (first 12 frames) =="
    head -n 12 "$CANDUMP_LOG" || true
fi
exit "$rc"
