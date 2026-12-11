# BAC-SBC-SUM-001 – SBC Build, Flash and Bring-up Guide

**License:** CC BY-SA 4.0

Step-by-step guide to go from a clean checkout to the F Prime flight software
running on the Raspberry Pi Compute Module 5 (CM5): building the image, writing it
to the eMMC over USB, bringing the board up and updating it over RAUC.

All repository paths below are **relative to the `bac-software` checkout**.
The Yocto workspace lives **outside** the repo (it pulls in poky and the meta
layers, which are not vendored); it is referred to as `<yocto-workspace>` and is
expected to sit next to the `bac-software` checkout:

```
<parent>/
├── bac-software/          this repository
└── <yocto-workspace>/     poky + meta layers + build/   (not in the repo)
```

> The BAC reference setup uses a Linux x86_64 build host (Pop!_OS / Ubuntu 22.04
> base). Network/credential values shown (IPs, SSID, GDS host) are the BAC lab
> defaults and are pointed out where you would change them.

---

## 0. Prerequisites (build host)

- Linux x86_64 with ~60 GB free disk.
- Yocto (scarthgap) host packages: `gawk wget git diffstat unzip texinfo gcc build-essential chrpath socat cpio python3 python3-pip python3-pexpect xz-utils debianutils iputils-ping python3-git python3-jinja2 libegl1-mesa libsdl1.2-dev pylint xterm python3-subunit zstd liblz4-tool file locales`.
- For the F Prime cross-compile: Python 3.10+, `python3-venv`, `meson`/`ninja`, and the **ARM GNU toolchain for aarch64** (the BAC setup uses `gcc-arm-10.2-2020.11-x86_64-aarch64-none-linux-gnu` unpacked in `/opt/toolchains`).
- To write the eMMC, `bmap-tools` and `parted` (`sudo apt install bmap-tools parted`), and `rpiboot`
  from Raspberry Pi's [usbboot](https://github.com/raspberrypi/usbboot), built as its README says with
  `sudo apt install git libusb-1.0-0-dev pkg-config build-essential`, then
  `git clone --recurse-submodules --shallow-submodules --depth=1 https://github.com/raspberrypi/usbboot`,
  `cd usbboot` and `make`.

---

## 1. Clone and fetch submodules

```bash
git clone <bac-software-url> bac-software
cd bac-software
git -C large-node/fprime submodule update --init --recursive    # NASA F Prime v4.1.1
```

---

## 2. Cross-compile the F Prime flight software for aarch64

The flight software (`BacSbc`) is cross-compiled **outside Yocto**, using F Prime's
built-in `aarch64-linux` toolchain plus the ARM GNU toolchain. (Doing it on the
x86 host avoids the FPP autocoder bug on 16 KB-page kernels – the CM5 kernel is
`-16k`.)

```bash
cd large-node/fprime
python3 -m venv fprime-venv
. fprime-venv/bin/activate
pip install -r lib/fprime/requirements.txt          # fprime-util, fpp, fprime-gds

export ARM_TOOLS_PATH=/opt/toolchains                # parent of the aarch64 toolchain
fprime-util generate aarch64-linux
fprime-util build   aarch64-linux
```

Result:
- Binary: `large-node/fprime/build-artifacts/aarch64-linux/BacSbc/bin/BacSbc` (ELF aarch64, glibc).
- Dictionary: `large-node/fprime/build-artifacts/aarch64-linux/BacSbc/dict/BacSbcTopologyDictionary.json` (used by the GDS).

### 2a. libcsp (real CAN in CspInterface)

The aarch64 build compiles libcsp v2.2 from source: the CMake of `CspInterface`
adds `modules/lib/libcsp`, the West module that `scripts/setup-workspace.sh`
fetches, and links it statically. There is no separate libcsp step: run
`scripts/setup-workspace.sh` once, then step 2.

> libcsp v2.2 has no meson `socketcan` option, so `can_socketcan.c` is compiled
> *inside* CspInterface with a no-op `libsocketcan` shim – the CAN interfaces are brought up by
> the OS (systemd-networkd), not by libcsp. See `large-node/fprime/BacSbc/Components/CspInterface/`.

