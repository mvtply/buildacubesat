#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the development image switch: meta-bac opens root only with BAC_DEV_IMAGE = "1" and says so in the image
and the bundle, a locked image refuses the features that open it, nothing else in the layer or the build guide opens
it, and the GDS listens on its own host only."""

import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LAYER = os.path.join(ROOT, "large-node", "yocto", "meta-bac")
IMAGE = os.path.join(LAYER, "recipes-core", "images", "core-image-minimal.bbappend")
BUNDLE = os.path.join(LAYER, "recipes-bac", "rauc-rpi", "bac-update-bundle.bb")
GDS = os.path.join(ROOT, "large-node", "fprime", "BacSbc", "fprime-gds.yml")
SUM = os.path.join(ROOT, "large-node", "docs", "BAC-SBC-SUM-001.md")
BENCH = os.path.join(LAYER, "recipes-bac", "packagegroups", "packagegroup-bac-bringup.bb")
ROOT_FEATURES = {"empty-root-password", "allow-empty-password", "allow-root-login"}
OPENS_ROOT = ROOT_FEATURES | {"debug-tweaks"}


class Data:
    """The one bitbake datastore call the inline Python of these files makes."""

    def __init__(self, dev):
        self.dev = dev

    def getVar(self, name):
        return self.dev if name == "BAC_DEV_IMAGE" else ""


def read(path):
    with open(path, encoding="utf-8", errors="ignore") as text:
        return text.read()


def expand(value, dev):
    return re.sub(r"\$\{@(.*?)\}", lambda m: str(eval(m.group(1), {"d": Data(dev)})), value)


def features(recipe, dev):
    found = set()
    for value in re.findall(r'^IMAGE_FEATURES \+= "(.*)"$', recipe, flags=re.M):
        found |= set(expand(value, dev).split())
    return found


wrong = []
if not re.search(r'^BAC_DEV_IMAGE \?\?= "1"$', read(os.path.join(LAYER, "conf", "layer.conf")), flags=re.M):
    wrong.append('layer.conf must default BAC_DEV_IMAGE to "1", weakly, so local.conf decides')
image = read(IMAGE)
for dev, expected in (("1", ROOT_FEATURES | {"ssh-server-openssh"}), ("0", {"ssh-server-openssh"})):
    if features(image, dev) != expected:
        wrong.append(f"with BAC_DEV_IMAGE {dev!r} the image must have {sorted(expected)}, not {sorted(features(image, dev))}")
conflict = re.search(r'^inherit features_check\nCONFLICT_IMAGE_FEATURES = "(.*)"$', image, flags=re.M)
refused = {dev: set(expand(conflict.group(1), dev).split()) for dev in "01"} if conflict else None
if refused != {"0": OPENS_ROOT, "1": set()}:
    wrong.append(f"a locked image, and only that one, must refuse {sorted(OPENS_ROOT)} with features_check, found "
                 f"{refused or 'no inherit with CONFLICT_IMAGE_FEATURES right below it'}")
label = re.search(r"bac_label_dev_image\(\) \{(.*?)\n\}", image, flags=re.S)
if not label or '"${BAC_DEV_IMAGE}" = "1"' not in label.group(1) or "/motd" not in label.group(1) \
        or "/issue" not in label.group(1) or 'ROOTFS_POSTPROCESS_COMMAND += "bac_label_dev_image;"' not in image:
    wrong.append("the image must say in /etc/motd and /etc/issue that it is a development image")
description = re.search(r'^RAUC_BUNDLE_DESCRIPTION = "(.*)"$', read(BUNDLE), flags=re.M)
if not description or "development image" not in expand(description.group(1), "1") \
        or "development image" in expand(description.group(1), "0"):
    wrong.append("the bundle's description must say whether the image is a development image")
for path in glob.glob(os.path.join(LAYER, "**", "*"), recursive=True):
    if os.path.isfile(path) and path != IMAGE and OPENS_ROOT & set(re.findall(r"[a-z-]+", read(path))):
        wrong.append(f"{os.path.relpath(path, ROOT)} must leave root access to BAC_DEV_IMAGE")
guide = re.search(r"`conf/local.conf` must set:\n\n```\n(.*?)```", read(SUM), flags=re.S)
if not guide or "EXTRA_IMAGE_FEATURES" in guide.group(1):
    wrong.append("the local.conf of BAC-SBC-SUM-001 must leave root access to BAC_DEV_IMAGE")
gds = "\n".join(line for line in read(GDS).splitlines() if not line.lstrip().startswith("#"))
binds = dict(re.findall(r"^  (ip-address|gui-addr): (\S+)$", gds, flags=re.M))
if binds != {"ip-address": "127.0.0.1", "gui-addr": "127.0.0.1"} or "0.0.0.0" in gds:
    wrong.append(f"fprime-gds.yml must bind the link and the GUI to 127.0.0.1, not {binds}")
installs = re.findall(r'^IMAGE_INSTALL \+= "(.*)"$', image, flags=re.M)
bench = {dev: "packagegroup-bac-bringup" in " ".join(expand(value, dev) for value in installs).split() for dev in "01"}
if bench != {"0": False, "1": True} or image.count("packagegroup-bac-bringup") != 1:
    wrong.append(f"the bench tools must come with a development image and only with it, found {bench}")
if not {"memtester", "stress-ng"} <= set(read(BENCH).split()):
    wrong.append("the bench tools must have memtester and stress-ng")
for path in glob.glob(os.path.join(LAYER, "**", "*"), recursive=True):
    if os.path.isfile(path) and path not in (IMAGE, BENCH) \
            and {"packagegroup-bac-bringup", "stress-ng"} & set(re.findall(r"[a-z-]+", read(path))):
        wrong.append(f"{os.path.relpath(path, ROOT)} must leave the bench tools to BAC_DEV_IMAGE")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
