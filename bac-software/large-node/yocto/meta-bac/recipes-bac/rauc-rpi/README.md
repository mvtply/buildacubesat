# RAUC A/B OTA for the BAC CM5 (firmware/tryboot)

A/B rootfs over the air for the Raspberry Pi CM5 on the BAC carrier, driven by
the **Raspberry Pi firmware bootloader** (no U-Boot).

## Why no U-Boot

U-Boot does not work on the CM5 (BCM2712). It has no PCIe support, so it stalls
enumerating the carrier NVMe, its console is on UART10 (effectively
un-debuggable), and it hangs at the boot logo. We use the RPi firmware as the
bootloader instead and let it pick the slot.

## How it works

The firmware reads `autoboot.txt` to choose the boot partition:

```
[all]
tryboot_a_b=1
boot_partition=2     # permanent slot (A=2, B=3)
[tryboot]
boot_partition=3     # one-shot slot used on a tryboot reboot
```

`config.txt` selects the per-slot kernel cmdline via the `[boot_partition=N]`
conditional (firmware >= 2025-03-10): `boot_partition=2` -> `cmdline-a.txt`
(root=p5, `rauc.slot=A`), `boot_partition=3` -> `cmdline-b.txt` (root=p6,
`rauc.slot=B`). The file ends with `[all]`, so a line added at its end applies to both slots.

RAUC uses a custom bootloader backend (`bootloader=custom`) that reads/writes
`autoboot.txt` and sets the one-shot tryboot flag via `vcmailbox`. On a
successful boot `rauc status mark-good`, run by `rauc-mark-good.service`,
promotes the slot permanently.

`rauc-mark-good.service` waits for `boot-complete.target`, which
`bac-boot-check.service` (`bac-boot-check.bb`) holds until `bac-sbc` has run with
no restart and a CAN interface has been up, together, for 30 s, within 120 s. If
that fails on an update's tryboot, it reboots and the firmware boots the old slot;
on a committed slot it only fails. A drop-in of `rauc-mark-good.service` syncs
after the mark, since `/boot` is a vfat mounted without `sync`.

### Partition layout (`wic/bac-cm5-rauc-fw.wks.in`)

| part | mount | role |
|------|-------|------|
| p1   | /boot | firmware, autoboot.txt, cmdline-a/b |
| p2   | (fw_a)| slot A firmware/boot |
| p3   | (fw_b)| slot B firmware/boot |
| p5   | /     | rootfs slot A |
| p6   | /     | rootfs slot B |
| p7   | /data | persistent state (survives updates) |

### Recipes

- `rauc-rpi-firmware-backend.bb`  custom RAUC backend (Rtone).
- `bac-rauc-boot.bb`              deploys autoboot.txt + cmdline-a/b to the image.
- `bac-update-bundle.bb`          builds the `.raucb` update bundle (plain format).
- `../../recipes-core/rauc/`      rauc daemon config (system.conf) + keyring.
- `../../recipes-kernel/linux/files/squashfs.cfg`  CONFIG_SQUASHFS (plain bundles).

The bundle is **plain** format (not verity): the image has no device-mapper, and
the kernel ships SQUASHFS so RAUC can mount the bundle.

Its version is the `projectVersion` of the packaged BacSbc (`BAC_FPRIME_BUILD`
in `conf/layer.conf`), so `rauc status` names the same build as the flight
software; the bundle's `build` field keeps the time of the build.

## What the OTA covers

The bundle ships **both** the rootfs and the boot/firmware partition
(`RAUC_BUNDLE_SLOTS = "rootfs firmware"`). RAUC installs each into the matching
inactive slot: the rootfs into `rootfs.{0,1}` (p5/p6) and the boot files
(kernel, dtbs, overlays, `config.txt`, `cmdline-a/b.txt`) into the parented
`firmware.{0,1}` (p2/p3). So a kernel or boot-config change IS delivered over the
air with A/B rollback. `bac-bootfs.bb` builds the firmware vfat image from the
same `${IMAGE_BOOT_FILES}` wic uses, so an OTA'd boot partition can never drift
from a freshly flashed one.

> **p1 (bootsel) is not a RAUC slot.** It only holds the `autoboot.txt`
> *selector* the firmware reads first; the custom backend flips it (tryboot). The
> actual per-slot `config.txt`/kernel/cmdline live on p2/p3 and are what the OTA
> updates. p1 is written only at flash time.

## Dev signing keys (run this before building)

Signing keys are gitignored and never committed. Generate a local dev keypair
once:

```sh
./files/keys/generate-dev-keys.sh
```

This writes `ca.key.pem` (private), `ca.cert.pem`, and the trusted
`recipes-core/rauc/files/keyring.pem`. Production uses a separate, securely
managed key that never lives in this repo.

## OTA workflow

```sh
# on the build host
bitbake core-image-minimal bac-update-bundle
# on the target
rauc install /path/to/bundle.raucb     # writes the inactive slot, arms tryboot
reboot                                  # WARM reboot (see note below)
rauc status                             # -> Booted from rootfs.1 (B), Activated once bac-boot-check passes
journalctl -u bac-boot-check            # what held or failed the mark
```

> **Important:** the tryboot flag is volatile. A cold power-cycle clears it and
> the board boots the old slot. Always use a **warm reboot** (`reboot`) to
> confirm an update.
>
> If the first boot of an update hangs, that power cycle is the way back: the
> firmware boots the old slot, since nothing committed the new one. A boot that
> stops short of `multi-user.target`, or sits in emergency mode, reboots by itself
> after 10 minutes (`bac-boot-timeout`); with WDT ARM off, as v2r2 ships, a hang
> before systemd can act has nothing else to reset the board.
