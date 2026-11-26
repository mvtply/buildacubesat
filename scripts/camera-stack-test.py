#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test of the CM5 camera path in meta-bac (#169): the RP1 CSI-2 receiver and the PiSP back end instead of the CM4's
unicam, the overlays that name the cameras and power J302, and libcamera with the rpi/pisp pipeline under rpicam-apps."""

import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LAYER = os.path.join(ROOT, "large-node", "yocto", "meta-bac")
MACHINE = os.path.join(LAYER, "conf", "machine", "bac-cm5-carrier.conf")
KERNEL = os.path.join(LAYER, "recipes-kernel", "linux", "files", "bac-camera.cfg")
OVERLAYS = os.path.join(LAYER, "recipes-bsp", "bac-dtoverlays")
MEDIA = os.path.join(LAYER, "recipes-multimedia")
SDD = os.path.join(ROOT, "large-node", "docs", "BAC-SBC-SDD-001.md")


def read(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as text:
            return text.read()
    except FileNotFoundError:
        return ""


def value(text, name):
    match = re.search(rf'^{re.escape(name)} = "(.*?)"$', text, flags=re.M)
    return match.group(1) if match else ""


def version(text):
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", value(text, "PV"))
    return tuple(int(number) for number in match.groups()) if match else (0, 0, 0)


wrong = []
machine = read(MACHINE)
installed = " ".join(re.findall(r'^IMAGE_INSTALL:append = "(.*?)"', machine, flags=re.M | re.S)).replace("\\", " ").split()
for module in ("rp1-cfe", "pisp-be", "imx708", "dw9807-vcm"):
    if f"kernel-module-{module}" not in installed:
        wrong.append(f"the image must install kernel-module-{module}")
kernel = read(KERNEL).split()
for option in ("CONFIG_VIDEO_RP1_CFE=m", "CONFIG_VIDEO_RASPBERRYPI_PISP_BE=m", "CONFIG_VIDEO_IMX708=m"):
    if option not in kernel:
        wrong.append(f"bac-camera.cfg must set {option}")
if "unicam" in machine.lower() or "unicam" in " ".join(kernel).lower():
    wrong.append("bcm2835-unicam is the CSI receiver of the CM4, which the CM5 does not have")

cameras = value(machine, "BAC_RPI_CAMERA_OVERLAYS").split("\\n")
for line in ("camera_auto_detect=0", "dtoverlay=imx708,cam0", "dtoverlay=imx708", "dtoverlay=bac-csi2-power"):
    if line not in cameras:
        wrong.append(f"config.txt must have {line}, since the firmware detects no camera on the carrier")
if "${BAC_RPI_CAMERA_OVERLAYS}" not in value(machine, "RPI_EXTRA_CONFIG").split("\\n"):
    wrong.append("RPI_EXTRA_CONFIG must carry BAC_RPI_CAMERA_OVERLAYS")
boot = " ".join(re.findall(r'^IMAGE_BOOT_FILES:append = "(.*)"$', machine, flags=re.M)).split()
for overlay in ("bac-csi2-power", "ov5647"):
    if f"{overlay}.dtbo;overlays/{overlay}.dtbo" not in boot:
        wrong.append(f"the boot partition must have overlays/{overlay}.dtbo")
recipe = read(os.path.join(OVERLAYS, "bac-dtoverlays.bb"))
if "bac-csi2-power" not in value(recipe, "BAC_DTOVERLAYS").split() or "file://bac-csi2-power-overlay.dts" not in recipe:
    wrong.append("bac-dtoverlays must build bac-csi2-power")
if "gpio = <&rp1_gpio 22 0>;" not in read(os.path.join(OVERLAYS, "files", "bac-csi2-power-overlay.dts")):
    wrong.append("bac-csi2-power must switch J302 with RP1 GPIO22")

libcamera = read(os.path.join(MEDIA, "libcamera", "libcamera_%.bbappend"))
if version(libcamera) < (0, 5, 0):
    wrong.append(f"libcamera must be 0.5.0 or later, where rpi/pisp came in, not {value(libcamera, 'PV') or 'scarthgap 0.4.0'}")
if value(libcamera, "LIBCAMERA_PIPELINES").split(",") != ["rpi/pisp"] or "-Dipas=rpi/pisp" not in libcamera:
    wrong.append("libcamera must build the rpi/pisp pipeline and IPA")
if not re.search(r'^PACKAGECONFIG:remove = "raspberrypi"$', libcamera, flags=re.M):
    wrong.append("meta-raspberrypi's raspberrypi config would pass -Dpipelines=rpi/vc4 after LIBCAMERA_PIPELINES")
if not re.search(r'^DEPENDS \+= "libpisp"$', libcamera, flags=re.M) or not glob.glob(os.path.join(MEDIA, "libpisp", "libpisp_*.bb")):
    wrong.append("libcamera must build on a libpisp recipe of meta-bac")
apps = read(os.path.join(MEDIA, "libcamera-apps", "libcamera-apps_%.bbappend"))
if version(apps) < (1, 5, 2):
    wrong.append(f"rpicam-apps must be 1.5.2 or later, for libcamera 0.5 and the IMX500 stages, not {value(apps, 'PV') or 'scarthgap 1.4.2'}")
for flag in re.findall(r'^PACKAGECONFIG\[\w+\] = "(.*)"$', apps, flags=re.M):
    if re.search(r"=(true|false)\b", flag):
        wrong.append(f"rpicam-apps takes enabled or disabled for its enable_* features: {flag}")

row = re.search(r"^\| Camera \|.*$", read(SDD), flags=re.M)
if not row or "unicam" in row.group(0) or "rpi/pisp" not in row.group(0):
    wrong.append("the camera row of BAC-SBC-SDD-001 §10.1 must describe the path of the CM5")

for case in wrong:
    print(f"wrong: {case}")
sys.exit(1 if wrong else 0)
