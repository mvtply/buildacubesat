#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the CM5's Wi-Fi antenna in the image's config.txt: BAC_RPI_WIFI_ANT names one of the CM5's antenna
dtparams, and RPI_EXTRA_CONFIG takes it once, with no other antenna dtparam."""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MACHINE = os.path.join(HERE, "..", "large-node/yocto/meta-bac/conf/machine/bac-cm5-carrier.conf")
# CM5 datasheet, section 2.1: the antenna dtparams.
ANTENNAS = ("ant1", "ant2", "noant")


def variables(path):
    """Value of each one-line variable of a conf file, its :append values added in order."""
    found = {}
    with open(path, encoding="utf-8") as text:
        lines = re.findall(r'^([A-Z][A-Z0-9_]*)(:append)?\s*(\?=|=)\s*"(.*)"\s*$', text.read(), flags=re.M)
    for name, append, op, value in lines:
        if append:
            found[name] = found.get(name, "") + value
        elif op == "=" or name not in found:
            found[name] = value
    return found


def expand(value, found, depth=0):
    assert depth < 10, value

    def one(match):
        name = match[1]
        return expand(found[name], found, depth + 1) if name in found else match[0]

    return re.sub(r"\$\{(\w+)\}", one, value)


found = variables(MACHINE)
antenna = found.get("BAC_RPI_WIFI_ANT")
config = expand(found.get("RPI_EXTRA_CONFIG", ""), found).split("\\n")
wrong = []
if antenna not in ANTENNAS:
    wrong.append(f"BAC_RPI_WIFI_ANT is {antenna!r}, not one of {', '.join(ANTENNAS)}")
named = [line for line in config if line in [f"dtparam={a}" for a in ANTENNAS]]
if named != [f"dtparam={antenna}"]:
    wrong.append(f"config.txt must take dtparam={antenna} once, not {named}")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
