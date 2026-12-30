#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of systemd-timesyncd's clock on /data in the CM5 image: the drop-in that binds /data/timesync over its
state directory, the oneshot that makes /data/timesync for its user only on a mounted /data, the recipe and the
image."""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
META = os.path.join(HERE, "..", "large-node/yocto/meta-bac")
RECIPE = os.path.join(META, "recipes-bac", "timesync")
STATE = "/var/lib/systemd/timesync"
SOURCE = "/data/timesync"
# systemd-timesyncd.service of systemd 255 runs as this user, with StateDirectory=systemd/timesync.
USER = "systemd-timesync"
ONESHOT = "bac-timesync-data.service"
CONF = "/usr/share/bac/bac-timesync-data.conf"


def settings(path):
    """Section, key and value of each setting of a systemd file, in order."""
    found, section = [], ""
    with open(path, encoding="utf-8") as text:
        for line in text:
            line = line.strip()
            if line.startswith("["):
                section = line.strip("[]")
            elif line and line[0] not in "#;" and "=" in line:
                key, value = line.split("=", 1)
                found.append((section, key, value))
    return found


def values(path, section, key):
    return " ".join(v for s, k, v in settings(path) if s == section and k == key).split()


wrong = []
dropin = os.path.join(RECIPE, "files", "50-bac-data.conf")
binds = values(dropin, "Service", "BindPaths")
if binds != [f"-{SOURCE}:{STATE}"]:
    wrong.append(f"the drop-in must bind {SOURCE} over {STATE}, ignoring a missing /data, not {binds}")
for key in ("Wants", "After"):
    if ONESHOT not in values(dropin, "Unit", key):
        wrong.append(f"the drop-in must name {ONESHOT} in {key}=, so timesyncd starts once {SOURCE} is settled")

oneshot = os.path.join(RECIPE, "files", ONESHOT)
for section, key, want in (("Unit", "ConditionPathIsMountPoint", ["/data"]), ("Unit", "Wants", ["data.mount"]),
                           ("Service", "Type", ["oneshot"]),
                           ("Service", "ExecStart", ["systemd-tmpfiles", "--create", CONF])):
    if values(oneshot, section, key) != want:
        wrong.append(f"{ONESHOT} must have {key}={' '.join(want)}, not {values(oneshot, section, key)}")
for key, unit in (("After", "data.mount"), ("Before", "systemd-timesyncd.service")):
    if unit not in values(oneshot, "Unit", key):
        wrong.append(f"{ONESHOT} must have {unit} in {key}=")

with open(os.path.join(RECIPE, "files", "bac-timesync-data.conf"), encoding="utf-8") as text:
    lines = [line.split() for line in text if line.strip() and not line.lstrip().startswith("#")]
if lines != [["d", SOURCE, "0755", USER, USER, "-"]]:
    wrong.append(f"{CONF} must make {SOURCE} for {USER} and nothing else, not {lines}")

with open(os.path.join(RECIPE, "bac-timesync-data.bb"), encoding="utf-8") as text:
    recipe = text.read()
for name, where in (("50-bac-data.conf", "${systemd_system_unitdir}/systemd-timesyncd.service.d/"),
                    (ONESHOT, "${systemd_system_unitdir}/"),
                    ("bac-timesync-data.conf", "${datadir}/bac/")):
    install = rf"\$\{{WORKDIR\}}/{re.escape(name)} +\$\{{D\}}{re.escape(where)}"
    if f"file://{name}" not in recipe or not re.search(install, recipe):
        wrong.append(f"the recipe must fetch {name} and install it in {where}")
if "tmpfiles.d" in recipe:
    wrong.append("nothing of the recipe goes to tmpfiles.d: systemd-tmpfiles-setup does not wait for /data")
if not re.search(rf'^SYSTEMD_SERVICE:\$\{{PN\}} = "{re.escape(ONESHOT)}"$', recipe, flags=re.M):
    wrong.append(f"the recipe must enable {ONESHOT}")
with open(os.path.join(META, "conf", "machine", "bac-cm5-carrier.conf"), encoding="utf-8") as text:
    if not re.search(r"^\s+bac-timesync-data \\$", text.read(), flags=re.M):
        wrong.append("the image must install bac-timesync-data")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
