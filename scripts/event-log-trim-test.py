#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Table test of bac-event-log-trim, the event log budget of the SBC image, and of the unit that runs it."""

import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RECIPE = os.path.join(HERE, "..", "large-node/yocto/meta-bac/recipes-bac/fprime/files")
TRIM = os.path.join(RECIPE, "bac-event-log-trim")

# Name, bytes and age in minutes; the trim orders by modification time.
FILES = [
    ("ev_2_100_0.com", 300, 40),
    ("ev_2_100_0.com.CRC32", 4, 40),
    ("ev_2_200_0.com", 300, 30),
    ("ev_2_300_0.com", 300, 20),
    ("ev_2_400_0.com", 300, 10),
    ("notes.txt", 5000, 60),
]
CASES = [
    (1200, ["ev_2_100_0.com", "ev_2_100_0.com.CRC32", "ev_2_200_0.com", "ev_2_300_0.com", "ev_2_400_0.com", "notes.txt"]),
    (1000, ["ev_2_200_0.com", "ev_2_300_0.com", "ev_2_400_0.com", "notes.txt"]),
    (650, ["ev_2_300_0.com", "ev_2_400_0.com", "notes.txt"]),
    (100, ["notes.txt"]),
]


def run(directory, budget):
    return subprocess.run(["sh", TRIM, directory, str(budget)], capture_output=True, text=True).returncode


def unit(name):
    """The settings of a unit file, the values of a repeated key in order."""
    found = {}
    with open(os.path.join(RECIPE, name), encoding="utf-8") as text:
        for line in text:
            line = line.strip()
            if line and line[0] not in "#;[" and "=" in line:
                key, value = line.split("=", 1)
                found.setdefault(key, []).append(value)
    return found


wrong = []
with tempfile.TemporaryDirectory() as empty:
    if run(empty, 1000) != 0:
        wrong.append("an empty directory must exit 0")
for budget, kept in CASES:
    # BAC_LOG_DIR of /data/bac-sbc.env may name a directory with a space in it.
    for sub in ("log", "log 1"):
        with tempfile.TemporaryDirectory() as work:
            where = os.path.join(work, sub)
            os.mkdir(where)
            now = time.time()
            for name, size, age in FILES:
                path = os.path.join(where, name)
                with open(path, "wb") as out:
                    out.write(b"\0" * size)
                os.utime(path, (now - age * 60, now - age * 60))
            code = run(where, budget)
            left = sorted(os.listdir(where))
            if code != 0 or left != kept:
                wrong.append(f"budget {budget} in '{sub}': exit {code}, left {left}, expected {kept}")
if subprocess.run(["sh", TRIM], capture_output=True).returncode == 0:
    wrong.append("no arguments must fail")
sbc, trim = unit("bac-sbc.service"), unit("bac-event-log-trim.service")
log_dir = [v for v in sbc.get("Environment", []) if v.startswith("BAC_LOG_DIR=")]
if not sbc.get("EnvironmentFile") or trim.get("EnvironmentFile") != sbc.get("EnvironmentFile"):
    wrong.append("the trim unit must read the environment file of bac-sbc.service")
if not log_dir or [v for v in trim.get("Environment", []) if v.startswith("BAC_LOG_DIR=")] != log_dir:
    wrong.append("the trim unit must default BAC_LOG_DIR as bac-sbc.service does")
if not any(v.startswith("BAC_LOG_BUDGET=") for v in trim.get("Environment", [])):
    wrong.append("the trim unit must default BAC_LOG_BUDGET")
if trim.get("ExecStart") != ["/usr/bin/bac-event-log-trim ${BAC_LOG_DIR} ${BAC_LOG_BUDGET}"]:
    wrong.append("the trim unit must pass BAC_LOG_DIR and BAC_LOG_BUDGET")
if "-l ${BAC_LOG_DIR}" not in " ".join(sbc.get("ExecStart", [])):
    wrong.append("bac-sbc.service must pass BAC_LOG_DIR to -l")
for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
