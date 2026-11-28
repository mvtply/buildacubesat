#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Bundle hook: the firmware slot RAUC has just written takes the user's config.txt options from /data.
set -eu

src=${BAC_CONFIG_USER:-/data/boot/config-user.txt}

case "${1:-}" in
slot-post-install)
	[ "${RAUC_SLOT_CLASS:-}" = firmware ] || exit 0
	if [ -f "$src" ]; then
		cp "$src" "$RAUC_SLOT_MOUNT_POINT/config-user.txt"
	fi
	;;
esac
