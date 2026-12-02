# SPDX-License-Identifier: Apache-2.0

SUMMARY = "Hold RAUC's mark-good until BacSbc and a CAN interface are up, and sync it to /boot"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = " \
    file://bac-boot-check \
    file://bac-boot-check.service \
    file://50-bac-sync.conf \
"

inherit systemd
SYSTEMD_SERVICE:${PN} = "bac-boot-check.service"
SYSTEMD_AUTO_ENABLE = "enable"

RDEPENDS:${PN} = "dtc rauc-mark-good"

do_install() {
    install -d ${D}${libexecdir} ${D}${systemd_system_unitdir}/rauc-mark-good.service.d
    install -m 0755 ${WORKDIR}/bac-boot-check ${D}${libexecdir}/bac-boot-check
    install -m 0644 ${WORKDIR}/bac-boot-check.service ${D}${systemd_system_unitdir}/
    install -m 0644 ${WORKDIR}/50-bac-sync.conf ${D}${systemd_system_unitdir}/rauc-mark-good.service.d/
}

FILES:${PN} = " \
    ${libexecdir}/bac-boot-check \
    ${systemd_system_unitdir}/bac-boot-check.service \
    ${systemd_system_unitdir}/rauc-mark-good.service.d/50-bac-sync.conf \
"
