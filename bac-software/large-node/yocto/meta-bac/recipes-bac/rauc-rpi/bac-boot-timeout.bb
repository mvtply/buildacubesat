# SPDX-License-Identifier: Apache-2.0

SUMMARY = "Reboot a boot that never reaches multi-user.target, and emergency mode, after 10 minutes"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = " \
    file://50-bac-boot-timeout.conf \
    file://50-bac-emergency-reboot.conf \
"

do_install() {
    install -d ${D}${systemd_system_unitdir}/multi-user.target.d ${D}${systemd_system_unitdir}/emergency.service.d
    install -m 0644 ${WORKDIR}/50-bac-boot-timeout.conf ${D}${systemd_system_unitdir}/multi-user.target.d/
    install -m 0644 ${WORKDIR}/50-bac-emergency-reboot.conf ${D}${systemd_system_unitdir}/emergency.service.d/
}

FILES:${PN} = " \
    ${systemd_system_unitdir}/multi-user.target.d/50-bac-boot-timeout.conf \
    ${systemd_system_unitdir}/emergency.service.d/50-bac-emergency-reboot.conf \
"
