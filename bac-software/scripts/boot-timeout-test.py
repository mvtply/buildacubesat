#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of bac-boot-timeout: a boot that never reaches multi-user.target, and emergency mode, reboot after the same
time, the image installs both drop-ins where systemd reads them, and BAC-SBC-SDD-001 §10.4 says how long."""

import configparser
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAUC = os.path.join(ROOT, "large-node", "yocto", "meta-bac", "recipes-bac", "rauc-rpi")
RECIPE = os.path.join(RAUC, "bac-boot-timeout.bb")
TARGET = os.path.join(RAUC, "files", "50-bac-boot-timeout.conf")
EMERGENCY = os.path.join(RAUC, "files", "50-bac-emergency-reboot.conf")
MACHINE = os.path.join(ROOT, "large-node", "yocto", "meta-bac", "conf", "machine", "bac-cm5-carrier.conf")
SDD = os.path.join(ROOT, "large-node", "docs", "BAC-SBC-SDD-001.md")


def read(path):
    try:
        with open(path, encoding="utf-8") as text:
            return text.read()
    except FileNotFoundError:
        return ""


def unit(path):
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    parser.read_string(read(path))
    return {section: dict(parser[section]) for section in parser.sections()}


def minutes(value):
    match = re.fullmatch(r"(\d+)min", value or "")
    return int(match.group(1)) if match else None


wrong = []
target = unit(TARGET)
emergency = unit(EMERGENCY)
if target.get("Unit", {}).get("JobTimeoutAction") != "reboot" or minutes(target.get("Unit", {}).get("JobTimeoutSec")) is None:
    wrong.append(f"multi-user.target needs JobTimeoutSec in minutes and JobTimeoutAction=reboot, not {target}")
if emergency.get("Unit", {}).get("FailureAction") != "reboot" or minutes(emergency.get("Service", {}).get("RuntimeMaxSec")) is None:
    wrong.append(f"emergency.service needs RuntimeMaxSec in minutes and FailureAction=reboot, not {emergency}")
timeout = minutes(target.get("Unit", {}).get("JobTimeoutSec"))
if timeout != minutes(emergency.get("Service", {}).get("RuntimeMaxSec")):
    wrong.append("a stuck boot and emergency mode must reboot after the same time")

recipe = read(RECIPE)
for name, directory in (("50-bac-boot-timeout.conf", "multi-user.target.d"), ("50-bac-emergency-reboot.conf", "emergency.service.d")):
    path = f"${{systemd_system_unitdir}}/{directory}/{name}"
    if f"file://{name}" not in recipe or f"{path}" not in recipe.split("FILES:${PN}")[-1] \
            or f"${{D}}${{systemd_system_unitdir}}/{directory}/" not in recipe:
        wrong.append(f"bac-boot-timeout must install {name} as {path}")
if "bac-boot-timeout" not in " ".join(re.findall(r'^IMAGE_INSTALL:append = "(.*?)"', read(MACHINE), flags=re.M | re.S)).split():
    wrong.append("the image must install bac-boot-timeout")

section = re.search(r"^### 10\.4 .*?(?=^## |^### )", read(SDD), flags=re.M | re.S)
if not section or f"reboots after {timeout} minutes" not in section.group(0) \
        or f"JobTimeoutSec={timeout}min" not in section.group(0) or f"RuntimeMaxSec={timeout}min" not in section.group(0):
    wrong.append(f"BAC-SBC-SDD-001 §10.4 must say that both reboot after {timeout} minutes, and how")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
