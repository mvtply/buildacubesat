# SPDX-License-Identifier: Apache-2.0

SUMMARY = "Configuration library for the Raspberry Pi ISP (PiSP), used by libcamera's rpi/pisp pipeline"
HOMEPAGE = "https://github.com/raspberrypi/libpisp"
LICENSE = "BSD-2-Clause & GPL-2.0-only & GPL-2.0-or-later"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3417a46e992fdf62e5759fba9baef7a7 \
                    file://LICENSES/GPL-2.0-only.txt;md5=b234ee4d69f5fce4486a80fdaf4a4263 \
                    file://LICENSES/GPL-2.0-or-later.txt;md5=fed54355545ffd980b814dab4a3b312c"

SRC_URI = "git://github.com/raspberrypi/libpisp.git;protocol=https;branch=main"
# The v1.3.0 tag.
SRCREV = "9ba67e6680f03f31f2b1741a53e8fd549be82cbe"
S = "${WORKDIR}/git"

DEPENDS = "nlohmann-json"

inherit meson pkgconfig

EXTRA_OEMESON += "-Dlogging=disabled"

# build_rpath leaves the source path in the library's string table after the install drops the entry.
do_configure:prepend() {
    sed -i '/build_rpath : meson.project_source_root(),/d' ${S}/src/meson.build
}
