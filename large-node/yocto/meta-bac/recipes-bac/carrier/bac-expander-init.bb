# SPDX-License-Identifier: Apache-2.0

SUMMARY = "bacBus outputs of the CM5 carrier's TCAL9538 low at boot"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = " \
    file://bac-expander-init \
    file://bac-expander-init@.service \
    file://99-bac-expander.rules \
"

RDEPENDS:${PN} = "libgpiod-tools"

do_install() {
    install -d ${D}${bindir} ${D}${systemd_system_unitdir} ${D}${nonarch_base_libdir}/udev/rules.d
    install -m 0755 ${WORKDIR}/bac-expander-init ${D}${bindir}/bac-expander-init
    install -m 0644 ${WORKDIR}/bac-expander-init@.service ${D}${systemd_system_unitdir}/
    install -m 0644 ${WORKDIR}/99-bac-expander.rules ${D}${nonarch_base_libdir}/udev/rules.d/
}

FILES:${PN} = " \
    ${bindir}/bac-expander-init \
    ${systemd_system_unitdir}/bac-expander-init@.service \
    ${nonarch_base_libdir}/udev/rules.d/99-bac-expander.rules \
"
