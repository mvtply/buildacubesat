# SPDX-License-Identifier: Apache-2.0

SUMMARY = "Device tree overlays of the CM5 carrier that no firmware package ships"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = "file://bac-u203-wdi-overlay.dts"

DEPENDS = "dtc-native"
INHIBIT_DEFAULT_DEPS = "1"
PACKAGE_ARCH = "${MACHINE_ARCH}"

inherit deploy

do_configure[noexec] = "1"

do_compile() {
    dtc -@ -I dts -O dtb -o ${B}/bac-u203-wdi.dtbo ${WORKDIR}/bac-u203-wdi-overlay.dts
}

do_install[noexec] = "1"

do_deploy() {
    install -m 0644 ${B}/bac-u203-wdi.dtbo ${DEPLOYDIR}/bac-u203-wdi.dtbo
}

addtask deploy after do_compile before do_build
