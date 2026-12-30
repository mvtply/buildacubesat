#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Renode speed, EPS alone and with the radio node, quantum 5 µs to 1 ms, advance immediately on and off.
# Usage: EPS_ELF=eps.elf RADIO_ELF=radio-mcu1.elf renode_speed.sh OUT_DIR
set -u
SN=$(cd "$(dirname "$0")/../../small-node" && pwd)
O=$(realpath -m "$1")
mkdir -p "$O"
VSEC=10

node() {  # slot elf mips uart platform tag
    cat <<EOF
mach create "$1"
machine LoadPlatformDescription @renode/platforms/$5.repl
sysbus Unregister sysbus.can2
sysbus Unregister sysbus.can1
machine LoadPlatformDescription @renode/platforms/bac_stmcan.repl
sysbus LoadELF "$2"
connector Connect sysbus.can1 canHub
cpu PerformanceInMips $3
sysbus.$4 CreateFileBackend "/out/$6-$1-uart.txt" true
EOF
}

run() {  # tag nodes quantum advance seconds
    local tag=$1 nodes=$2 q=$3 ai=$4 sec=$5 t0 t1 rc
    {
        echo "using sysbus"
        echo "include @renode/peripherals/BacStmCan.cs"
        echo 'emulation CreateCANHub "canHub"'
        node eps /elf/eps.elf 72 uart4 eps_stm32f405 "$tag"
        if [ "$nodes" = 2 ]; then node mcu1 /elf/radio.elf 168 usart1 micromod_stm32f405 "$tag"; fi
        echo "emulation SetGlobalQuantum \"$q\""
        if [ "$ai" = 1 ]; then echo "emulation SetGlobalAdvanceImmediately true"; fi
        echo "emulation RunFor \"$sec\""
        echo "quit"
    } > "$O/$tag.resc"
    t0=$(date +%s.%N)
    timeout 600 docker run --rm -v "$SN":/sn:ro -v "$EPS_ELF":/elf/eps.elf:ro -v "$RADIO_ELF":/elf/radio.elf:ro \
        -v "$O":/out -w /sn "${BAC_E2E_IMAGE:-bac-e2e:local}" \
        renode --console --disable-xwt --plain -e "include @/out/$tag.resc" > "$O/$tag.renode.txt" 2>&1
    rc=$?
    t1=$(date +%s.%N)
    echo "RT $tag nodes=$nodes quantum=$q advance=$ai virtual=${sec}s host=$(awk "BEGIN{printf \"%.1f\", $t1 - $t0}")s" \
        "rc=$rc errlines=$(grep -ciE 'error|exception' "$O/$tag.renode.txt") uartlines=$(cat "$O/$tag"-*-uart.txt 2>/dev/null | wc -l)"
}

run base1 1 0.000005 0 0.001
run eps-q5u 1 0.000005 0 $VSEC
run eps-q100u 1 0.0001 0 $VSEC
run eps-q100u-ai 1 0.0001 1 $VSEC
run eps-q1m-ai 1 0.001 1 $VSEC
run base2 2 0.000005 0 0.001
run two-q5u 2 0.000005 0 $VSEC
run two-q100u-ai 2 0.0001 1 $VSEC
run two-q1m-ai 2 0.001 1 $VSEC
run eps-q100u-ai-300 1 0.0001 1 300
run two-q100u-ai-300 2 0.0001 1 300
run two-q1m-ai-300 2 0.001 1 300
run two-q5u-ai-60 2 0.000005 1 60
echo "RT END"
