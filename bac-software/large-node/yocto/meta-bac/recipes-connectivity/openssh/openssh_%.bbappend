# SPDX-License-Identifier: Apache-2.0

FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI += "file://50-bac-data.conf"

# The host keys live in /data/ssh, where sshdgenkeys.service makes them on the first boot.
do_install:append() {
    sed -i -e 's:^#HostKey /etc/ssh/:HostKey /data/ssh/:' ${D}${sysconfdir}/ssh/sshd_config
    [ "$(grep -c '^HostKey /data/ssh/ssh_host_[a-z0-9]*_key$' ${D}${sysconfdir}/ssh/sshd_config)" = 3 ]
    # Root's keys may live in /data/ssh as well, the same in both RAUC slots; a Match block goes last.
    printf '\nMatch User root\n\tAuthorizedKeysFile .ssh/authorized_keys /data/ssh/authorized_keys\n' >> ${D}${sysconfdir}/ssh/sshd_config
    [ "$(tail -n 2 ${D}${sysconfdir}/ssh/sshd_config | head -n 1)" = "Match User root" ]
    install -d ${D}${systemd_system_unitdir}/sshdgenkeys.service.d
    install -m 0644 ${WORKDIR}/50-bac-data.conf ${D}${systemd_system_unitdir}/sshdgenkeys.service.d/
}

FILES:${PN}-sshd += "${systemd_system_unitdir}/sshdgenkeys.service.d/50-bac-data.conf"