The dictionary's `projectVersion` is set when the build directory is generated,
so an existing `build-fprime-automatic-aarch64-linux` keeps reporting the commit
it was generated at. Delete it before building an image that has to carry the
right version. The RAUC bundle takes its version from this `projectVersion`.

---

## 3. Build the Yocto image

The image is `core-image-minimal` for `MACHINE = bac-cm5-carrier`. The
`meta-bac` layer lives in this repo (`large-node/yocto/meta-bac`); the Yocto workspace
references it.

In `<yocto-workspace>` (poky, meta-openembedded, meta-raspberrypi and meta-rauc,
all on scarthgap, already present), initialise the build env and configure:

```bash
. poky/oe-init-build-env build
```

`conf/bblayers.conf` must include: `meta-openembedded/{meta-oe,meta-python,meta-networking,meta-multimedia}`, `meta-raspberrypi`, `meta-rauc`, and `meta-bac` (point it at `<abs-path>/bac-software/large-node/yocto/meta-bac`).

`conf/local.conf` must set:

```
MACHINE = "bac-cm5-carrier"
INIT_MANAGER = "systemd"
DISTRO_FEATURES:append = " rauc"
INHERIT:remove = "create-spdx"
# WiFi firmware license is accepted by the machine conf (synaptics-killswitch)
```

meta-bac adds the SSH server and, with `BAC_DEV_IMAGE = "1"`, its default, builds a
development image: root logs in with no password, over SSH and on the serial console,
and `/etc/issue`, `/etc/motd` and the bundle's description say so. `BAC_DEV_IMAGE = "0"`
in `local.conf` locks root, which then logs in only over SSH with a key in
`/data/ssh/authorized_keys`, so put one there before updating a board to such an image.
A `local.conf` that still sets the `EXTRA_IMAGE_FEATURES` of earlier versions of this
guide opens root whatever `BAC_DEV_IMAGE` says: remove that line.

Do not put a board with the development image on a shared network: anyone who reaches it
logs in as root over SSH, with no password.

The machine is built for RAUC A/B updates (`rauc` in the image, the
`bac-update-bundle` recipe), hence `meta-rauc` and the `rauc` distro feature. Its
dev signing keys are gitignored; generate them once:

```bash
sh large-node/yocto/meta-bac/recipes-bac/rauc-rpi/files/keys/generate-dev-keys.sh
```

