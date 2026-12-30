# SPDX-License-Identifier: Apache-2.0

SUMMARY = "Apply /data/boot/config-user.txt to the firmware slot of the running boot"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = "file://bac-config-user"

RDEPENDS:${PN} = "dtc"

do_install() {
    install -d ${D}${bindir}
    install -m 0755 ${WORKDIR}/bac-config-user ${D}${bindir}/bac-config-user
}
