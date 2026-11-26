#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of how the image feeds the carrier watchdog U203 (TPS3813): its rising WDI edges must come at least the lower
boundary of its window apart and at most t_window apart. gpio-wdt toggles GPIO45, so a rising edge comes every second
ping, and the watchdog core pings every hw_margin_ms / 2 and never within min_hw_heartbeat_ms of the last ping."""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAYER = os.path.join(HERE, "..", "large-node/yocto/meta-bac")
OVERLAY = os.path.join(LAYER, "recipes-bsp/bac-dtoverlays/files/bac-u203-wdi-overlay.dts")
KERNEL = os.path.join(LAYER, "recipes-kernel/linux")
BBAPPEND = os.path.join(KERNEL, "linux-raspberrypi_%.bbappend")
PATCH = "0001-gpio_wdt-min_hw_heartbeat_ms.patch"
# Carrier README §8, worst cases: the lower boundary with WDR low, the shortest t_window.
LOWER_MS = 1400
WINDOW_MS = 11300


def read(path):
    with open(path, encoding="utf-8") as text:
        return text.read()


def number(text, name):
    found = re.findall(rf"^\s*{name}\s*=\s*<(\d+)>;", text, re.MULTILINE)
    return int(found[0]) if len(found) == 1 else None


wrong = []
dts = read(OVERLAY)
if not re.search(r'^\s*hw_algo\s*=\s*"toggle";', dts, re.MULTILINE):
    wrong.append("the overlay must keep hw_algo toggle, a rising edge every second ping")
low, high = number(dts, "min_hw_heartbeat_ms"), number(dts, "hw_margin_ms")
if low is None or high is None:
    wrong.append("the overlay must set min_hw_heartbeat_ms and hw_margin_ms once each")
else:
    if 2 * low < LOWER_MS:
        wrong.append(f"min_hw_heartbeat_ms {low} gives rising edges {2 * low} ms apart, under {LOWER_MS} ms")
    if high > WINDOW_MS:
        wrong.append(f"hw_margin_ms {high} gives rising edges {high} ms apart, past {WINDOW_MS} ms")
    if low >= high // 2:
        wrong.append(f"min_hw_heartbeat_ms {low} must stay under the core's ping interval, {high // 2} ms")
if not re.search(rf'^SRC_URI \+= "file://{re.escape(PATCH)}"$', read(BBAPPEND), re.MULTILINE):
    wrong.append(f"the kernel must take {PATCH}, which gives gpio-wdt min_hw_heartbeat_ms")
elif '"min_hw_heartbeat_ms", &priv->wdd.min_hw_heartbeat_ms' not in read(os.path.join(KERNEL, "files", PATCH)):
    wrong.append(f"{PATCH} must read min_hw_heartbeat_ms into the watchdog core")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
