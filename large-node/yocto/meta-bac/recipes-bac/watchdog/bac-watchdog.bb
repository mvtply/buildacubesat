# SPDX-License-Identifier: Apache-2.0

SUMMARY = "PID 1 feeds the CM5 carrier's watchdog U203 through /dev/watchdog-u203"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = " \
    file://99-bac-watchdog.rules \
    file://50-bac-watchdog.conf \
"

do_install() {
    install -d ${D}${nonarch_base_libdir}/udev/rules.d ${D}${nonarch_libdir}/systemd/system.conf.d
    install -m 0644 ${WORKDIR}/99-bac-watchdog.rules ${D}${nonarch_base_libdir}/udev/rules.d/
    install -m 0644 ${WORKDIR}/50-bac-watchdog.conf ${D}${nonarch_libdir}/systemd/system.conf.d/
}

FILES:${PN} = " \
    ${nonarch_base_libdir}/udev/rules.d/99-bac-watchdog.rules \
    ${nonarch_libdir}/systemd/system.conf.d/50-bac-watchdog.conf \
"
