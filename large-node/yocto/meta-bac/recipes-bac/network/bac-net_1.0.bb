# SPDX-License-Identifier: Apache-2.0
#
# BAC CubeSat — SBC network configuration.
#
# DHCP on the LAN, CAN bus bring-up, and WiFi:
#   - eth0:  DHCP, its route ahead of wlan0's
#   - wlan0: DHCP (associates to the configured AP)
#   - bac-can1: CAN 1 (U1002, SPI0 CE0), brought up at 500 kbps (matches the MCU CAN configuration)
#   - bac-can2: CAN 2 (U1003, SPI0 CE1), the same at 500 kbps, the failover bus
#   Two .link files name the controllers by chip select, since the kernel's canN follow the probe order.
#
# bac-net-data puts each /data/network/*.network in place of the image's file of its name.
#
# Networking is handled by systemd-networkd + wpa_supplicant. WiFi credentials
# are NOT stored in the rootfs: the supplicant config at
# /etc/wpa_supplicant/wpa_supplicant-wlan0.conf is a symlink to
# /data/wpa_supplicant-wlan0.conf (persistent partition), which is seeded from a
# placeholder template on first boot. Each developer populates that file with
# their own SSID/PSK; it survives OTA updates and never enters git.

SUMMARY = "BAC CubeSat SBC network configuration (DHCP, CAN, WiFi)"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

inherit systemd

SRC_URI = " \
    file://10-eth0.network \
    file://20-wlan0.network \
    file://10-bac-can1.link \
    file://11-bac-can2.link \
    file://30-bac-can1.network \
    file://31-bac-can2.network \
    file://bac-net-data \
    file://bac-net-data.service \
    file://wpa_supplicant-wlan0.conf.example \
    file://bac-net-data.conf \
"

# Without regulatory.db the kernel ignores the country that wpa_supplicant sets and stays in the world domain.
RDEPENDS:${PN} = "wpa-supplicant wireless-regdb-static"

SYSTEMD_SERVICE:${PN} = "bac-net-data.service"

do_install() {
    install -d ${D}${nonarch_libdir}/systemd/network
    install -m 0644 ${WORKDIR}/10-eth0.network  ${D}${nonarch_libdir}/systemd/network/
    install -m 0644 ${WORKDIR}/20-wlan0.network ${D}${nonarch_libdir}/systemd/network/
    install -m 0644 ${WORKDIR}/10-bac-can1.link ${D}${nonarch_libdir}/systemd/network/
    install -m 0644 ${WORKDIR}/11-bac-can2.link ${D}${nonarch_libdir}/systemd/network/
    install -m 0644 ${WORKDIR}/30-bac-can1.network ${D}${nonarch_libdir}/systemd/network/
    install -m 0644 ${WORKDIR}/31-bac-can2.network ${D}${nonarch_libdir}/systemd/network/
    install -d ${D}${libexecdir} ${D}${systemd_system_unitdir}
    install -m 0755 ${WORKDIR}/bac-net-data ${D}${libexecdir}/bac-net-data
    install -m 0644 ${WORKDIR}/bac-net-data.service ${D}${systemd_system_unitdir}/

    # WiFi credentials live on the persistent /data partition, NOT in the rootfs.
    # Ship a placeholder template; tmpfiles (bac-net-data.conf) copies it to
    # /data/wpa_supplicant-wlan0.conf on first boot for the developer to fill in.
    install -d ${D}${datadir}/bac
    install -m 0644 ${WORKDIR}/wpa_supplicant-wlan0.conf.example \
        ${D}${datadir}/bac/wpa_supplicant-wlan0.conf.example

    install -d ${D}${nonarch_libdir}/tmpfiles.d
    install -m 0644 ${WORKDIR}/bac-net-data.conf ${D}${nonarch_libdir}/tmpfiles.d/bac-net-data.conf

    # wpa_supplicant@wlan0 reads /etc/wpa_supplicant/wpa_supplicant-wlan0.conf;
    # symlink it to the /data copy so credentials are never baked into the rootfs.
    # The /data copy is seeded by tmpfiles before wpa_supplicant starts.
    install -d ${D}${sysconfdir}/wpa_supplicant
    ln -sf /data/wpa_supplicant-wlan0.conf \
        ${D}${sysconfdir}/wpa_supplicant/wpa_supplicant-wlan0.conf

    # Enable wpa_supplicant@wlan0 at BUILD time so WiFi associates on the very
    # first boot. A first-boot `systemctl enable` (postinst below) only creates
    # the symlink, which takes effect on the *next* boot, so a freshly flashed
    # image would come up without WiFi until rebooted once. Baking the
    # multi-user.target.wants symlink here avoids that. (WantedBy=multi-user.target)
    install -d ${D}${sysconfdir}/systemd/system/multi-user.target.wants
    ln -sf ${systemd_system_unitdir}/wpa_supplicant@.service \
        ${D}${sysconfdir}/systemd/system/multi-user.target.wants/wpa_supplicant@wlan0.service
}

# Belt-and-suspenders: also enable on first boot. systemd-networkd/resolved are
# enabled by default in the image; wpa_supplicant@wlan0 is handled at build time
# above, so this is just a no-op safety net.
pkg_postinst_ontarget:${PN} () {
    systemctl enable systemd-networkd.service systemd-resolved.service wpa_supplicant@wlan0.service || true
}

FILES:${PN} = " \
    ${nonarch_libdir}/systemd/network \
    ${libexecdir}/bac-net-data \
    ${systemd_system_unitdir}/bac-net-data.service \
    ${datadir}/bac/wpa_supplicant-wlan0.conf.example \
    ${nonarch_libdir}/tmpfiles.d/bac-net-data.conf \
    ${sysconfdir}/wpa_supplicant/wpa_supplicant-wlan0.conf \
    ${sysconfdir}/systemd/system/multi-user.target.wants/wpa_supplicant@wlan0.service \
"
