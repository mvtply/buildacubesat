# SPDX-License-Identifier: Apache-2.0
#
# BAC CubeSat — NASA F Prime flight software (BacSbc) packaging recipe.
#
# F Prime is cross-compiled OUTSIDE Yocto using the F Prime aarch64-linux
# toolchain (with libcsp/SocketCAN statically linked). This recipe packages
# the resulting prebuilt aarch64 binary into the image and autostarts it.
#
# Build the binary first (on the host):
#   cd large-node/fprime && export ARM_TOOLS_PATH=/opt/toolchains/gcc-arm-10.2-2020.11-x86_64-aarch64-none-linux-gnu
#   fprime-util generate aarch64-linux && fprime-util build aarch64-linux

SUMMARY = "NASA F Prime flight software (BacSbc) for the BAC CubeSat SBC"
HOMEPAGE = "https://fprime.jpl.nasa.gov"
# F Prime is Apache-2.0 and libcsp MIT. The two texts are copies from the versions BacSbc is built from.
LICENSE = "Apache-2.0 & MIT"
LIC_FILES_CHKSUM = " \
    file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10 \
    file://${WORKDIR}/NOTICE.fprime;md5=b816928c943f5a5380f6436e378a57ed \
    file://${WORKDIR}/LICENSE.libcsp;md5=e38286c6cb20ecbf85b80bb4af68efdc \
"

SRC_URI = " \
    file://bac-sbc.service \
    file://50-bac-gds-port.conf \
    file://bac-fprime-dirs.conf \
    file://bac-sbc.env.example \
    file://bac-thumbnail \
    file://90-bac.preset \
    file://bac-event-log-trim \
    file://bac-event-log-trim.service \
    file://bac-event-log-trim.timer \
    file://99-bac-sbc.rules \
    file://NOTICE.fprime \
    file://LICENSE.libcsp \
"

inherit systemd useradd
SYSTEMD_SERVICE:${PN} = "bac-sbc.service bac-event-log-trim.timer"
SYSTEMD_AUTO_ENABLE = "enable"

USERADD_PACKAGES = "${PN}"
GROUPADD_PARAM:${PN} = "--system spi; --system gpio"
# spi and gpio for the BNO086 on /dev/spidev1.0 and its gpiochip0 lines, video for the cameras.
USERADD_PARAM:${PN} = "--system --user-group --groups spi,gpio,video --home-dir /data/bac-sbc --no-create-home \
                       --shell /sbin/nologin bac-sbc"

RDEPENDS:${PN} = "libstdc++ jpeg-tools"

# Prebuilt binary not produced by the Yocto toolchain: relax the linker-flags
# QA check (it uses the ARM GNU toolchain's defaults, not Yocto LDFLAGS).
INSANE_SKIP:${PN} += "ldflags"

# Nothing to fetch/configure/compile — just package the prebuilt artifact.
do_configure[noexec] = "1"
do_compile[noexec] = "1"

# BAC_FPRIME_BUILD is outside SRC_URI: rerun do_install when these files change.
do_install[file-checksums] += "${BAC_FPRIME_BUILD}/bin/BacSbc:True ${BAC_FPRIME_BUILD}/dict/BacSbcTopologyDictionary.json:True"

do_install() {
    if [ ! -f "${BAC_FPRIME_BUILD}/bin/BacSbc" ]; then
        bbfatal "BacSbc binary not found at ${BAC_FPRIME_BUILD}/bin/BacSbc — cross-compile it first (fprime-util build aarch64-linux)."
    fi

    install -d ${D}${bindir}
    install -m 0755 ${BAC_FPRIME_BUILD}/bin/BacSbc ${D}${bindir}/bac-sbc

    # The GDS needs the topology dictionary; a missing one is as fatal as a
    # missing binary, so fail the build instead of silently shipping without it.
    if [ ! -f "${BAC_FPRIME_BUILD}/dict/BacSbcTopologyDictionary.json" ]; then
        bbfatal "BacSbc topology dictionary not found at ${BAC_FPRIME_BUILD}/dict/BacSbcTopologyDictionary.json — cross-compile it first (fprime-util build aarch64-linux)."
    fi
    install -d ${D}${sysconfdir}/fprime
    install -m 0644 ${BAC_FPRIME_BUILD}/dict/BacSbcTopologyDictionary.json ${D}${sysconfdir}/fprime/

    install -d ${D}${systemd_system_unitdir}
    install -m 0644 ${WORKDIR}/bac-sbc.service ${D}${systemd_system_unitdir}/bac-sbc.service
    install -m 0644 ${WORKDIR}/bac-event-log-trim.service ${D}${systemd_system_unitdir}/
    install -m 0644 ${WORKDIR}/bac-event-log-trim.timer ${D}${systemd_system_unitdir}/
    install -m 0755 ${WORKDIR}/bac-event-log-trim ${D}${bindir}/

    # /cf, /cf/images for F Prime data products (created at boot by systemd-tmpfiles)
    install -d ${D}${nonarch_libdir}/tmpfiles.d
    install -m 0644 ${WORKDIR}/bac-fprime-dirs.conf ${D}${nonarch_libdir}/tmpfiles.d/bac-fprime-dirs.conf

    # Preview helper run by CamCapture after every capture.
    install -m 0755 ${WORKDIR}/bac-thumbnail ${D}${bindir}/bac-thumbnail

    # Enable the stock tmpfiles cleaner.
    install -d ${D}${systemd_unitdir}/system-preset
    install -m 0644 ${WORKDIR}/90-bac.preset ${D}${systemd_unitdir}/system-preset/90-bac.preset

    # GDS config template, seeded to /data/bac-sbc.env on first boot (tmpfiles).
    install -d ${D}${datadir}/bac
    install -m 0644 ${WORKDIR}/bac-sbc.env.example ${D}${datadir}/bac/bac-sbc.env.example

    install -d ${D}${nonarch_base_libdir}/udev/rules.d
    install -m 0644 ${WORKDIR}/99-bac-sbc.rules ${D}${nonarch_base_libdir}/udev/rules.d/

    install -d ${D}${nonarch_libdir}/sysctl.d
    install -m 0644 ${WORKDIR}/50-bac-gds-port.conf ${D}${nonarch_libdir}/sysctl.d/
}

FILES:${PN} = " \
    ${bindir}/bac-sbc \
    ${bindir}/bac-thumbnail \
    ${bindir}/bac-event-log-trim \
    ${sysconfdir}/fprime \
    ${systemd_system_unitdir}/bac-sbc.service \
    ${systemd_system_unitdir}/bac-event-log-trim.service \
    ${systemd_system_unitdir}/bac-event-log-trim.timer \
    ${nonarch_libdir}/tmpfiles.d/bac-fprime-dirs.conf \
    ${systemd_unitdir}/system-preset/90-bac.preset \
    ${datadir}/bac/bac-sbc.env.example \
    ${nonarch_base_libdir}/udev/rules.d/99-bac-sbc.rules \
    ${nonarch_libdir}/sysctl.d/50-bac-gds-port.conf \
"
