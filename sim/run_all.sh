#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Every 2U scenario in the bac-sim image, the Vizard file, the cross-checks, the viewer data and results/.
# BAC_HARDWARE is a bac-hardware checkout, BAC_SIM_CACHE keeps the SPICE and Skyfield data.
# A failed step exits 1 before viewer/data and results/ change; build/out starts empty on every run.
set -uo pipefail
HW=${BAC_HARDWARE:-$(dirname "$0")/../../bac-hardware}
SPHERE="$HW/rf/antenna/s-band-cross-patch/generated/charts/2200/data/farfield_sphere.csv"
[ -f "$SPHERE" ] || { echo "missing $SPHERE, set BAC_HARDWARE to a bac-hardware checkout" >&2; exit 2; }
export SPHERE_ABS CACHE IMAGE
SPHERE_ABS="$(realpath "$SPHERE")"
CACHE=${BAC_SIM_CACHE:-$HOME/.cache/bac-sim}
mkdir -p "$CACHE" && CACHE="$(realpath "$CACHE")"
IMAGE=${BAC_SIM_IMAGE:-bac-sim:local}
cd "$(dirname "$0")"
rm -rf build/out build/viewer-data && mkdir -p build/out

fail() {
    echo "ALL FAILED: $1; viewer/data and results/ are unchanged" >&2
    exit 1
}
sim() {
    docker run --rm --user "$(id -u):$(id -g)" -e HOME=/h -e MPLCONFIGDIR=/tmp -v "$CACHE":/h/.cache -v "$PWD":/sim \
        -v "$SPHERE_ABS":/patch.csv:ro -w /sim "$IMAGE" python "$@"
}
copy() {  # source destination, ending the copy with a newline
    cat "$1" > "$2"
    [ -z "$(tail -c 1 "$1")" ] || echo >> "$2"
}
one() {  # tag orbit panels policy days att_hours [bac2u_sim.py options]
    local tag="$1" rc=0
    sim bac2u_sim.py --orbit "$2" --panels "$3" --policy "$4" --days "$5" --att-hours "$6" --patch /patch.csv \
        --out "build/out/$tag" "${@:7}" > "build/out/$tag.log" 2>&1 || rc=$?
    [ "$rc" -ne 0 ] || [ -f "build/out/$tag/summary.json" ] || rc=1
    echo "RUN $tag rc=$rc $(grep -o 'SIM END.*' "build/out/$tag.log" | cut -c1-120)"
    [ "$rc" -eq 0 ]
}
export -f sim one
scenarios() {  # one line per run: tag orbit panels policy days att_hours [bac2u_sim.py options]
    local o p pol
    echo "sso450-v1-low_power-60d sso450 v1 low_power 60 0"
    echo "iss-v1-low_power-60d iss v1 low_power 60 0"
    echo "iss-full-cm5_passes-60d iss full cm5_passes 60 0"
    echo "sso450-v1-sleep-60d sso450 v1 sleep 60 0"
    echo "iss-v1-sleep-60d iss v1 sleep 60 0"
    for o in sso450 iss; do for pol in low_power sleep; do
        echo "$o-v1-$pol-heater-60d $o v1 $pol 60 0 --heater"
    done; done
    for o in sso450 iss; do for pol in current_fw mcus_only cm5_passes low_power sleep; do
        for p in v1 full; do echo "$o-$p-$pol-7d $o $p $pol 7 24"; done
        echo "$o-v1-$pol-heater-7d $o v1 $pol 7 24 --heater"
    done; done
    studies
}
studies() {  # finishes, pack coupling, plan A with duty cycles, the hot side and the split heat sink
    local f g d h pol
    for f in "uniform:uniform surface of the first round" "black_mask:black solder mask" "enig:bare ENIG for the mask"; do
        for h in "" heater; do
            echo "sso450-v1-cm5_passes-${f%%:*}${h:+-$h}-7d sso450 v1 cm5_passes 7 0 --finish ${f%%:*}" \
                "--label \"${f#*:}\"${h:+ --heater}"
        done
    done
    echo "sso450-v1-cm5_passes-enig_alodine_z-7d sso450 v1 cm5_passes 7 0 --finish enig_alodine_z" \
        "--label \"bare ENIG and Alodine Z plates\""
    for g in 0.02 0.10; do for pol in cm5_passes sleep; do
        echo "sso450-v1-$pol-heater-g${g/./}-7d sso450 v1 $pol 7 0 --heater" \
            "--set thermal.battery_coupling_W_K=$g --label \"pack coupling $g W/K\""
    done; done
    for d in 0 0.25 0.5; do for g in 0 0.1 0.3 1.0; do
        [ "$d$g" = 00 ] && continue
        echo "sso450-v1-low_power-d${d/./}-a${g/./}-7d sso450 v1 low_power 7 0 --cm5-duty $d" \
            "--set thermal.cm5_path.to_pack_W_K=$g --label \"$(plan_a "$g"), $(task "$d")\""
    done; done
    for g in 0 0.3 1.0; do
        echo "sso450-v1-low_power-heater-d025-a${g/./}-7d sso450 v1 low_power 7 0 --heater --cm5-duty 0.25" \
            "--set thermal.cm5_path.to_pack_W_K=$g --label \"heater, $(plan_a "$g"), $(task 0.25)\""
    done
    for g in 0 0.1 0.3 1.0; do
        echo "iss_hot-v1-low_power-a${g/./}-7d iss_hot v1 low_power 7 0 --finish enig --cm5-duty 0.25" \
            "--set loads_W.cm5_on=6.7 --set thermal.cm5_path.to_pack_W_K=$g --label \"hot side, $(plan_a "$g")\""
    done
    local island="--set thermal.battery_coupling_W_K=0.02 --set thermal.cm5_path.to_structure_W_K=0.02"
    echo "sso450-v1-low_power-island-a10-7d sso450 v1 low_power 7 0 --cm5-duty 0.25 $island" \
        "--set thermal.cm5_path.to_pack_W_K=1.0 --label \"pack and CM5 insulated, plan A 1.0 W/K, $(task 0.25)\""
    echo "iss_hot-v1-low_power-island-a10-7d iss_hot v1 low_power 7 0 --finish enig --cm5-duty 0.25 $island" \
        "--set loads_W.cm5_on=6.7 --set thermal.cm5_path.to_pack_W_K=1.0" \
        "--label \"hot side, pack and CM5 insulated, plan A 1.0 W/K\""
    for g in 0.05 0.1 0.2 0.5 1 2 5; do for c in 0.1 0.02; do
        local mount="" name="" note=""
        if [ "$c" = 0.02 ]; then
            mount=" --set thermal.heatsink.cm5_to_structure_W_K=0.02" name="-c002" note=", CM5 carrier insulated"
        fi
        echo "sso450-v1-low_power-heater-d025-hs${g/./}$name-7d sso450 v1 low_power 7 0 --heater --cm5-duty 0.25" \
            "--set thermal.heatsink.enabled=true --set thermal.heatsink.joint_W_K=$g$mount" \
            "--label \"heater, split heat sink, joint $g W/K$note, $(task 0.25)\""
        echo "iss_hot-v1-low_power-heater-hs${g/./}$name-7d iss_hot v1 low_power 7 0 --finish enig --heater --cm5-duty 0.25" \
            "--set loads_W.cm5_on=6.7 --set thermal.heatsink.enabled=true --set thermal.heatsink.joint_W_K=$g$mount" \
            "--label \"hot side, heater, split heat sink, joint $g W/K$note\""
    done; done
    for r in 0 0.002 0.005 0.01 0.02 0.05 0.1 0.2 0.5 1 2; do
        local cradle="--set thermal.heatsink.enabled=true --set thermal.heatsink.joint_W_K=0.1"
        cradle+=" --set thermal.heatsink.cm5_to_structure_W_K=0.02 --set thermal.heatsink.cradle_W_K=$r"
        echo "sso450-v1-low_power-heater-d025-hs01-c002-cr${r/./}-7d sso450 v1 low_power 7 0 --heater --cm5-duty 0.25" \
            "$cradle --label \"heater, split heat sink, joint 0.1 W/K, CM5 carrier insulated, cradles $r W/K, $(task 0.25)\""
        echo "iss_hot-v1-low_power-heater-hs01-c002-cr${r/./}-7d iss_hot v1 low_power 7 0 --finish enig --heater" \
            "--cm5-duty 0.25 --set loads_W.cm5_on=6.7 $cradle" \
            "--label \"hot side, heater, split heat sink, joint 0.1 W/K, CM5 carrier insulated, cradles $r W/K\""
    done
}
plan_a() {
    if [ "$1" = 0 ]; then echo "no plan A"; else echo "plan A $1 W/K"; fi
}
task() {
    if [ "$1" = 0 ]; then echo "CM5 for passes only"; else awk -v d="$1" 'BEGIN { printf "CM5 task %d%% of each orbit", d * 100 }'; fi
}

