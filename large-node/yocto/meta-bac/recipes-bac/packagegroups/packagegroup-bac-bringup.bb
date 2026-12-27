# SPDX-License-Identifier: Apache-2.0
SUMMARY = "Bench tools for bringing up a BAC CM5 carrier"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

inherit packagegroup

RDEPENDS:${PN} = " \
    can-utils \
    i2c-tools \
    libgpiod-tools \
    spitools \
    nvme-cli \
    pciutils \
    usbutils \
    ethtool \
    memtester \
    stress-ng \
    v4l-utils \
    media-ctl \
"
