# SPDX-License-Identifier: Apache-2.0

SUMMARY = "Device tree overlays of the CM5 carrier that no firmware package ships"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = "file://bac-u203-wdi-overlay.dts file://bac-tcal9538-overlay.dts file://bac-csi2-power-overlay.dts"
BAC_DTOVERLAYS = "bac-u203-wdi bac-tcal9538 bac-csi2-power"

DEPENDS = "dtc-native"
INHIBIT_DEFAULT_DEPS = "1"
PACKAGE_ARCH = "${MACHINE_ARCH}"

inherit deploy

do_configure[noexec] = "1"

do_compile() {
    for overlay in ${BAC_DTOVERLAYS}; do
        dtc -@ -I dts -O dtb -o ${B}/$overlay.dtbo ${WORKDIR}/$overlay-overlay.dts
    done
}

do_install[noexec] = "1"

do_deploy() {
    for overlay in ${BAC_DTOVERLAYS}; do
        install -m 0644 ${B}/$overlay.dtbo ${DEPLOYDIR}/$overlay.dtbo
    done
}

addtask deploy after do_compile before do_build