scenarios > build/scenarios.txt
xargs -P "${BAC_SIM_JOBS:-8}" -L 1 bash -c 'one "$@"' _ < build/scenarios.txt || fail "a scenario"
sim bac2u_sim.py --orbit sso450 --panels v1 --policy low_power --days 0.25 --att-hours 6 --patch /patch.csv \
    --out build/out/vizard-sso450 --vizard build/out/vizard-sso450/bac2u_sso450.bin --vizard-step 2 \
    > build/out/vizard.log 2>&1 && [ -f build/out/vizard-sso450/summary.json ] || fail "the Vizard run"
echo "RUN vizard rc=0"
for o in sso450 iss; do
    sim xcheck.py "build/out/$o-v1-low_power-7d" "$o" > "build/out/xcheck-$o.log" 2>&1 \
        && [ -f "build/out/$o-v1-low_power-7d/xcheck.json" ] || fail "the cross check of $o"
    echo "XC $o $(tail -n 1 "build/out/xcheck-$o.log")"
done
sim export_viewer.py build/out build/viewer-data > build/out/export.log 2>&1 || fail "the viewer export"
echo "EXP $(tail -n 1 build/out/export.log)"

mkdir -p results
for o in sso450 iss; do copy "build/out/$o-v1-low_power-7d/xcheck.json" "results/xcheck-$o.json"; done
while read -r tag _; do copy "build/out/$tag/summary.json" "results/$tag.json"; done < build/scenarios.txt
copy build/out/vizard-sso450/summary.json results/vizard-sso450.json
[ ! -f viewer/data/fsw_eps.js ] || cp viewer/data/fsw_eps.js build/viewer-data/
rm -rf viewer/data && mv build/viewer-data viewer/data
echo "ALL END"
