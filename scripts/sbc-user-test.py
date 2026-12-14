#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the user BacSbc runs as: the recipe makes it, bac-sbc.service runs as it with real-time priorities and
no way back to root, and the directories and devices BacSbc writes to are its own, the TCAL9538's gpiochip not
among them."""

import os
import re
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FPRIME = os.path.join(HERE, "..", "large-node", "yocto", "meta-bac", "recipes-bac", "fprime")
FILES = os.path.join(FPRIME, "files")
RULES = "99-bac-sbc.rules"
# The devices BacSbc opens: the BNO086's spidev and RP1 lines, and the DMA heaps of rpicam-still.
DEVICES = {'SUBSYSTEM=="spidev"': "spidev devices", 'DRIVERS=="pinctrl-rp1"': "RP1's gpiochip",
           'SUBSYSTEM=="dma_heap"': "DMA heaps"}


def read(path):
    with open(path, encoding="utf-8") as text:
        return text.read()


def settings(path, section):
    found, current = [], ""
    for line in read(path).splitlines():
        line = line.strip()
        if line.startswith("["):
            current = line.strip("[]")
        elif current == section and line and line[0] not in "#;" and "=" in line:
            found.append(tuple(line.split("=", 1)))
    return found


def bitbake(recipe, name):
    match = re.search(rf'^{re.escape(name)} = "((?:[^"\\]|\\\n)*)"', recipe, flags=re.M)
    return " ".join(match.group(1).replace("\\\n", " ").split()) if match else ""


wrong = []
recipe = read(os.path.join(FPRIME, "bac-fprime_0.1.0.bb"))
if not re.search(r"^inherit .*\buseradd\b", recipe, flags=re.M) or bitbake(recipe, "USERADD_PACKAGES") != "${PN}":
    wrong.append("the recipe must make the user with the useradd class, in its own package")
made = {shlex.split(part)[-1] for part in bitbake(recipe, "GROUPADD_PARAM:${PN}").split(";") if part.strip()}
args = shlex.split(bitbake(recipe, "USERADD_PARAM:${PN}"))
user = args[-1] if args else ""
option = {name: value for name, value in zip(args, args[1:]) if name.startswith("--") and not value.startswith("--")}
groups = set(filter(None, option.get("--groups", "").split(",")))
home = option.get("--home-dir", "")
if "--system" not in args or "--user-group" not in args or option.get("--shell") != "/sbin/nologin":
    wrong.append("the user must be a system user, with a group of its own and no login shell")
if not groups <= made | {"video"}:
    wrong.append(f"the recipe must make the groups {sorted(groups - made - {'video'})} or take them from base-passwd")

service = settings(os.path.join(FILES, "bac-sbc.service"), "Service")
single = dict(service)
if single.get("User") != user or "Group" in single:
    wrong.append(f"bac-sbc.service must run as {user!r}, in its own group")
if single.get("LimitRTPRIO") != "99":
    wrong.append("bac-sbc.service must allow SCHED_RR up to 99, the top F Prime clamps the priorities to")
if single.get("NoNewPrivileges") != "yes":
    wrong.append("bac-sbc.service must keep its processes from gaining privileges through a setuid binary")
if single.get("WorkingDirectory", "").lstrip("-") != home:
    wrong.append(f"bac-sbc.service must run in {home!r}, where the relative PrmDb.dat and ./DpCat land")
for key, command in service:
    if key.startswith("Exec") and re.search(r"\bsed -i\b.*/data/bac-sbc\.env", command):
        if "+" not in re.match(r"[-+@:!]*", command).group(0):
            wrong.append(f"{key} edits the root-owned /data/bac-sbc.env, so it must run with full privileges")

defaults = dict(value.split("=", 1) for key, value in service if key == "Environment")
owned = {}
for line in read(os.path.join(FILES, "bac-fprime-dirs.conf")).splitlines():
    fields = line.split()
    if len(fields) >= 5 and not fields[0].startswith("#"):
        owned[fields[1]] = (fields[0], fields[3], fields[4])
for path in (defaults.get("BAC_IMAGE_DIR"), defaults.get("BAC_LOG_DIR"), home):
    if owned.get(path) != ("d", user, user):
        wrong.append(f"tmpfiles must make {path} a directory of {user!r}, which BacSbc cannot make on /data")
for path in ("/data", "/data/bac-sbc.env"):
    if owned.get(path, ("", "", ""))[1:] != ("root", "root"):
        wrong.append(f"{path} must stay root's, so BacSbc cannot change its own configuration")

rules_path = os.path.join(FILES, RULES)
rules = [line for line in read(rules_path).splitlines() if line and not line.startswith("#")] \
    if os.path.exists(rules_path) else []
for match, device in DEVICES.items():
    found = [line for line in rules if match in line]
    group = re.search(r'GROUP="([^"]+)"', found[0]).group(1) if len(found) == 1 else ""
    if group not in groups or 'MODE="0660"' not in found[0]:
        wrong.append(f"{RULES} must give the {device} to a group of {user!r}, read and write for the group only")
# A_3V3_BKP_EN, HDRM_EN and RF_EN on the TCAL9538 are the EPS's.
for line in rules:
    if not any(match in line for match in DEVICES):
        wrong.append(f"{RULES} must leave every other device to root, the TCAL9538's gpiochip among them: {line}")
if f"file://{RULES} " not in recipe or f"{RULES} ${{D}}${{nonarch_base_libdir}}/udev/rules.d/" not in recipe \
        or f"${{nonarch_base_libdir}}/udev/rules.d/{RULES} " not in recipe:
    wrong.append(f"the recipe must fetch {RULES}, install it in /usr/lib/udev/rules.d and package it")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
