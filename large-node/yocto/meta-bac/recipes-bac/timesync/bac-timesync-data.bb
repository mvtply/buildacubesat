# SPDX-License-Identifier: Apache-2.0

SUMMARY = "The clock systemd-timesyncd saves, on the /data partition"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

inherit systemd

SRC_URI = " \
    file://50-bac-data.conf \
    file://bac-timesync-data.conf \
    file://bac-timesync-data.service \
"

SYSTEMD_SERVICE:${PN} = "bac-timesync-data.service"

do_install() {
    install -d ${D}${systemd_system_unitdir}/systemd-timesyncd.service.d ${D}${datadir}/bac
    install -m 0644 ${WORKDIR}/50-bac-data.conf ${D}${systemd_system_unitdir}/systemd-timesyncd.service.d/
    install -m 0644 ${WORKDIR}/bac-timesync-data.service ${D}${systemd_system_unitdir}/
    install -m 0644 ${WORKDIR}/bac-timesync-data.conf ${D}${datadir}/bac/
}

FILES:${PN} = " \
    ${systemd_system_unitdir}/systemd-timesyncd.service.d/50-bac-data.conf \
    ${systemd_system_unitdir}/bac-timesync-data.service \
    ${datadir}/bac/bac-timesync-data.conf \
"