The script also writes `recipes-core/rauc/files/keyring.pem`, which the image installs as
`/etc/rauc/keyring.pem`: the certificates whose bundles the board accepts. With only the dev
certificate in it, a board takes only the bundles signed on the build host that made it. For it to take
the project's release bundles as well, append the release certificate to the keyring before building,
once the project publishes it (#90):

```bash
cat <release-cert.pem> >> large-node/yocto/meta-bac/recipes-core/rauc/files/keyring.pem
```

RAUC then accepts a bundle signed by either key. `generate-dev-keys.sh -f` writes the keyring anew, so
append the release certificate again after it.

Layer revisions the image was last built with (2026-11-09, the CM5 carrier v2
image, kernel 6.6.63-v8-16k):

| Layer | Branch | Commit |
|-------|--------|--------|
| poky | scarthgap (5.0.21) | 9517df0a9a |
| meta-openembedded | scarthgap | 2db6aece32 |
| meta-raspberrypi | scarthgap | 018d444 |
| meta-rauc | scarthgap | d63878f |

> The `bac-fprime` recipe packages the **prebuilt** `BacSbc` from
> `large-node/fprime/build-artifacts/aarch64-linux/` (it expects the repo next to the
> Yocto workspace). Run step 2 before building.

The CM5 takes its Wi-Fi antenna from `config.txt`, at boot only. The machine
conf picks its PCB antenna (`BAC_RPI_WIFI_ANT ?= "ant1"`); a CM5 with an
antenna on its U.FL connector needs `BAC_RPI_WIFI_ANT = "ant2"` in
`conf/local.conf`. On the v2 carrier the PCB antenna sits over the board's
ground planes, which the CM5 datasheet (section 4.1.2) advises against, but it
serves on the bench. The carrier's Ethernet port J401 is 10/100 on a 4-pin
PicoBlade, with no magnetics on the board: a plain PicoBlade-to-RJ45 cable into
a normal switch or PC port works, since the port at the other end carries them,
and the carrier side has no galvanic isolation (carrier README section 6.8;
Botblox sells such cables). It takes DHCP like Wi-Fi, with eth0's route first,
and is the steadier link for SSH and the GDS tunnel. Where Wi-Fi through the PCB
antenna is weak, an antenna on the CM5's U.FL connector, with `dtparam=ant2` in
`/data/boot/config-user.txt`, gives a better link; Raspberry Pi's antenna kit is
the certified one, but others will work too.

Build:

```bash
deactivate 2>/dev/null        # leave the fprime venv if active
bitbake core-image-minimal
```

Image (compressed wic + bmap):

```
build/tmp/deploy/images/bac-cm5-carrier/core-image-minimal-bac-cm5-carrier.rootfs.wic.bz2
build/tmp/deploy/images/bac-cm5-carrier/core-image-minimal-bac-cm5-carrier.rootfs.wic.bmap
```

---

## 4. Write the image to the eMMC

The build host writes the eMMC through the carrier's USB-C port J801. With the BOOTLDR switch
SW103 in FLASH, the CM5 boots from USB (RPIBOOT), and `rpiboot` sends it Raspberry Pi's mass storage
gadget, which shows the eMMC to the host as a USB disk. A write replaces everything on the eMMC,
`/data` included. Later images go in over RAUC (step 9), which keeps `/data`.

1. With the carrier off, set SW103 to FLASH (on a v2r1 carrier, close J101).
2. On the build host, in the usbboot checkout, start `rpiboot`, which waits for the CM5.

   ```bash
   sudo ./rpiboot -d mass-storage-gadget64
   ```

3. Connect J801 to the build host and power the carrier. Once `rpiboot` has loaded the gadget, the
   eMMC shows up as a new disk. Identify it (**double-check** it is the CM5, not a system disk) and
   write the image. `bmaptool` takes the `.wic.bmap` next to the `.wic.bz2`, writes only the blocks
   it maps and checks their SHA256 sums while it writes. Without the `.wic.bmap` it stops with
   `bmap file not found`.

   ```bash
   lsblk -o NAME,SIZE,TYPE,VENDOR,MODEL
   sudo bmaptool copy core-image-minimal-bac-cm5-carrier.rootfs.wic.bz2 /dev/sdX
   ```

4. Before the first boot, put an SSH key for root on the data partition, the seventh, which the
   board mounts as `/data` (step 7), and your Wi-Fi network if the board is to use one. A locked
   image (`BAC_DEV_IMAGE = "0"`, step 3), as the release image is, lets root in only over SSH with a
   key in `/data/ssh/authorized_keys`, so without one there nobody can log in to it, not even on the
   serial console. A development image lets root in without it. The first boot keeps a
   `wpa_supplicant-wlan0.conf` that is already there instead of copying in the placeholder, whose
   `country=00` is the world regulatory domain: set `country=` to the code of your country.

   ```bash
   sudo partprobe /dev/sdX
   sudo mount /dev/sdX7 /mnt
   sudo install -m 0600 wpa_supplicant-wlan0.conf /mnt/wpa_supplicant-wlan0.conf   # Wi-Fi only
   sudo install -d -m 0700 /mnt/ssh
   sudo install -m 0600 ~/.ssh/id_ed25519.pub /mnt/ssh/authorized_keys
   sudo umount /mnt
   ```

5. Power the carrier off, set SW103 back to RUN (on a v2r1, open J101), unplug the build host and
   power the carrier on.

The image is laid out for RAUC's A/B slots. The firmware reads `autoboot.txt` on p1 and boots slot A
(boot files on p2, root on p5) or slot B (p3 and p6), and p7 is `/data`. Its kernel command lines,
`/etc/fstab` and RAUC's slots name the eMMC's partitions (`/dev/mmcblk0pN`), so the image is meant
for the eMMC. Written to a USB stick, it would still take its root and `/data` from the eMMC.

---

## 5. First boot and validate

A development image (`BAC_DEV_IMAGE = "1"`, step 3) has OpenSSH and root with no password. An image
built with `BAC_DEV_IMAGE = "0"` lets root in only over SSH with a key in `/data/ssh/authorized_keys`
(step 4, item 4). eth0 takes its address over DHCP on a cable into the LAN (step 3 describes the
cable), and wlan0 joins the network in `/data/wpa_supplicant-wlan0.conf` (step 7).

```bash
# from the build host / LAN:
ssh root@<cm5-ip>                 # the address DHCP gave eth0 or wlan0
systemctl is-system-running       # expect: running
systemctl is-active bac-sbc       # expect: active (F Prime autostarts)
ip -br addr                       # wlan0 has its DHCP address
ip -d link show bac-can1          # CAN interface (see "Known issues")
```

To see telemetry, run the GDS on the host (step 8) before/while the CM5 boots –
`bac-sbc` is an F Prime TcpClient that connects out to the GDS.

A boot that stops short of `multi-user.target`, or falls into emergency mode after a failed mount or
file system check, reboots after 10 minutes. At the serial console the emergency shell lasts those
10 minutes.

---

## 6. Write a board again

Step 4 also brings back a board whose two slots no longer boot. It erases `/data`, so first copy what
you want to keep from it (`scp -r root@<cm5-ip>:/data .`), and on a locked image put the key back
with item 4 before it boots. A new image for a board that runs goes in over RAUC (step 9), which
writes the slot that is not running and keeps `/data`.

---

## 7. Network and runtime configuration

| What | Where |
|------|-------|
| eth0 and wlan0 addresses (DHCP) | `/data/network/{10-eth0,20-wlan0}.network` replaces the image's file of the same name in `/usr/lib/systemd/network` |
| CAN bring-up (`bac-can1` and `bac-can2` @ 500 kbit/s, named by chip select) | `large-node/yocto/meta-bac/recipes-bac/network/files/{10-bac-can1,11-bac-can2}.link` and `{30-bac-can1,31-bac-can2}.network` |
| WiFi SSID / passphrase | `/data/wpa_supplicant-wlan0.conf`, seeded from a placeholder on the first boot |
| GDS host the FSW connects to | `/data/bac-sbc.env` (`BAC_GDS_HOST`, `BAC_GDS_PORT`) |
| Files of the FSW, which runs as the `bac-sbc` user | `/data/images` (`BAC_IMAGE_DIR`), `/data/log` (`BAC_LOG_DIR`) and its working directory `/data/bac-sbc`, all owned by `bac-sbc`; another directory set in `/data/bac-sbc.env` has to be one `bac-sbc` can write |
| SSH keys of root | `/data/ssh/authorized_keys` |
| Options for `config.txt` | `/data/boot/config-user.txt`, read after the image's own lines; an update copies it into the new slot, `bac-config-user` into the running one for the next boot |
| CAN SPI overlay (MCP251863) | `large-node/yocto/meta-bac/conf/machine/bac-cm5-carrier.conf` (`RPI_EXTRA_CONFIG`) |

What lives on `/data` survives RAUC updates. A static address, for example the
bench's, goes in a file of `/data/network` with the name of the image's file:

```bash
mkdir -p /data/network
cat > /data/network/20-wlan0.network <<'EOF'
[Match]
Name=wlan0

[Network]
Address=192.168.3.167/24
Gateway=192.168.3.1
DNS=192.168.3.1
EOF
systemctl restart bac-net-data && networkctl reload && networkctl reconfigure wlan0
```

An option for `config.txt` goes in `/data/boot/config-user.txt`. On a v2r1 carrier, whose
RTC cell has no series resistor, this turns the charging off:

```bash
mkdir -p /data/boot
echo 'dtparam=rtc_bbat_vchg=0' > /data/boot/config-user.txt
bac-config-user && reboot
```

---

## 8. Ground Data System (GDS)

On the host. The image's default GDS host is `127.0.0.1`, a ground reached through an SSH tunnel
(`ssh -R 50000:localhost:50000 root@<board>` from the host), and the GDS listens on this host only:

```bash
cd large-node/fprime
. fprime-venv/bin/activate
fprime-gds --dictionary build-artifacts/aarch64-linux/BacSbc/dict/BacSbcTopologyDictionary.json \
           --gui none -n --ip-address 127.0.0.1
```

`run-gds.sh` binds the same way, with the web GUI on `127.0.0.1:5000`. The link and the GUI take
no authentication: for a ground on the LAN, set `BAC_GDS_HOST` in `/data/bac-sbc.env` and
`--ip-address` to the bench interface, on a network where everyone who reaches it may command the board.

The CM5's `bac-sbc` connects to `<gds-host>:50000`; `comm.py.log` in the GDS
`logs/<timestamp>/` directory shows the FSW connecting and telemetry frames
arriving.

A ground PC that runs only the GDS needs the `fprime-gds` that the F Prime submodule pins, not the
latest one on PyPI: `fprime-gds==4.1.1a4` for v4.1.1-94, from `lib/fprime/requirements.txt`, which
the venv of step 2 installs. From the repository root, this takes the pin as the submodule moves:

```bash
pip install "$(grep '^fprime-gds==' large-node/fprime/lib/fprime/requirements.txt)"
```

---

## 9. Update a board over RAUC

An update writes a bundle into the slot that is not running and boots it once. The board keeps the new
slot once that boot is marked good; until then a power cycle brings the old slot back. A bundle comes
from `bitbake bac-update-bundle` (step 3), in `tmp/deploy/images/bac-cm5-carrier/`.

```bash
scp bac-update-bundle-bac-cm5-carrier-<build>.raucb root@<cm5-ip>:/data/
ssh root@<cm5-ip>
rauc install /data/bac-update-bundle-bac-cm5-carrier-<build>.raucb   # writes the other slot, no reboot
reboot                         # a warm reboot boots the new slot once
rauc status                    # after the boot: the new slot under "Booted from" and "Activated"
rm /data/bac-update-bundle-bac-cm5-carrier-<build>.raucb
```

- `rauc install` checks the bundle's signature against `/etc/rauc/keyring.pem` and refuses a bundle
  signed by a key the keyring does not know; step 3 says how a build of your own takes the release
  certificate too.
- `rauc install` does not reboot. Use `reboot`: the one boot into the new slot is armed for a warm
  reboot only, and a power cycle clears it.
- Keep the power on until `rauc status` shows the new slot under both "Booted from" and "Activated",
  and `systemctl is-active rauc-mark-good` says `active`. Its boot status reads good as soon as it has
  booted, but the board keeps it only once the image has marked it good by itself, after BacSbc and a
  CAN interface have been up for 30 s, and synced the boot partition, which is when
  `rauc-mark-good.service` turns active; a power cycle before that brings the old slot back, and the
  bundle has to be installed again. On the dev CM5 that took 37 s from the start of the kernel.
- If the board does not come back after the reboot, power it off and on: as long as the new slot has
  not been marked good, the board boots the old one. A boot that stops short of `multi-user.target`,
  or sits in emergency mode, also reboots by itself after 10 minutes, into the old slot; with WDT ARM
  off, as v2r2 ships, a hang before systemd can act needs that power cycle.
- `/data`, and what lives there, survives the update (step 7).

---

## Known issues / open items

- **CAN (`bac-can1`, `bac-can2`)**: requires the MCP251863 SPI overlay to be applied correctly
  (`dtoverlay=mcp251xfd` on its own line in `config.txt`) and the hardware
  present. Tracked in the SBC issues.
- **Camera / sensors**: `CamCapture` (libcamera) and `HkCollector` (I2C
  BNO055/INA2xx) are still stubs.
- Without a charged RTC backup cell the CM5 boots with a past-dated clock (on the
  v2 carrier the CM5 PMIC charges the MS621T, BAC-SBC-SDD-001 §10.1); the image
  ships `/etc/e2fsck.conf` (`broken_system_clock = 1`) so that clock does not fail
  the boot fsck.
