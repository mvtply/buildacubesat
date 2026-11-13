# SPDX-License-Identifier: Apache-2.0

FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI += "file://50-bac-data.conf"

# The host keys live in /data/ssh, where sshdgenkeys.service makes them on the first boot.
do_install:append() {
    sed -i -e 's:^#HostKey /etc/ssh/:HostKey /data/ssh/:' ${D}${sysconfdir}/ssh/sshd_config
    [ "$(grep -c '^HostKey /data/ssh/ssh_host_[a-z0-9]*_key$' ${D}${sysconfdir}/ssh/sshd_config)" = 3 ]
    install -d ${D}${systemd_system_unitdir}/sshdgenkeys.service.d
    install -m 0644 ${WORKDIR}/50-bac-data.conf ${D}${systemd_system_unitdir}/sshdgenkeys.service.d/
}

FILES:${PN}-sshd += "${systemd_system_unitdir}/sshdgenkeys.service.d/50-bac-data.conf"
