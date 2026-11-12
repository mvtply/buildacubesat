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
#   run.sh --eps-elf <path> --sbc-bin <path> [--seconds N] [--out DIR] [--vcan2 IF]

set -euo pipefail

EPS_ELF=""
SBC_BIN=""
SECONDS_TO_RUN=20
OUT_DIR="./e2e-out"
VCAN="vcan0"
VCAN2=""
HEARTBEAT_MS=500
HK_MS=1000
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

while [ $# -gt 0 ]; do
    case "$1" in
        --eps-elf) EPS_ELF="$2"; shift 2 ;;
        --sbc-bin) SBC_BIN="$2"; shift 2 ;;
        --seconds) SECONDS_TO_RUN="$2"; shift 2 ;;
        --out)     OUT_DIR="$2"; shift 2 ;;
        --vcan)    VCAN="$2"; shift 2 ;;
        --vcan2)   VCAN2="$2"; shift 2 ;;
        --heartbeat-ms) HEARTBEAT_MS="$2"; shift 2 ;;
        --hk-ms) HK_MS="$2"; shift 2 ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

for value in "$SECONDS_TO_RUN" "$HEARTBEAT_MS" "$HK_MS"; do
    [[ "$value" =~ ^[1-9][0-9]*$ ]] || { echo "duration and intervals must be positive integers" >&2; exit 2; }
done

[ -n "$EPS_ELF" ] || { echo "--eps-elf is required" >&2; exit 2; }
[ -n "$SBC_BIN" ] || { echo "--sbc-bin is required" >&2; exit 2; }
[ -f "$EPS_ELF" ] || { echo "no such file: $EPS_ELF" >&2; exit 2; }
[ "$VCAN2" != "$VCAN" ] || { echo "--vcan2 must name another interface" >&2; exit 2; }

# Renode is invoked from small-node/, because the .resc files reference their
# platform and peripheral files relative to that directory. Resolve the two
# artifact paths first so a caller can pass them relative to wherever it is.
EPS_ELF="$(realpath "$EPS_ELF")"
SBC_BIN="$(realpath "$SBC_BIN")"
[ -x "$SBC_BIN" ] || { echo "not executable: $SBC_BIN" >&2; exit 2; }

mkdir -p "$OUT_DIR"
OUT_DIR="$(realpath "$OUT_DIR")"
CANDUMP_LOG="$OUT_DIR/candump.txt"
SBC_LOG="$OUT_DIR/bac-sbc.txt"
RENODE_LOG="$OUT_DIR/renode.txt"
# A reused output directory must not supply readiness markers from an old run.
: > "$SBC_LOG"
: > "$RENODE_LOG"

