#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of bac-boot-check, the gate of boot-complete.target and so of rauc-mark-good: it passes only when bac-sbc has
run with no restart and a CAN interface has been up for the stable time, a change in its last second included, and a
failure reboots only on a tryboot, also when systemd stops the check at the time limit of its unit. A shutdown goes on
as it is."""

import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = os.path.join(HERE, "..", "large-node", "yocto", "meta-bac", "recipes-bac", "rauc-rpi", "files")
CHECK = os.path.join(FILES, "bac-boot-check")
UNIT = os.path.join(FILES, "bac-boot-check.service")
SYSTEMCTL = """
case "$*" in
    "show -p ActiveState --value bac-sbc.service") cat "$FAKE_DIR/active" ;;
    "show -p NRestarts --value bac-sbc.service") cat "$FAKE_DIR/restarts" ;;
    "--no-block reboot") echo reboot >> "$FAKE_DIR/calls" ;;
    is-system-running) cat "$FAKE_DIR/system"; exit 1 ;;
    *) echo "unexpected systemctl $*" >> "$FAKE_DIR/calls"; exit 2 ;;
esac
"""
FDTGET = 'cat "$FAKE_DIR/tryboot"\n'
# With a stable time of 2 s the check samples at 0, 1 and 2 s, so 1.5 s falls in its last second.
CHANGE_AT_S = 1.5
STOP = f'sh "$0" & sleep {CHANGE_AT_S}; kill $!; wait $!'


def put(work, name, state):
    path = os.path.join(work, name)
    with open(path + ".new", "w", newline="\n") as out:
        out.write(state + "\n")
    os.replace(path + ".new", path)


def run(active, restarts, can1, can2, tryboot, change=None, start='sh "$0"', system="starting"):
    with tempfile.TemporaryDirectory() as work:
        for name in ("bac-can1", "bac-can2"):
            os.makedirs(os.path.join(work, "net", name))
        for name, state in (("net/bac-can1/operstate", can1), ("net/bac-can2/operstate", can2), ("active", active),
                            ("restarts", restarts), ("tryboot", tryboot), ("system", system)):
            put(work, name, state)
        for name, text in (("systemctl", SYSTEMCTL), ("fdtget", FDTGET)):
            with open(os.path.join(work, name), "w", newline="\n") as out:
                out.write(text)
        log = os.path.join(work, "calls")
        unix = work.replace(os.sep, "/")
        env = dict(os.environ, BAC_SYSTEMCTL=f"sh {unix}/systemctl", BAC_FDTGET=f"sh {unix}/fdtget",
                   BAC_SYSFS_NET=f"{unix}/net", BAC_CHECK_WAIT_S="4", BAC_CHECK_STABLE_S="2", FAKE_DIR=unix)
        check = subprocess.Popen(["sh", "-c", start, CHECK], env=env, stdout=subprocess.DEVNULL)
        if change:
            time.sleep(CHANGE_AT_S)
            put(work, *change)
        code = check.wait()
        calls = open(log).read().split() if os.path.exists(log) else []
        return code, calls


wrong = []
for case, expected in (
        (("active", "0", "up", "down", "1"), (0, [])),
        (("active", "0", "down", "up", "1"), (0, [])),
        (("active", "1", "up", "up", "1"), (1, ["reboot"])),
        (("active", "1", "up", "up", "0"), (1, [])),
        (("activating", "0", "up", "up", "1"), (1, ["reboot"])),
        (("active", "0", "down", "down", "1"), (1, ["reboot"])),
        (("active", "0", "down", "down", "0"), (1, [])),
        (("active", "0", "up", "down", "1", ("restarts", "1")), (1, ["reboot"])),
        (("active", "0", "up", "down", "1", ("active", "failed")), (1, ["reboot"])),
        (("active", "0", "up", "down", "1", ("net/bac-can1/operstate", "down")), (1, ["reboot"])),
        (("active", "0", "up", "down", "1", None, STOP), (1, ["reboot"])),
        (("active", "0", "up", "down", "1", None, STOP, "stopping"), (1, [])),
        (("active", "0", "up", "down", "0", None, STOP), (1, []))):
    got = run(*case)
    if got != expected:
        change = f", then {' '.join(case[5] or ['TERM', *case[7:]])} at {CHANGE_AT_S} s" if len(case) > 5 else ""
        wrong.append(f"bac-sbc {case[0]} with {case[1]} restarts, CAN {case[2]}/{case[3]}, tryboot {case[4]}{change}: "
                     f"{got}, expected {expected}")

unit = open(UNIT, encoding="utf-8").read()
for line in ("Before=boot-complete.target", "RequiredBy=boot-complete.target", "After=bac-sbc.service"):
    if line not in unit.split():
        wrong.append(f"bac-boot-check.service must have {line}")
with open(os.path.join(FILES, "50-bac-sync.conf"), encoding="utf-8") as text:
    if "ExecStartPost=/bin/sync" not in text.read().split():
        wrong.append("rauc-mark-good.service must sync once it has rewritten autoboot.txt")

for line in wrong:
    print(f"wrong: {line}")
sys.exit(1 if wrong else 0)
