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
> base). Scarthgap also supports Ubuntu 24.04 LTS. Network/credential values shown
> (IPs, SSID, GDS host) are the BAC lab defaults and are pointed out where you
> would change them.

---

## 0. Prerequisites (build host)

- Linux x86_64 with ~60 GB free disk.
- Yocto (scarthgap) headless host packages on Ubuntu 24.04 (see the
  [Yocto system requirements](https://docs.yoctoproject.org/scarthgap/ref-manual/system-requirements.html)):

  ```bash
  sudo apt install build-essential chrpath cpio debianutils diffstat file gawk gcc git \
      iputils-ping libacl1 lz4 locales python3 python3-git python3-jinja2 python3-pexpect \
      python3-pip python3-subunit python3-venv socat texinfo unzip wget xz-utils zstd
  locale -a | grep -i '^en_US\.utf8$'
  ```

  If the locale is missing, enable it with `sudo locale-gen en_US.UTF-8`.
- For the F Prime cross-compile: Python 3.10+, `python3-venv`, `west`, `meson`/`ninja`, and the **ARM GNU toolchain for aarch64** (the BAC setup uses `gcc-arm-10.2-2020.11-x86_64-aarch64-none-linux-gnu` unpacked in `/opt/toolchains`).
- To write the eMMC, `bmap-tools` and `parted` (`sudo apt install bmap-tools parted`), and `rpiboot`
  from Raspberry Pi's [usbboot](https://github.com/raspberrypi/usbboot), built as its README says with
  `sudo apt install git libusb-1.0-0-dev pkg-config build-essential`, then
  `git clone --recurse-submodules --shallow-submodules --depth=1 https://github.com/raspberrypi/usbboot`,
  `cd usbboot` and `make`.

---

## 1. Clone and fetch submodules

Name the checkout `bac-software`: the default `BAC_FPRIME_BUILD`
path in `meta-bac/conf/layer.conf` expects this directory name.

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

### 2a. Prepare the build environment and libcsp

From the repository root:

```bash
python3 -m venv large-node/fprime/fprime-venv
. large-node/fprime/fprime-venv/bin/activate
pip install west
west init -l small-node
west update libcsp
```

If the West workspace is already initialised, skip `west init`.
This fetches libcsp without fetching all of Zephyr.

The aarch64 build compiles libcsp v2.2 from source in
`modules/lib/libcsp` and links it statically through CspInterface.
No separate libcsp compilation step is needed.

> libcsp v2.2 has no meson `socketcan` option, so `can_socketcan.c` is compiled
> *inside* CspInterface with a no-op `libsocketcan` shim – the CAN interfaces are brought up by
> the OS (systemd-networkd), not by libcsp. See `large-node/fprime/BacSbc/Components/CspInterface/`.

### 2b. Cross-compile BacSbc

```bash
cd large-node/fprime
pip install -r lib/fprime/requirements.txt          # fprime-util, fpp, fprime-gds

export ARM_TOOLS_PATH=/opt/toolchains/gcc-arm-10.2-2020.11-x86_64-aarch64-none-linux-gnu
# ARM_TOOLS_PATH is the extracted toolchain directory containing bin/
fprime-util generate aarch64-linux
fprime-util build   aarch64-linux
```

Result:
- Binary: `large-node/fprime/build-artifacts/aarch64-linux/BacSbc/bin/BacSbc` (ELF aarch64, glibc).
- Dictionary: `large-node/fprime/build-artifacts/aarch64-linux/BacSbc/dict/BacSbcTopologyDictionary.json` (used by the GDS).

The dictionary's `projectVersion` is set when the build directory is generated,
so an existing `build-fprime-automatic-aarch64-linux` keeps reporting the commit
it was generated at. Delete it before building an image that has to carry the
right version. The RAUC bundle takes its version from this `projectVersion`.

---

## 3. Build the Yocto image

The image is `core-image-minimal` for `MACHINE = bac-cm5-carrier`. The
`meta-bac` layer lives in this repo (`large-node/yocto/meta-bac`); the Yocto workspace
references it.

For a fresh workspace, run the following from anywhere inside the `bac-software`
checkout (including after step 2). Use the sibling directory layout shown at the
start of this guide, with `yocto-workspace` as the workspace name here. Leave the
F Prime virtual environment before setting up Yocto.

```bash
deactivate 2>/dev/null || true
BAC_REPO=$(git rev-parse --show-toplevel)
cd "$BAC_REPO/.."
mkdir yocto-workspace
cd yocto-workspace
git clone -b scarthgap https://git.yoctoproject.org/poky
git clone -b scarthgap https://git.openembedded.org/meta-openembedded
git clone -b scarthgap https://git.yoctoproject.org/meta-raspberrypi
git clone -b scarthgap https://github.com/rauc/meta-rauc.git
git -C poky checkout 9517df0a9a
git -C meta-openembedded checkout 2db6aece32
git -C meta-raspberrypi checkout 018d444
git -C meta-rauc checkout d63878f
```

Before running BitBake commands on Ubuntu 24.04, check whether unprivileged user and network
namespaces are available. BitBake uses them to isolate tasks from the network.

```bash
unshare -Urn true
sysctl kernel.apparmor_restrict_unprivileged_userns
```

If the namespace test succeeds, continue with the build. The AppArmor sysctl
may be absent (for example, on some WSL2 kernels). If the test fails and the
sysctl is set to 1, check for AppArmor denials in the kernel log
(`sudo dmesg | grep -i apparmor`). Prefer an appropriate AppArmor profile that
allows user namespaces for BitBake. On a dedicated build host, if needed, the
following temporarily relaxes the system-wide restriction for the build:

```bash
old_userns_restriction=$(sysctl -n kernel.apparmor_restrict_unprivileged_userns)
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
unshare -Urn true
```

This relaxes a security control for all unprivileged processes on the host,
increasing the kernel attack surface. See the
[Ubuntu 24.04 release notes](https://documentation.ubuntu.com/release-notes/24.04/).
Use this only when the restriction is the cause of the failure. If the sysctl
is absent or the test still fails, investigate the kernel or other restrictions.
If you changed the setting and the test still fails, restore it immediately
using the command below the build step.

On subsequent builds, leave the F Prime virtual environment if active, set
`BAC_REPO` to the absolute path of the checkout and enter the existing
workspace. Initialise the build environment (this changes the working
directory to `<yocto-workspace>/build`):

```bash
. poky/oe-init-build-env build
```

`conf/bblayers.conf` must include: `meta-openembedded/{meta-oe,meta-python,meta-networking,meta-multimedia}`, `meta-raspberrypi`, `meta-rauc`, and `meta-bac` (point it at `<abs-path>/bac-software/large-node/yocto/meta-bac`).
For a fresh build directory, add these layers with:

```bash
bitbake-layers add-layer ../meta-openembedded/meta-oe ../meta-openembedded/meta-python \
    ../meta-openembedded/meta-networking ../meta-openembedded/meta-multimedia \
    ../meta-raspberrypi ../meta-rauc "$BAC_REPO/large-node/yocto/meta-bac"
```

In a fresh `conf/local.conf`, comment out Poky's default line:

```
# EXTRA_IMAGE_FEATURES ?= "debug-tweaks"
```

Otherwise BitBake does not build a locked image (`BAC_DEV_IMAGE = "0"`, see
below), since `debug-tweaks` would allow passwordless root access.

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
An `EXTRA_IMAGE_FEATURES` in `local.conf` that opens root stops the build of a locked
image, and BitBake says `core-image-minimal was skipped: conflicting image feature`.
Remove that line. The default `local.conf` of poky has one with `debug-tweaks`, and
earlier versions of this guide had one with `empty-root-password`.

Do not put a board with the development image on a shared network: anyone who reaches it
logs in as root over SSH, with no password.

A development image also carries the bench tools of `packagegroup-bac-bringup`, such as
`stress-ng` for load runs and `memtester` for memory. A locked image has only can-utils,
i2c-tools and libgpiod-tools of them.

The machine is built for RAUC A/B updates (`rauc` in the image, the
`bac-update-bundle` recipe), hence `meta-rauc` and the `rauc` distro feature. Its
dev signing keys are gitignored; generate them once:

```bash
sh "$BAC_REPO/large-node/yocto/meta-bac/recipes-bac/rauc-rpi/files/keys/generate-dev-keys.sh"
```

The script also writes `recipes-core/rauc/files/keyring.pem`, which the image installs as
`/etc/rauc/keyring.pem`: the certificates that the board trusts. With only the dev
certificate in it, a board takes only the bundles signed on the build host that made it. For it to take
the project's release bundles as well, append the release certificate to the keyring before building. It
is the certificate of the root key (step 10), and each release has it as `rocinante-release-cert.pem`:

```bash
cat /path/to/rocinante-release-cert.pem >> "$BAC_REPO/large-node/yocto/meta-bac/recipes-core/rauc/files/keyring.pem"
```

RAUC then accepts the bundles of this build host and those of a release. `generate-dev-keys.sh -f` writes
the keyring anew, so append the release certificate again after it.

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

Build from `<yocto-workspace>/build`:

```bash
bitbake core-image-minimal
```

If you temporarily changed the AppArmor restriction, restore its saved value
in the same shell after the build (including if setup or the build fails or is
aborted):

```bash
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns="$old_userns_restriction"
```

Image (compressed wic + bmap, paths relative to the Yocto workspace):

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

   Run the copy command in the image's deploy directory (step 3), substituting
   the identified whole disk for `/dev/sdX`. Alternatively, in Raspberry Pi Imager
   choose **Use custom**, select the built `.wic.bz2` image and select the CM5
   eMMC as storage. Write and verify the image.

   Imager may eject the eMMC after writing. If it disappears, power off the
   carrier, keep SW103 in FLASH (J101 closed on v2r1), start
   `sudo ./rpiboot -d mass-storage-gadget64` again in the usbboot checkout, then
   reconnect and power the carrier to re-enumerate the eMMC. Run `lsblk` again.
   Its device name may have changed. Identify the CM5 disk by its size and
   vendor/model before proceeding.

4. Before the first boot, put an SSH key for root on the data partition, the seventh, which the
   board mounts as `/data` (step 7), and your Wi-Fi network if the board is to use one. A locked
   image (`BAC_DEV_IMAGE = "0"`, step 3), as the release image is, lets root in only over SSH with a
   key in `/data/ssh/authorized_keys`, so without one there nobody can log in to it, not even on the
   serial console. A development image lets root in without it. The first boot keeps a
   `wpa_supplicant-wlan0.conf` that is already there instead of copying in the placeholder, whose
   `country=00` is the world regulatory domain: set `country=` to the code of your country.

   Refresh the partition table of the identified disk and verify that partition 7
   belongs to the CM5 eMMC, has label `data` and filesystem `ext4`, and is not
   already mounted. Substitute the current device name below.

   ```bash
   sudo partprobe /dev/sdX
   sudo udevadm settle
   lsblk -o NAME,SIZE,TYPE,FSTYPE,LABEL,MODEL,MOUNTPOINTS /dev/sdX
   ```

   Only after verifying the partition, mount it at the unused mount point
   `/mnt` and confirm the mount succeeded:

   ```bash
   sudo mount /dev/sdX7 /mnt
   findmnt --mountpoint /mnt
   ```

   Once `findmnt` shows the correct data partition, install the files and check
   their ownership (root:root) and permissions (0700 for `ssh`, 0600 for both
   files) before unmounting. The Wi-Fi file and its permission check are only
   needed when using Wi-Fi.

   ```bash
   sudo install -o root -g root -m 0600 wpa_supplicant-wlan0.conf /mnt/wpa_supplicant-wlan0.conf   # Wi-Fi only
   sudo install -d -o root -g root -m 0700 /mnt/ssh
   sudo install -o root -g root -m 0600 ~/.ssh/id_ed25519.pub /mnt/ssh/authorized_keys
   sudo stat -c '%U:%G %a %n' /mnt/ssh /mnt/ssh/authorized_keys
   sudo stat -c '%U:%G %a %n' /mnt/wpa_supplicant-wlan0.conf   # Wi-Fi only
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

### A `config-user.txt` that stops the boot

`bac-config-user` (step 7) writes into the slot that runs, and the firmware starts that slot again at
every boot, also when an option there stops it. Nothing else is lost, and the file can come off over USB:

1. Do items 1 to 3 of step 4 up to `lsblk`, and write no image.
2. Rename the file on both firmware slots, partitions 2 and 3, and on `/data`, partition 7. A partition
   without the file says `No such file or directory`. Substitute the name of the eMMC for `/dev/sdX`:

   ```bash
   for f in 2:config-user.txt 3:config-user.txt 7:boot/config-user.txt; do
       sudo mount /dev/sdX${f%%:*} /mnt || break
       sudo mv /mnt/${f#*:} /mnt/${f#*:}.off
       sudo umount /mnt
   done
   sync
   ```

   If the desktop has mounted the partitions by itself, the `sync` is what writes the new names out at once.

3. Do item 5 of step 4. The board starts with the options of the image alone.
4. Put the lines you still want into a new `/data/boot/config-user.txt`, from the `config-user.txt.off`
   next to it, and run `bac-config-user && reboot`. On a v2r1 that includes the line for its RTC cell
   (step 7).

After an update the board gets out by itself. The new slot has one try, so the next time the power goes
off and on, the board starts the old slot, which still has its own copy of the file. Take the line out of
`/data/boot/config-user.txt` before you install the update again, since every update copies that file into
the new slot.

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

Step 6 has the way back when an option stops the boot.

The same file names a camera other than the Camera Module 3, which the image names on both connectors.
This one is for a Camera Module 2 on J302. The `>>` keeps the lines that are in the file already:

```bash
mkdir -p /data/boot
echo 'dtoverlay=imx219' >> /data/boot/config-user.txt
bac-config-user && reboot
```

| Raspberry Pi camera | Line for J301 (CAM0) | Line for J302 (CAM1) | State |
|---------------------|----------------------|----------------------|-------|
| Camera Module 3 (IMX708) | none | none | captures on both connectors (#169) |
| Camera Module 2 (IMX219) | `dtoverlay=imx219,cam0` | `dtoverlay=imx219` | its driver loads; no capture yet |
| Camera Module 1 (OV5647) | `dtoverlay=ov5647,cam0` | `dtoverlay=ov5647` | its driver loads; no capture yet |
| HQ Camera (IMX477), Global Shutter Camera (IMX296), AI Camera (IMX500) | – | – | the image has no driver for them |

J301 and J302 have 22 pins. The usual cable of a Raspberry Pi camera has 15 pins at both ends, so take the
one from 22 to 15 pins, as for a Raspberry Pi 5 or Zero.

`rpicam-hello --list-cameras` lists the cameras that answer.

**Lines of the EPS.** `gpioinfo` shows the bacBus control lines by name. The EPS drives `RF_EN`,
`HDRM_EN`, `A_3V3_BKP_EN`, `SAFE_MODE` and `A_EPS_OK`, and the CM5 only reads them. Never set one from
the CM5, with `gpioset` for example. Two outputs would then work against each other on the same line, and
`RF_EN` and `HDRM_EN` hold back the radio and the deployment.

---

## 8. Ground Data System (GDS)

On the host. The image's default GDS host is `127.0.0.1`, a ground reached through an SSH tunnel
(`ssh -R 127.0.0.1:50000:localhost:50000 root@<board>` from the host), and the GDS listens on this host
only:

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

If `ssh` warns `remote port forwarding failed for listen port 50000`, another tunnel holds the port on the
CM5. On an image without `/usr/lib/sysctl.d/50-bac-gds-port.conf` it can also be BacSbc, which connects to
itself after some hours without a GDS: run `systemctl restart bac-sbc` on the board and open the tunnel a
good minute later. Keep the `127.0.0.1` in the command: without it `ssh` is content with IPv6 when the IPv4
port is taken, does not warn, and nothing arrives.

The image reserves port 50000 only. On another `BAC_GDS_PORT` (step 7) BacSbc can still connect to
itself, so take one outside 32768 to 60999, the range that Linux takes the ports of outgoing connections
from. It is then the first port in the `-R` of the tunnel.

If the GDS reports an address already in use, check the listeners on the host
(and on the CM5 for a conflict with the reverse SSH tunnel):

```bash
sudo ss -ltnp '( sport = :5000 or sport = :50000 )'
```

Use `ps -fp PID` to identify the process (substitute the PID shown by `ss`).
Stop a stale GDS with Ctrl-C in its terminal or `kill -TERM PID` as its owner,
only after confirming the process. Close a stale SSH tunnel from its originating
host before starting it again. If another service legitimately uses port 50000
on the host, run the GDS on port 50001 instead (from the same directory and venv
as above):

```bash
fprime-gds --dictionary build-artifacts/aarch64-linux/BacSbc/dict/BacSbcTopologyDictionary.json \
           --gui none -n --ip-address 127.0.0.1 --ip-port 50001
```

While the GDS is running, start the tunnel in a separate terminal (replace
`BOARD_IP` with the CM5's IP address):

```bash
ssh -R 127.0.0.1:50000:localhost:50001 root@BOARD_IP
```

The CM5 still connects to port 50000 on its own loopback address.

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

- `rauc install` checks the bundle's signature against `/etc/rauc/keyring.pem`. It refuses a bundle whose
  certificate is neither in the keyring nor signed by a root key in it; step 3 says how a build of your
  own takes the release certificate too.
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

## 10. Build an image for other people

An image that leaves the lab goes out with the source of its GPL and LGPL packages and with the
license texts of everything in it. One line at the end of `conf/local.conf` takes care of both:

```
require conf/bac-release.inc
```

It also locks the image with `BAC_DEV_IMAGE = "0"` (step 3). It has to be the last line, since a later
`BAC_DEV_IMAGE` can open root again. Build with an empty `tmp`, since the archiver adds to what an
earlier build left there.

Once the script of step 3 has run, and before the build, the release certificate takes the place of its
keyring. With the dev certificate next to it, the board of every user would take a bundle from anyone
who has the dev key. The release certificate is the `root-cert.pem` of the release keys, at the end of
this step. If you build for users of your own, make a root key of your own there, since their boards then
get their updates from you:

```bash
openssl x509 -in root-cert.pem -noout -fingerprint -sha256
openssl x509 -in root-cert.pem -out "$BAC_REPO/large-node/yocto/meta-bac/recipes-core/rauc/files/keyring.pem"
```

Before you build, compare the fingerprint with the one that the holder of the root key gives you, by
another way than the file. Both commands read only the first certificate of the file, so a second one
that somebody added to it does not get into the keyring. A `cp` would take it along.

`bitbake bac-update-bundle` signs the bundle with the dev key, which a board with this image does not
know. The holder of a signing key signs it again before it goes out, on a host with `rauc`. One folder
there has the bundle, the signing key with its certificate, `root-cert.pem`, and `ca.cert.pem`, the dev
certificate that step 3 made in `recipes-bac/rauc-rpi/files/keys`. `rauc` asks for the passphrase of the
key:

```bash
rauc resign --keyring=ca.cert.pem --cert=signing-1-cert.pem --key=signing-1.key.pem \
            --signing-keyring=root-cert.pem \
            bac-update-bundle-bac-cm5-carrier-<build>.raucb release.raucb
```

In a container the bundle has to be a copy inside it. `rauc` 1.13 refuses one on a bind mount with
`unable to find mounted device for bundle`.

A board with this image takes only bundles from a key whose certificate the root key has signed. Some
packages, such as bash, are under GPLv3, which lets a user run a changed copy on the board. For that they
write an image of their own over USB, as in step 4. It needs no key of ours.

Before the next development image, copy `ca.cert.pem` over `keyring.pem`, or its board refuses the
bundles of this build host. The script of step 3 does nothing once the keys are there.

After the build of step 3, two folders of `tmp/deploy` go out with the image:

- `sources/<arch>/<recipe>` has the source of each GPL, LGPL, AGPL or MPL recipe as it was fetched,
  the patches with their order in `series`, and the recipe. A few, such as glibc, come as a source
  tree with the patches already in. The Raspberry Pi firmware package is left out, since its source
  holds firmware of many vendors that is not in the image.
- `licenses` has the license texts. The image carries those of its packages itself, under
  `/usr/share/common-licenses`. The Raspberry Pi boot firmware on the boot partitions is no package,
  so its text is in this folder only. `native` in it is about the tools of the build host.

The build does not stop when a source is missing, so look for folders without one first:

```bash
cd tmp/deploy
for d in sources/*/*/; do ls "$d" | grep -v -e '-recipe\.tar' | grep -qE '\.(tar|tgz|zip)' || echo "$d"; done
```

The loop names base-files and keymaps, whose source is the small files in the folder. Any other name is a
source that is missing.

`sources` also has the recipes that only helped to build the image, about 290 of its 650 MB. Pack the
others. The image names them in its `license.manifest`, apart from `gcc-source`, which is the source of
`libgcc` and `libstdc++`:

```bash
for d in sources/*/*/; do
    recipe=${d%-*-*/}
    grep -qx "RECIPE NAME: ${recipe##*/}" licenses/*/core-image-minimal-*/license.manifest && echo "$d"
done > in-image.txt
ls -d sources/*/gcc-source-*/ >> in-image.txt
tar --owner=0 --group=0 -cf bac-cm5-sources.tar -T in-image.txt
tar --owner=0 --group=0 -czf bac-cm5-licenses.tar.gz --exclude=licenses/native --exclude='*.rootfs' licenses
```

The link that ends in `.rootfs` stays out, since it holds the path of your build folder.

The `ov5647` overlay on the boot partitions comes ready built with the Raspberry Pi boot firmware. It is
GPL-2.0-only, and the kernel of the image has another version of it. The archive of that firmware in the
download folder, `raspberrypi-firmware-<revision>.tar.gz`, names the kernel commit of its overlays in
`extra/git_hash`. With the layers of step 3 it is `3dd2c2c507c2`. The clone of the kernel in the same folder
has that commit too, so the two source files can go out next to the archive of the sources:

```bash
for f in ov5647-overlay.dts ov5647.dtsi; do
    git -C ../../downloads/git2/github.com.raspberrypi.linux.git \
        show 3dd2c2c507c2:arch/arm/boot/dts/overlays/$f > $f
done
```

The recipes are part of the source, so the release also names the tag of this repository and the layer
revisions of step 3.

Yocto packs BacSbc as a finished binary and cannot see what is in it, so the `bac-fprime` recipe names
the licenses of F Prime and libcsp and brings F Prime's notice and libcsp's license.
`scripts/roci-licenses-test.py` compares the two with the versions BacSbc is built from, where those
are checked out. The CI has F Prime there and not libcsp, so run it once after an update of libcsp.

### The release keys

The root key signs the certificate of each signing key and nothing else, and it stays offline. A signing
key signs the bundles. The boards only know the root certificate. As long as `system.conf` has no
`allowed-signer-cns`, a new signing key changes nothing on them.

The commands need OpenSSL 3 or newer. The `openssl` that comes with macOS is LibreSSL and does not know
all the options. There `brew install openssl` gets a good one, and
`export PATH="$(brew --prefix openssl)/bin:$PATH"` puts it first in that terminal. Each block stops at
the first error. Take passphrases of 12 characters or more without accents, since OpenSSL does not
complain about a short one.

1. The settings go into the folder with the keys, on each computer that runs one of the next blocks:

```bash
cat > release-keys.cnf <<'END'
[req]
distinguished_name = dn
x509_extensions = root
[dn]
[root]
basicConstraints = critical,CA:TRUE,pathlen:0
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
[signing]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
END
```

2. The root key, once, on a computer without a network. Check its clock first, with the date and the
   time zone. The certificate starts at that moment, and a board refuses a bundle that was signed before
   it:

```bash
(
set -e
umask 077
ls release-keys.cnf
[ -s root.key.pem ] || [ ! -s root-cert.pem ] || { echo "root-cert.pem is here without its key. Bring root.key.pem back, or take an empty folder for a new root."; exit 1; }
[ -s root.key.pem ] || openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 | openssl pkcs8 -topk8 -v2 aes-256-cbc -v2prf hmacWithSHA256 -iter 1000000 -out root.key.pem
openssl pkey -in root.key.pem -passin pass: -noout 2> /dev/null && { echo "The passphrase is empty. Delete root.key.pem and start again."; exit 1; }
[ -s root-cert.pem ] || openssl req -x509 -new -config release-keys.cnf -key root.key.pem -sha256 -days 10950 -subj "/O=BAC CubeSat/CN=Rocinante root" -out root-cert.pem
openssl x509 -in root-cert.pem -noout -subject -dates -fingerprint -sha256
)
```

   On the first run `notBefore` has to be the time of now in GMT. If it is not, set the clock, delete
   `root-cert.pem` and run the block again. A later run changes nothing and shows the same certificate.
   Never delete a `root-cert.pem` that is in use. A new one starts later, and a board that has it refuses
   the bundles from before.

3. A signing key, on the computer of the person who signs, with a passphrase of its own. Here 1 and 2
   are taken. Change `N=1` to the next free number before you paste, and never take an old one again. To
   shut out a stolen key, a later image can bring `allowed-signer-cns` and `min-bundle-version` in
   `system.conf`. The first is a list that only has names. The second keeps out the older releases, which
   have no such list:

```bash
(
set -e
umask 077
N=1
ls release-keys.cnf
[ -s signing-$N.key.pem ] || openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 | openssl pkcs8 -topk8 -v2 aes-256-cbc -v2prf hmacWithSHA256 -iter 1000000 -out signing-$N.key.pem
openssl pkey -in signing-$N.key.pem -passin pass: -noout 2> /dev/null && { echo "The passphrase is empty. Delete signing-$N.key.pem and start again."; exit 1; }
openssl req -new -config release-keys.cnf -key signing-$N.key.pem -sha256 -subj "/O=BAC CubeSat/CN=Rocinante signing $N" -out signing-$N.csr.pem
openssl req -in signing-$N.csr.pem -noout -pubkey | openssl pkey -pubin -outform DER | openssl dgst -sha256
)
```

4. The certificate of a signing key, in the folder of the root key, with its number in `N`. The request
   `signing-N.csr.pem` has to be in the same folder, and the clock has to be right again:

```bash
(
set -e
umask 077
N=1
openssl req -in signing-$N.csr.pem -noout -pubkey | openssl pkey -pubin -outform DER | openssl dgst -sha256
openssl req -config release-keys.cnf -in signing-$N.csr.pem -noout -verify -subject | grep "Rocinante signing $N\$"
openssl x509 -req -in signing-$N.csr.pem -sha256 -days 3650 -CA root-cert.pem -CAkey root.key.pem -extfile release-keys.cnf -extensions signing -out signing-$N-cert.pem
openssl x509 -in signing-$N-cert.pem -noout -subject -dates
openssl verify -x509_strict -CAfile root-cert.pem -purpose smimesign signing-$N-cert.pem
)
```

   The first line is the hash of the key in the request. It has to be the one of block 3, which comes from
   the person who made the key, by another way than the file. Compare it before you type the passphrase.
   `notBefore` has to be the time of now again, and the last line `signing-N-cert.pem: OK`.

   Then `signing-N-cert.pem` and `root-cert.pem` go to the person who signs, into the folder with the key.
   `root-cert.pem` also goes to the build host. Neither of them is a secret.

The files that end in `.key.pem` never leave their holder. Keep two copies of `root.key.pem` in two
places, each with `root-cert.pem` next to it, and the passphrase apart from both. From the key alone,
block 2 makes a new certificate.

The root certificate runs for 30 years and a signing certificate for 10. A board goes by the time in the
signature, so a bundle that was signed in those 10 years stays good. The signer writes that time, so the
end of a certificate does not shut out a stolen key.

---

## Known issues / open items

- **CAN (`bac-can1`, `bac-can2`)**: requires the MCP251863 SPI overlay to be applied correctly
  (`dtoverlay=mcp251xfd` on its own line in `config.txt`) and the hardware
  present. Tracked in the SBC issues.
- **Camera / sensors**: `CamCapture` uses `rpicam-still` (libcamera) for
  image capture and `bac-thumbnail` for previews. `HkCollector` reads the
  BNO086 IMU over SPI and the CPU temperature through sysfs. Of the cameras,
  only the Camera Module 3 has captured on the carrier so far (step 7).
- Without a charged RTC backup cell the CM5 boots with a past-dated clock (on the
  v2 carrier the CM5 PMIC charges the MS621T, BAC-SBC-SDD-001 §10.1); the image
  ships `/etc/e2fsck.conf` (`broken_system_clock = 1`) so that clock does not fail
  the boot fsck.