PIDS=()
MONITOR_DIR="$(mktemp -d "$OUT_DIR/monitor.XXXXXX")"
MONITOR_FIFO="$MONITOR_DIR/commands"
mkfifo "$MONITOR_FIFO"
# Opening both ends avoids EOF and lets us ask for checkpoints while running.
exec {MONITOR_FD}<>"$MONITOR_FIFO"
cleanup() {
    if [ -n "${TIMER_PID:-}" ]; then
        kill "$TIMER_PID" 2>/dev/null || true
        wait "$TIMER_PID" 2>/dev/null || true
    fi
    # Every job has its own session. Kill the complete process group, including
    # Renode's launcher/Mono children, and bound the wait on a stuck process.
    for p in "${PIDS[@]}"; do kill -- -"$p" 2>/dev/null || true; done
    for _ in $(seq 1 50); do
        alive=0
        for p in "${PIDS[@]}"; do kill -0 -- -"$p" 2>/dev/null && alive=1; done
        [ "$alive" -eq 0 ] && break
        sleep 0.1
    done
    for p in "${PIDS[@]}"; do
        kill -KILL -- -"$p" 2>/dev/null || true
        wait "$p" 2>/dev/null || true
    done
    exec {MONITOR_FD}>&-
    rm -f "$MONITOR_FIFO"
    rmdir "$MONITOR_DIR"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

checkpoint() {
    printf 'e2e_checkpoint "%s"\n' "$1" >&"$MONITOR_FD"
    for _ in $(seq 1 100); do
        grep -Eq "E2E_CHECKPOINT $1 [0-9.]+ [0-9.]+" "$RENODE_LOG" && return 0
        kill -0 "$RENODE_PID" 2>/dev/null || break
        sleep 0.1
    done
    echo "Renode did not record the $1 checkpoint" >&2
    tail -n 30 "$RENODE_LOG" >&2
    return 1
}

echo "== 1. virtual bus =="
# The vcan module has to be loaded on the host kernel; the interface itself
# lives in this namespace only.
for bus in "$VCAN" ${VCAN2:+"$VCAN2"}; do
    if ! ip link show "$bus" >/dev/null 2>&1; then
        ip link add dev "$bus" type vcan
    fi
    ip link set up "$bus"
    ip -brief link show "$bus"
done

echo
echo "== 2. capture =="
setsid candump -ta "$VCAN" ${VCAN2:+"$VCAN2"} > "$CANDUMP_LOG" &
PIDS+=($!)
sleep 1

echo "== 3. EPS firmware in Renode =="
echo "   $EPS_ELF"
RENODE_ARGS=(-e "set bin @$EPS_ELF" -e "set vcan \"$VCAN\"")
if [ -n "$VCAN2" ]; then
    RENODE_ARGS+=(-e "set vcan2 \"$VCAN2\"" -e "include @renode/scripts/eps-socketcan-dual.resc")
else
    RENODE_ARGS+=(-e "include @renode/scripts/eps-socketcan.resc")
fi
RENODE_ARGS+=(-e "include @../tests/e2e/monitor.py" -e "start")
(
    cd "$REPO_ROOT/small-node"
    exec {MONITOR_FD}>&-
    exec setsid renode --console --disable-xwt --plain "${RENODE_ARGS[@]}" \
        < "$MONITOR_FIFO" > "$RENODE_LOG" 2>&1
) &
RENODE_PID=$!
PIDS+=("$RENODE_PID")

# The EPS brings up CSP and its services before it transmits anything. Wait
# for the bus to show the first frame rather than guessing a duration.
echo "   waiting for the first frame on the bus"
for _ in $(seq 1 180); do
    [ -s "$CANDUMP_LOG" ] && break
    kill -0 "$RENODE_PID" 2>/dev/null || break
    grep -Eq 'Exception' "$RENODE_LOG" && break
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
SBC_ARGS=(-c "$VCAN")
if [ -n "$VCAN2" ]; then
    # The EPS stays silent until the bus off is in, so whatever the SBC sends goes out after the failover.
    printf 'pause\n' >&"$MONITOR_FD"
    SBC_ARGS+=(-r "$VCAN2")
fi
echo "   $SBC_BIN ${SBC_ARGS[*]}"
(
    cd "$OUT_DIR"
    exec setsid "$SBC_BIN" "${SBC_ARGS[@]}" > "$SBC_LOG" 2>&1
) &
SBC_PID=$!
PIDS+=("$SBC_PID")

# The successful initialization marker is emitted after SocketCAN and the CSP
# worker tasks start. INIT CAN alone precedes opening the interface and is not
# a readiness signal. Do not charge SBC startup to decoded-heartbeat counts.
echo "   waiting for the SBC to open its CAN interface"
for _ in $(seq 1 600); do
    grep -Fq "CspInterface: initialized (interface=$VCAN," "$SBC_LOG" && break
    if ! kill -0 "$SBC_PID" 2>/dev/null; then
        echo "SBC exited before opening its CAN interface" >&2
        tail -n 30 "$SBC_LOG" >&2
        exit 1
    fi
    if ! kill -0 "$RENODE_PID" 2>/dev/null; then
        echo "Renode exited while waiting for the SBC" >&2
        tail -n 30 "$RENODE_LOG" >&2
        exit 1
    fi
    sleep 0.1
done
if ! grep -Fq "CspInterface: initialized (interface=$VCAN," "$SBC_LOG"; then
    echo "SBC did not open its CAN interface within 60s" >&2
    tail -n 30 "$SBC_LOG" >&2
    exit 1
fi
if [ -n "$VCAN2" ]; then
    echo "   bus off injected on $VCAN"
    cansend "$VCAN" 20000040#0000000000000000
    MOVED="CspInterface: bus off on $VCAN, the default route moves to $VCAN2"
    for _ in $(seq 1 100); do
        grep -Fq "$MOVED" "$SBC_LOG" && break
        sleep 0.1
    done
    if ! grep -Fq "$MOVED" "$SBC_LOG"; then
        echo "SBC did not fail over to $VCAN2 within 10s" >&2
        tail -n 30 "$SBC_LOG" >&2
        exit 1
    fi
    printf 'start\n' >&"$MONITOR_FD"
fi
checkpoint start

echo
echo "== 5. running for ${SECONDS_TO_RUN}s =="
# wait is interrupted immediately by a trapped signal; a foreground sleep
# would postpone cleanup until the entire observation period had elapsed.
sleep "$SECONDS_TO_RUN" &
TIMER_PID=$!
wait "$TIMER_PID"
TIMER_PID=""

# Record the true end even when the EPS sent only an initial burst. Pause
# first, so virtual time and the last captured frames share a fixed boundary.
process_rc=0
for p in "${PIDS[@]}"; do
    if ! kill -0 "$p" 2>/dev/null; then
        echo "test process $p exited before observation ended" >&2
        process_rc=1
    fi
done
printf 'pause\n' >&"$MONITOR_FD"
if ! checkpoint end; then
    # A simulator crash may prevent a final checkpoint. Preserve that failure
    # and still run the checker, so its exception/missing-window diagnostics
    # appear alongside the retained logs rather than aborting at set -e.
    process_rc=1
fi
cleanup
trap - EXIT INT TERM
sleep 1

echo
echo "== 6. checks =="
rc="$process_rc"
python3 "$REPO_ROOT/tests/e2e/check_protocol.py" \
    --candump "$CANDUMP_LOG" --sbc-log "$SBC_LOG" --renode-log "$RENODE_LOG" \
    --heartbeat-ms "$HEARTBEAT_MS" --hk-ms "$HK_MS" \
    --vcan "$VCAN" ${VCAN2:+--vcan2 "$VCAN2"} || rc=$?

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
