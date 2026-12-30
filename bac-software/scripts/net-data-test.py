#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Table test of bac-net-data, which hands the network files of /data to systemd-networkd, of its unit, and of the
image's DHCP files."""

import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RECIPE = os.path.join(HERE, "..", "large-node/yocto/meta-bac/recipes-bac/network")
SCRIPT = os.path.join(RECIPE, "files", "bac-net-data")
NETWORK = ["20-wlan0.network", "25-usb0.network"]


def run(*args):
    return subprocess.run(["sh", SCRIPT, *args], capture_output=True, text=True).returncode


def settings(path):
    """Section, key and value of each setting of a systemd file, in order."""
    found, section = [], ""
    with open(path, encoding="utf-8") as text:
        for line in text:
            line = line.strip()
            if line.startswith("["):
                section = line.strip("[]")
            elif line and line[0] not in "#;" and "=" in line:
                found.append((section, *line.split("=", 1)))
    return found


def unit(name):
    """The settings of a unit file, the values of a repeated key in order."""
    found = {}
    for _, key, value in settings(os.path.join(RECIPE, "files", name)):
        found.setdefault(key, []).append(value)
    return found


def handed(data, links):
    """The entries of links, each the file of data it names; a link where the system has them."""
    names = sorted(os.listdir(links)) if os.path.isdir(links) else []
    for name in names:
        path = os.path.join(links, name)
        if os.name == "posix" and not os.path.islink(path):
            return names, f"{name} is no link"
        with open(path, encoding="utf-8") as got, open(os.path.join(data, name), encoding="utf-8") as want:
            if got.read() != want.read():
                return names, f"{name} is not the file of /data"
    return names, ""


wrong = []
with tempfile.TemporaryDirectory() as work:
    # BAC keeps /data/network, but a path with a space in it must work too.
    data = os.path.join(work, "data network")
    links = os.path.join(work, "run", "network")
    os.mkdir(data)
    for name in NETWORK + ["notes.txt"]:
        with open(os.path.join(data, name), "w", encoding="utf-8") as out:
            out.write(f"[Match]\nName={name}\n")
    os.mkdir(os.path.join(data, "old.network"))
    for start in (1, 2):
        code = run(data, links)
        names, problem = handed(data, links)
        if code != 0 or names != NETWORK or problem:
            wrong.append(f"start {start}: exit {code}, links {names} {problem}".strip())
with tempfile.TemporaryDirectory() as work:
    links = os.path.join(work, "links")
    if run(work, links) != 0 or os.listdir(links):
        wrong.append("a directory without network files must exit 0 and link nothing")
if run() == 0 or run(HERE) == 0:
    wrong.append("missing arguments must fail")
service = unit("bac-net-data.service")
if service.get("ExecStart") != ["/usr/libexec/bac-net-data /data/network /run/systemd/network"]:
    wrong.append("the unit must link /data/network into /run/systemd/network")
if "systemd-networkd.service" not in service.get("Before", []) or "data.mount" not in service.get("After", []):
    wrong.append("the unit must run after /data mounts and before systemd-networkd")
with open(os.path.join(RECIPE, "bac-net_1.0.bb"), encoding="utf-8") as text:
    recipe = text.read()
# /etc outranks /run, so a file of the image there would win over /data.
if "${sysconfdir}/systemd/network" in recipe or "${nonarch_libdir}/systemd/network" not in recipe:
    wrong.append("the image's network files must go to /usr/lib/systemd/network")
dhcp = []
for path in sorted(glob.glob(os.path.join(RECIPE, "files", "*.network"))):
    found = settings(path)
    if any(s == "Network" and k == "DHCP" and v.lower() in ("yes", "true", "on", "1", "ipv4") for s, k, v in found):
        dhcp.append(os.path.basename(path))
        if [v for s, k, v in found if s == "DHCPv4" and k == "ClientIdentifier"] != ["mac"]:
            wrong.append(f"{os.path.basename(path)} must send its MAC as the DHCP client ID")
if not {"10-eth0.network", "20-wlan0.network"} <= set(dhcp):
    wrong.append(f"eth0 and wlan0 must take their addresses from DHCP, the image's DHCP files are {dhcp}")
for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
