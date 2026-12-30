# SPDX-License-Identifier: Apache-2.0

SUMMARY = "Persistent journal on the /data partition"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

inherit systemd

SRC_URI = " \
    file://bac-journal-data.service \
    file://50-bac-journal-data.conf \
    file://bac-journal-prune \
    file://bac-journal-prune.service \
"

SYSTEMD_SERVICE:${PN} = "bac-journal-data.service bac-journal-prune.service"

do_install() {
    install -d ${D}${systemd_system_unitdir} ${D}${nonarch_libdir}/systemd/journald.conf.d
    install -m 0644 ${WORKDIR}/bac-journal-data.service ${D}${systemd_system_unitdir}/
    install -m 0644 ${WORKDIR}/50-bac-journal-data.conf ${D}${nonarch_libdir}/systemd/journald.conf.d/
    install -m 0644 ${WORKDIR}/bac-journal-prune.service ${D}${systemd_system_unitdir}/
    install -d ${D}${libexecdir}
    install -m 0755 ${WORKDIR}/bac-journal-prune ${D}${libexecdir}/
}

FILES:${PN} = " \
    ${systemd_system_unitdir}/bac-journal-data.service \
    ${nonarch_libdir}/systemd/journald.conf.d/50-bac-journal-data.conf \
    ${systemd_system_unitdir}/bac-journal-prune.service \
    ${libexecdir}/bac-journal-prune \
"
