#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of bac-journal-prune: only directories of machine-ids neither slot has go, and nothing does when an id is unknown."""

import os
import subprocess
import sys
import tempfile

PRUNE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "large-node", "yocto", "meta-bac",
                     "recipes-bac", "journal", "files", "bac-journal-prune")
SELF, OTHER, DEAD, DEAD_HEX = "1" * 32, "2" * 32, "3" * 32, "ab" * 16
FILE_LIKE_ID = "c" * 32
ALL = sorted([SELF, OTHER, DEAD, DEAD_HEX, "notes", FILE_LIKE_ID])


def run(self_id, other_id):
    with tempfile.TemporaryDirectory() as work:
        for name in (SELF, OTHER, DEAD, DEAD_HEX, "notes"):
            os.mkdir(os.path.join(work, name))
        open(os.path.join(work, FILE_LIKE_ID), "w").close()
        env = dict(os.environ, BAC_JOURNAL_DIR=work, BAC_MACHINE_ID=self_id, BAC_OTHER_MACHINE_ID=other_id)
        code = subprocess.run(["sh", PRUNE], env=env, stdout=subprocess.DEVNULL).returncode
        return code, sorted(os.listdir(work))


wrong = []
for (self_id, other_id), expected in (
        ((SELF, OTHER), (0, sorted([SELF, OTHER, "notes", FILE_LIKE_ID]))),
        ((SELF, ""), (0, ALL)),
        (("", OTHER), (0, ALL)),
        ((SELF, "not-a-machine-id"), (0, ALL)),
        ((SELF, "2" * 31), (0, ALL))):
    got = run(self_id, other_id)
    if got != expected:
        wrong.append(f"self {self_id!r}, other {other_id!r}: {got}, expected {expected}")
for line in wrong:
    print(f"journal-prune-test: {line}")
sys.exit(1 if wrong else 0)
