# BAC-FSW-SUM-001 – EPS Build, Flash and Bring-up Guide

**Document ID:** BAC-FSW-SUM-001
**Version:** 0.3.14 (Draft)
**Date:** 2026-12-26
**Status:** Draft – bring-up in progress on EPS Main Board v2r4
**License:** CC BY-SA 4.0

---

**Target:** EPS Main Board v2r4, the default build, and the v2r3.1 sample boards on board revision 2.3.1 (section 5), Zephyr v3.7.1, the `small-node/` workspace of `bac-software`.

Where something is unconfirmed or currently broken it is marked explicitly
below rather than glossed over.

---

## 1. What this covers

Cloning the workspace, building and flashing the Rocinante EPS node firmware,
talking to the board over the USB shell, bringing up CSP over CAN across the
bacBus interconnect, and connecting it to a native F Prime ground segment on a
desktop. Each section notes what has been verified on real hardware and what is
still open.

---

## 2. Prerequisites

**Hardware**

- EPS Main Board v2r3.1 or later
- An SWD probe. Any will do; an ST-Link V3MINIE was used in testing
- USB-C cable
- For CAN bring-up: a USB-CAN adapter (CANable 2.0 tested, see section 8 for
  the firmware-type distinction), jumper wires, 120 ohm termination for the
  adapter end, and a bacBus-compatible breakout or interconnect

**Software.** Ubuntu 24.04 tested.

```sh
sudo apt install --no-install-recommends \
  git cmake ninja-build gperf ccache dfu-util \
  device-tree-compiler wget python3-dev python3-pip \
  python3-setuptools python3-tk python3-wheel xz-utils \
  file make gcc gcc-multilib g++-multilib libsdl2-dev \
  libmagic1 picocom can-utils
```

Install `uv` if you do not already have it, then install `west` through it:

```sh
uv tool install west
```

**Zephyr SDK 0.17.1.** Use 0.17.1 or later, not 0.17.0. The 0.17.0 host tools
fail against the glibc shipped in Ubuntu 24.04, and the failure is not
self-explanatory.

```sh
cd ~
wget https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v0.17.1/zephyr-sdk-0.17.1_linux-x86_64.tar.xz
tar xf zephyr-sdk-0.17.1_linux-x86_64.tar.xz
cd zephyr-sdk-0.17.1
./setup.sh -t arm-zephyr-eabi -h -c
```

**STM32CubeProgrammer.** Install from ST's site for the flashing step, then
grant your user USB access to the probe without `sudo`:

```sh
sudo cp ~/STMicroelectronics/STM32Cube/STM32CubeProgrammer/Drivers/rules/*.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

---

## 3. Get the workspace

```sh
mkdir -p ~/bac && cd ~/bac
git clone https://codeberg.org/buildacubesat-project/bac-software.git
cd bac-software
west init -l small-node
west update
west patch apply
```

This fetches Zephyr and the required modules (HALs, CMSIS, picolibc, mbedTLS,
libcsp) into `zephyr/` and `modules/` next to the repository, at the revisions
pinned in `small-node/west.yml`. Both are covered by `.gitignore`: they are not
part of the repository, west owns them, and re-running `west update` re-syncs
them whenever the manifest changes.

`west patch apply` adds the patches listed in `small-node/zephyr/patches.yml` to
those trees. Run it after every `west update`. It skips a patch that is already
in, and a build stops with the name of the patch when one is missing. When
`west update` stops because it would overwrite a patched file, run
`west patch clean` first, or `git -C zephyr checkout .` if `patches.yml` no
longer lists Zephyr. `west patch clean` drops every uncommitted change in the
listed modules and deletes their untracked and ignored files, such as a build
folder inside `zephyr/`.

Python environment for Zephyr's own build tooling:

```sh
cd ~/bac/bac-software
uv venv
source .venv/bin/activate
uv pip install -r zephyr/scripts/requirements.txt
```

Keep this virtualenv active for the build steps below.

---

## 4. Prepare the board

- Connect USB-C. On v2r3.1 sample boards USB power alone is sufficient, the USB
  power path fix is already applied.
- Remove **JP101 (RBF)**. With it fitted the board will not boot. This is
  intentional, it is a flight-safety inhibit, and it is the first thing anyone
  hits on a fresh board. **JP102 (DSW)** only needs to come out when powering
  from a battery pack; on USB power it can stay. D801 lights dimly once the
  MCU is powered.
- **Watchdog.** On v2r3.1 sample boards the external watchdog U802 is
  desoldered, because it interferes with flashing: it can assert `nRST` during
  an erase while nothing is kicking `WDI`. Production v2r4 boards will carry a
  DIP switch to isolate it during development instead. `CONFIG_BAC_WATCHDOG_EXT`
  stays enabled in the firmware and simply toggles PC13 into a part that is not
  fitted.

> **On an earlier v2r3 board**, the USB power path fix is not present. You also
> need to jumper VPV and VUSB across R1115 and D1204 to bypass the power mux,
> jumper across R303 to bypass the UVLO, and close JP401 (or bridge J401 pins 1
> to 4 and 12 to 15) if no buck module is fitted. See bac-hardware #48. Shipped
> sample boards are v2r3.1 and do not need this.

> **Reworked boards are development-only.** The v2r3.1 rework lowers the UVLO
> below the 2s pack threshold and stops charging the RTC backup cell. Always
> fit the RBF or DSW jumpers to power the board down when a battery pack is
> connected, otherwise the cells can be deep-discharged.

---

## 5. Build the firmware

**Board revision.** The `eps_stm32f405` target defaults to board revision
2.4.0, the EPS Main Board v2r4, whose INA219 shunts (R401, R601, R602) are
20 mΩ. A v2r3.1 board has 2 mΩ shunts and needs revision 2.3.1, which keeps
their calibration:

```sh
west build -b eps_stm32f405@2.3.1 small-node/app -p always -- \
  -DDTC=/usr/bin/dtc \
  -DEXTRA_CONF_FILE="eps_node.conf"
```

The default build reads the currents of a v2r3.1 board ten times too low. The
revision also selects the USB VBUS pin and the ADS1115 inputs of each board
(section 7). The current-sense ranges are in section 10.

On a v2r4 board, build the default revision:

```sh
west build -b eps_stm32f405 small-node/app -- \
  -DDTC=/usr/bin/dtc \
  -DEXTRA_CONF_FILE="eps_node.conf"
```

- `-DDTC=/usr/bin/dtc` is required on Ubuntu 24.04. The SDK's bundled `dtc`
  crashes with SIGFPE; the system `dtc` (1.7.0 or later, installed above) works.
- `-DEXTRA_CONF_FILE="eps_node.conf"` is **not optional**. The application's
  default build role is a CAN test mode used for protocol validation. Without
  this overlay the firmware builds, flashes and boots, and does nothing you
  would expect from an EPS node. If a board seems dead after flashing, check
  this first. `OVERLAY_CONFIG` is the older spelling, deprecated since Zephyr
  3.4; it still works but `EXTRA_CONF_FILE` is the supported name.
- Any Kconfig symbol can be overridden from the command line with
  `-DCONFIG_<NAME>=y`, which is useful for a one-off without editing an
  overlay. Zephyr caches it in the build directory as `CLI_CONFIG_<NAME>`, so
  it stays in effect until the next pristine build (`-p always`).
- If you switch board target or overlay between builds, add `-p always` to
  clear the build cache. Stale-cache errors do not resemble their actual cause.

**HDRM_EN delay.** `CONFIG_ROCI_HDRM_INHIBIT_S` is the uptime before HDRM_EN
may rise, 1800 s by default. Set it in a `.conf` overlay or on the build
command line, `-DCONFIG_ROCI_HDRM_INHIBIT_S=<seconds>`. Outside a bench image
(`CONFIG_BAC_BENCH_IMAGE`, which `eps_bench.conf` sets) the build refuses less
than 1800 s, the 30 minutes the CubeSat Design Specification sets before
deployables may act after ejection; a bench image takes any value from 0. The
largest value is 65535 s, the range of `hdrm_inhibit_left_s` in housekeeping.
HDRM_EN high arms the release path and does not fire the release.

**CM5 role.** By default, the EPS drives A_PAYLOAD_EN high at boot for
CM5-as-OBC. Set `CONFIG_ROCI_CM5_AS_PAYLOAD=y` in a `.conf` overlay or
use `-DCONFIG_ROCI_CM5_AS_PAYLOAD=y` on the build command line to keep
A_PAYLOAD_EN low at boot for CM5-as-payload. On the v2r2 carrier, an
EPS reset, including a reflash, power cycles the CM5 when its supply
is controlled by the EPS. In SAFE the EPS leaves the 5 V rail on for
CM5-as-OBC and turns it off for CM5-as-payload. A 5 V rail that failed
goes off in both roles. A CM5 that is the OBC then stays off until the
EPS is reset, unless USB C powers it.

To add the CSP-over-UART bench interface on top, see section 8:

```sh
west build -b eps_stm32f405 small-node/app -p always -- \
  -DDTC=/usr/bin/dtc \
  -DEXTRA_CONF_FILE="eps_node.conf;eps_bench.conf"
```

Output: `build/zephyr/zephyr.hex` and `.elf`.

Firmware that goes to other people needs the license texts of the code in it. This writes those of
this repository, of Zephyr and of the modules of the build to one file, with the notices of the Zephyr
sources that have a license of their own:

```sh
python3 scripts/roci-licenses.py build build/licenses.txt
```

---

## 6. Flash

```sh
west flash --runner stm32cubeprogrammer
```

If west cannot find `STM32_Programmer_CLI` it is usually just not on `PATH`:

```sh
export PATH=$PATH:~/STMicroelectronics/STM32Cube/STM32CubeProgrammer/bin
```

**Alternative, the STM32CubeProgrammer GUI**, if the CLI path gives you
trouble: connect the probe to J801, interface ST-LINK, port SWD, mode Normal,
then Connect (expect Device ID `0x413` at around 3.3 V). Erasing & Programming
tab, select `build/zephyr/zephyr.elf`, leave the start address blank, tick
Verify, then Start Programming.

Fallback runners if you are not using an ST-Link: `--runner jlink` and
`--runner openocd`, both over J801.

**Over USB, without a probe.** The STM32's system bootloader takes the
firmware over the USB-C port in DFU mode. Close JP801 (BOOT0 to 3V3), connect
the USB-C port as in section 4 and press SW801 (RESET MCU): the board shows up
as `0483:df11` (`dfu-util -l`). Then:

```sh
west flash --runner dfu-util
```

Open JP801 again and press SW801 to boot the new firmware. Keep JP803 open:
the system bootloader does not pulse WDI_EXT, so with JP803 closed U802 resets
the MCU within 6 to 12 s, in the middle of the download. This path has not
been tried on a v2r4 yet; SWD stays the reference, and the option bytes below
take SWD.

**The MCU carrier.** Its MicroMod STM32F405 processor board takes the same two
paths, for a build of the `micromod_stm32f405` board: SWD on J102, the same
10-pin connector as J801, or DFU over its USB-C port J501, entered by holding
SW102 (BOOT) while pressing and releasing SW101 (RESET).

**Brown-out reset level, once per board.** The STM32 ships with its brown-out
reset off (BOR_LEV = 11 in FLASH_OPTCR). With JP803 open, the default on the
dev kits, U802 does not hold NRST low below 2.93 V either, so set BOR level 3
in the option bytes before the first flight-like run:

```sh
STM32_Programmer_CLI -c port=SWD -ob BOR_LEV=0
STM32_Programmer_CLI -c port=SWD -ob displ | grep BOR_LEV
```

`BOR_LEV=0` is level 3 (reset below the 2.70 V supply range), 1 is level 2,
2 is level 1 and 3 is off. The firmware only reads the level: the boot log
shows `BOR level 3`, and any other level logs a warning and raises an FDIR
warning (subsystem 0x12, code 0x0001). Flashing new firmware leaves the option
bytes as they are.

**External watchdog (U802, JP803).** The firmware sends the first WDI_EXT pulse
early in boot, before the RTC bring-up, and from then on the rail-health
monitor pulses it every 2.5 s as the last step of each loop. U802 keeps
counting across a reset of the MCU, so a commanded REBOOT pulses once more, at
least 0.5 s after the last edge, and holds 0.5 s before the reset: the first
pulse after the boot then falls inside the window. JP803 ships open, so U802 cannot reset the MCU.
With JP803 closed, a board halted at a breakpoint resets after 6 to 12 s, so
keep it open while debugging. To check the reset on the bench, close JP803, run
a build with `eps_bench.conf` and type `wdt_park` in the shell: the pulses
stop and the board resets 6.3 to 11.6 s later.

---

## 7. First contact, the shell

Once flashed you can disconnect the probe, the board runs on USB power alone.
Find the console:

```sh
ls -l /dev/serial/by-id/
```

With more than one board or adapter plugged in, `/dev/ttyACM*` numbers are
handed out in plug-in order and shift around; the names under
`/dev/serial/by-id/` are stable. Then:

```sh
picocom -b 115200 /dev/serial/by-id/<your-eps-device>
```

The console is a USB CDC device: it only exists once the board has enumerated,
and it disappears on every reset. Exit picocom with `Ctrl-A` then `Ctrl-X`.
On a v2r4 board PA9 is not connected, so revision 2.4.0 leaves VBUS sensing off
and the board enumerates without it; revision 2.3.1 keeps sensing VBUS on PA9.
The boot log names the input the power mux runs from, from VIN_STAT on PA10.
Over the USB console it always reads `input USB`: the TPS2121 prefers USB
above about 4.39 V, and plugging or unplugging USB does not reset the board.
For the VPV case, read bit 0 of `eps_status` in the housekeeping over CAN
(BAC-FSW-SDD-001, the HK packet).

> The interactive shell used in the rest of this section comes from
> `eps_bench.conf`, not from `eps_node.conf`. A plain `eps_node.conf` build
> prints the boot log and the running telemetry on this console but has no
> `uart:~$` prompt, which is deliberate: a node overlay should not put a
> console shell into what is otherwise the flight build. Rebuild with
> `-DEXTRA_CONF_FILE="eps_node.conf;eps_bench.conf"` for the commands below.

A healthy boot looks like this:

```
*** Booting Zephyr OS build v3.7.1 ***
<inf> main: Rocinante v1.0.0
<inf> main: Node address: 1
<inf> watchdog: WDI kick thread started, period=1000 ms
<inf> csp_setup: Initializing CSP - node address 1
<inf> eps_node: EPS node starting, CSP address 1, peer 24
<inf> eps_node: Rail monitor started - interval 200 ms
<inf> eps_node: EPS node init complete
```

The `Rocinante` line has the version of the build, from the same `git describe`
as the `projectVersion` of BacSbc, so the EPS and the CM5 show the same one when
they come from the same commit. `-dirty` at its end means that the checkout had
changes, and `unknown` that git had no answer, as in an archive without the
history or in a checkout that another user owns. The build then prints git's
reason. With an older git, such as 2.39, the version of BacSbc can end in
`-dirty` on a clean checkout. A `git status` before its first build avoids that.

The status LED on PA15 is the quickest health indicator:

| Pattern | Meaning |
|---------|---------|
| 500 ms blink | bring-up, the rail monitor has not read PGOOD yet |
| Solid on | NOMINAL, every commanded rail reports PGOOD |
| 100 ms blink | SAFE, or a commanded rail is not good |

**Sanity check:**

```
device list
```

Lists every driver and whether it bound. All entries should read `READY`,
including both I2C buses, the CAN controllers and the sensors.

**Sensor reads:**

```
sensor get tmp1075@49
sensor get ina219@40      # 3V3 rail
sensor get ina219@42      # charger
sensor get ina219@45      # 5V rail
```

> **Do not run `sensor get ads1115@48`.** The ADS1115 is an ADC-API device, not
> a sensor-API device. The sensor shell calls through the wrong function table
> for it and hangs the board. Use a direct register read instead:
>
> ```
> i2c read i2c@40005400 48 0 2
> ```
>
> That reads the raw conversion register on I2C1, for the input the firmware
> selected last. BAT_VSNS is on AIN1 at ±1.024 V through 100k/5k1 on v2r4,
> `raw * 1024 * 105100 / (32768 * 5100)` mV, and on AIN0 at ±2.048 V through
> 90k/16k on v2r3.1, `raw * 6625 / 16000` mV. The board devicetree carries the
> mapping of each revision in its `zephyr,user` node.

**Other useful commands:**

```
kernel threads
date get
log disable ads1115
```

`kernel threads` shows every RTOS thread by name (heartbeat, housekeeping, CAN
router and so on) with its priority, where a lower number runs first under
contention. The RTC comes up before `main()`: the firmware starts the LSE
(Y802) and waits up to 3 s for it, falls back to the LSI if it does not start,
and the boot log says which (`RTC on LSE` or `RTC on LSI`) and whether the time
survived the reset. On the LSI, or with no backup cell (dev kits ship without
the MS621T), the time does not survive a power cycle and `rtc_epoch` reads 0
until the SBC sets the clock over CSP port 10. The `log`
commands come from `CONFIG_LOG_CMDS` in `eps_bench.conf` and let you mute a
noisy module in place instead of rebuilding.

### Known issues

| Symptom | Cause and status |
|---|---|
| `ADS1X1X[0x48]: error writing/reading register 0x1 (-5)` | I2C transaction failure, most likely the part itself. The manual ADS1115 rework on v2r3.1 sample boards has proven inconsistent and some boards do not respond at all. Run `i2c scan i2c@40005400`: you should see both `0x48` and `0x49`. If `0x48` is absent, treat the battery reading on that board as unavailable. |
| Load-switch current only in the debug log | The firmware reads LSW_VSNS (AIN0 on v2r4, AIN1 on v2r3.1) every housekeeping cycle and logs it at debug level (`log enable dbg hk`); it is not in the HK packet. A reading at full scale is a TPS1HB08 fault and raises an FDIR warning. AIN2 and AIN3 are not connected. |

---

## 8. CAN over bacBus

**Bring-up in progress.** The steps below are the current best-known procedure;
end to end CAN over a bacBus interconnect has not been fully validated yet.
Treat this as a starting point, and see the troubleshooting table, which is
built from real debugging rather than hypotheticals.

The node transmits on **CAN_1**. The chosen `zephyr,canbus` is `can1`; CAN_2 is
opened as a standby interface for failover only.

### Wiring

bacBus pin assignment, **v4r2**:

| bacBus pin | Signal |
|------------|--------|
| 1 | CAN_1_L |
| 2 | CAN_1_H |
| 5 | CAN_2_L |
| 6 | CAN_2_H |

> **The low line comes first.** v4r2 swapped CAN H and L relative to v4r1 for
> layout reasons, so a harness built against the older pinout has the pair
> inverted. Inverted H and L presents as a transmitter whose error counter
> climbs while the analyzer sees no traffic at all.

Connect the adapter to the broken-out CAN_1 pins: CANH, CANL, **and a ground
reference to the system**. Do not skip the ground.

**Check the termination rather than assuming it.** The bacBus standard puts
termination at the physical ends of the stack. The EPS carries a split
termination for each bus (two series resistors with a capacitor to ground at
the midpoint, 120 ohm electrically), connected through solder jumpers that ship
open, so the EPS does not terminate the bus until you close them. On v2r3.x,
JP901 (CAN_1) and JP1001 (CAN_2) are two-pad jumpers: bridge them to terminate.
On v2r4 they are three-pad jumpers, one resistor on each side and the
capacitor's ground connection in the middle; all three pads have to be bridged.
For a bench with one adapter, close the CAN_1 jumper and terminate the adapter
end. With everything powered down, a correctly terminated bus then measures
about 60 ohm across CANH and CANL; 120 ohm means only one end is terminated,
and an open reading means neither.

### Bringing up the host interface

Confirm your adapter's firmware type first. If it enumerates directly as `can0`
(candleLight or gs_usb):

```sh
sudo ip link set can0 type can bitrate 500000
sudo ip link set up can0
```

If it appears as a serial device instead (slcan firmware; check
`ls -l /dev/serial/by-id/` and `dmesg` after plugging it in):

```sh
sudo slcand -o -c -s6 /dev/serial/by-id/<your-adapter-device> can0
sudo ip link set up can0
```

`-s6` selects 500 kbit/s; the `ip link set can0 type can bitrate` line from
the gs_usb case does not apply to slcan.

Run these as **two separate commands**. A swallowed line break leaves the
interface down with no error.

Verify before going further:

```sh
ip -details link show can0
```

You want `state ERROR-ACTIVE`, `bitrate 500000`, and no `LISTEN-ONLY` flag.

Bring the host interface up **before** powering the EPS. A lone node with
nobody to acknowledge its frames climbs to error-passive and stops there: ISO
11898-1 does not increment the transmit error counter for an acknowledgement
error once the node is already error-passive, so pure lack of ACK will not
drive it to `BUS_OFF` on its own. That state is what the firmware reports as
`CAN state degraded`. Fix the host side, then power-cycle the EPS.

Watch:

```sh
candump -td can0
```

Expect the 64-byte housekeeping packet arriving as roughly nine CFP fragments
in a burst, plus heartbeat frames every 500 ms.

### Troubleshooting

The firmware logs its CAN state to the console, and the two counters tell you
which half of the link is broken:

```
CAN state degraded/BUS_OFF (tx_err=X rx_err=Y)
```

| Pattern | Meaning |
|---|---|
| `rx_err` climbing, `tx_err` low or zero | The EPS is receiving something it cannot decode cleanly. Check the host bitrate against the 500 kbps the node uses, then termination and noise. |
| `tx_err` climbing, `rx_err` zero | The EPS transmits cleanly but nothing acknowledges it. Check CANH and CANL polarity first, including the v4r2 pin order above, since a swapped pair looks exactly like this. Then check that the host interface is up and not in listen-only mode, and check termination. |
| Both high | General bus fault: termination, ground reference, or a broken physical connection. |

Plain `candump` hides error frames, which is the difference between "the
adapter is on the pair but misconfigured" and "the adapter is not on the pair
at all". To see them, and the adapter's own counters:

```sh
candump -e any,0:0,'#FFFFFFFF'
ip -details -statistics link show can0
```

If the EPS transmit error counter climbs while the adapter counters stay at
absolute zero, there is no electrical path and the problem is wiring, not
configuration.

Then check, in rough order of likelihood:

1. `can0` is still up. It can drop silently if the adapter is unplugged or
   re-enumerated.
2. CANH and CANL not swapped, against the v4r2 order above.
3. About 60 ohm across CANH and CANL, measured with everything powered off.
4. Ground reference actually connected.
5. You are on the CAN_1 pins, not CAN_2.
6. Continuity through the physical bacBus interconnect itself, at both ends.

To confirm the adapter and host stack are fine in isolation, independent of the
EPS: run `cansend can0 123#DEADBEEF` in one terminal while `candump` runs in
another. If you see your own frame echoed, the problem is downstream of the
adapter.

### What has to agree between the two ends

The protocol layer is symmetric by construction rather than by agreement: the
F Prime deployment builds libcsp from the same West module, at the same
revision, that the Zephyr firmware links. `csp_conf.version` defaults to 2 on
both and neither side changes it, so both frame with CFP2, and
`CSP_BUFFER_SIZE`, `CSP_QFIFO_LEN` and `CSP_CONN_MAX` take the same defaults
in the Zephyr Kconfig and the libcsp CMake. The shared message structs come
from one `msg_defs.h` with compile-time size guards, and `CspBridge` casts the
received buffer straight onto them, so a layout change cannot drift.

What is not symmetric, and has to be set consistently by hand:

| Property | Small node | Large node |
|---|---|---|
| Bit rate | `bitrate = <500000>` in the board DTS, reapplied by `can_set_bitrate` at interface open | `BitRate=500000` in `30-can0.network` |
| Frame format | bxCAN, CAN 2.0B only | MCP251863 is FD capable; `30-can0.network` pins classic |
| Node address | `CONFIG_BAC_NODE_ADDRESS` | `BAC_NODE_SBC` passed to the driver |
| RX acceptance | one hardware filter, destination equal to this node | promiscuous, filtered in software on destination |

The receive asymmetry is worth knowing during bring-up. The small node's
controller accepts only frames whose CFP2 destination field equals its own
address, so a CSP broadcast (destination `0x3FFF`) never reaches it. The large
node accepts every frame and discards in software. Every BAC service is
unicast, so this does not change behavior, but it does mean an analyzer and
the large node see traffic the small node does not.

Note also that the sample point is not pinned on either side. The DTS asks for
87.5 percent, but `can_set_bitrate` recalculates the timing at interface open,
and `30-can0.network` declares only a bit rate and leaves the rest to the
kernel. Read the effective value back with `ip -details link show can0` rather
than assuming.

### What crosses the bus

| Direction | Port | Payload | Cadence |
|---|---|---|---|
| EPS to SBC | 8 heartbeat | 11 bytes | 2 Hz |
| EPS to SBC | 11 housekeeping | 64 bytes, about nine CFP fragments | 1 Hz, plus one per SYNC |
| EPS to SBC | 16 power alert | 10 bytes | on threshold crossing |
| EPS to SBC | 17 FDIR | 12 bytes | on anomaly |
| SBC to EPS | 9 SYNC | 1 byte | on command |
| SBC to EPS | 10 time | 10 bytes | after first heartbeat, then every 10 minutes |
| SBC to EPS | 12 telecommand | 20 bytes, 4-byte reply on the same connection | on command |
| SBC to EPS | 13 parameter | 2 bytes, 8-byte reply on the same connection | on command |

A healthy idle bus is therefore two heartbeat frames per second and one
nine-frame housekeeping burst per second, from the EPS only. The SBC is silent
until it has a reason to speak, apart from the periodic time sync.

### CSP over UART, without a CAN bus

`eps_bench.conf` carries the bench instrumentation: the Zephyr shell and
sensor shell used in section 7, the `log` commands, and a CSP KISS interface
on UART4 (header J803, 115200 8N1)
and makes it the default route, so a host with a serial adapter can exercise
telecommands (port 12), housekeeping (11) and SYNC (9), and receive FDIR alerts
(17), with no CAN bus and no USB-CAN adapter. Do not use this overlay for
flight: routing belongs on CAN there.

---

## 9. Ground segment, native F Prime

This runs the same F Prime application that runs on the CM5, built for a plain
x86 desktop instead. No CM5 required.

**9.1 Fetch the F Prime framework.** It is a git submodule, not a west module,
so `west update` does not populate it:

```sh
cd ~/bac/bac-software
git submodule update --init --recursive
```

**9.2 Set up the F Prime Python environment.** The launch script expects a
virtualenv at this exact path and name:

```sh
cd large-node/fprime
uv venv fprime-venv
source fprime-venv/bin/activate
uv pip install -r lib/fprime/requirements.txt
```

**9.3 Build with the native CSP transport.** libcsp and its SocketCAN driver
are always built for the aarch64 CM5 target and are opt-in for native Linux
builds, so the option has to be set explicitly:

```sh
cd BacSbc
fprime-util generate -DBAC_ENABLE_NATIVE_LIBCSP=ON
fprime-util build
```

Leaving the option off is the right choice for unit tests, which run natively
and are meant to stay in stub mode.

**9.4 Launch, two processes.** Nothing starts the flight-software binary for
you on a desktop, systemd does that on the real CM5, so run both by hand.

Terminal 1, the ground station, pointed at the native build's dictionary:

```sh
cd ~/bac/bac-software/large-node/fprime && source fprime-venv/bin/activate && cd BacSbc
fprime-gds --dictionary ../build-artifacts/Linux/BacSbc/dict/BacSbcTopologyDictionary.json
```

Terminal 2, the flight software itself:

```sh
cd ~/bac/bac-software/large-node/fprime
./build-artifacts/Linux/BacSbc/bin/BacSbc -a 127.0.0.1 -p 50000
```

Neither needs `sudo`.

**9.5 Confirm the transport is real.** Watch the flight-software startup
output:

- Real build: `INIT CAN: device: [can0], bitrate: 500000, promisc: 1`
- Stub build: `CspInterface: libcsp not available - stub mode`

A stub build still reports itself as connected to the ground station while
receiving nothing, so this check is worth doing. If you see the stub line,
`BAC_ENABLE_NATIVE_LIBCSP` did not take; rebuild with it explicitly set.

**Expected harmless noise on a desktop**, all of it CM5 hardware that is not
present:

- `HkCollector ... SENSOR_READ_FAIL ... BNO086`, and the same for `CPU`, with
  `err=3` where thermal zone 0 is not `cpu-thermal` or `err=1` where there is none
- `CamCapture ... capture failed ... cameras not initialized`
- A one-time note about insufficient permissions for realtime task priority.
  Cosmetic; `sudo setcap 'cap_sys_nice=eip' <binary>` silences it.
- `ReceiveTask failed to open port` before the ground station is up. Start
  order matters: `can0`, then EPS power, then the GDS, then the flight
  software.

Open `http://localhost:5000`. With the EPS on the bus, expect its heartbeat and
housekeeping to appear as telemetry.

---

## 10. Reference

**CSP node addresses**, from `shared/include/bac/node_ids.h`:

| Address | Node |
|---|---|
| 1 | EPS |
| 8 | MCU-1 |
| 9 | MCU-2 |
| 24 | SBC (CM5, F Prime) |
| 40 | Ground station |

The header is the authority.

Addresses come in bands, one per node class: 0 to 7 system (1 is the EPS, the
power and safety authority), 8 to 15 small nodes, 16 to 23 medium nodes, 24 to
31 large nodes, 40 to 47 ground, and 32 to 39 and 48 to 62 spare. A new node
takes a free address in the band of its class, between 1 and 62: CFP2 carries
the sender in 6 bits, so two addresses that differ only above bit 5 would
alias in fragment reassembly, and 63 is reserved.

**CSP application ports:**

| Port | Service |
|---|---|
| 8 | Heartbeat |
| 9 | Sync |
| 10 | Time |
| 11 | Housekeeping |
| 12 | Command |
| 13 | Parameter |
| 14 | Function |
| 15 | Verify |
| 16 | Power alert |
| 17 | FDIR |
| 18 | File |

Ports 14, 15 and 18 are allocated but have no server yet.

**EPS sensor map:**

| Bus | Address | Device |
|---|---|---|
| I2C1 (`i2c@40005400`) | 0x48 | ADS1115, battery divider |
| I2C1 (`i2c@40005400`) | 0x49 | TMP1075, board temperature |
| I2C2 (`i2c@40005800`) | 0x40 | INA219, 3V3 rail |
| I2C2 (`i2c@40005800`) | 0x42 | INA219, charger |
| I2C2 (`i2c@40005800`) | 0x45 | INA219, 5V rail |

**INA219 current-sense ranges.** The range of each channel is a devicetree
setting: `pg` sets the gain and `lsb-microamp` the current LSB, which the
Zephyr 3.7.1 driver counts in units of 10 µA despite its name. Revision 2.4.0
(v2r4, 20 mΩ shunts) sets:

| Channel | Address | Range | `pg` | `lsb-microamp` | Calibration |
|---|---|---|---|---|---|
| 3V3 regulator output (U602) | 0x40 | 4 A | 1 (±80 mV) | 13 (130 µA) | 15753 |
| Charger input (U401) | 0x42 | 2 A | 0 (±40 mV) | 7 (70 µA) | 29257 |
| 5V regulator output (U601) | 0x45 | 4 A | 1 (±80 mV) | 13 (130 µA) | 15753 |

The bus range is 16 V on the regulator outputs and 32 V on the charger input,
since the USB-C PD request can be set up to 20 V. Revision 2.3.1 (v2r3.1, 2 mΩ)
keeps the INA219 power-on gain and bus range, with `lsb-microamp` 500.

A board with a different module can select another range for a channel in an
overlay passed with `-DEXTRA_DTC_OVERLAY_FILE`:

| Range | `pg` | `lsb-microamp` | Status |
|---|---|---|---|
| 2 A | 0 | 7 | default on the charger input |
| 4 A | 1 | 13 | default on the regulator outputs |
| 8 A | 2 | 25 | experimental |

```dts
&ina219_5v {
	pg = <2>;
	lsb-microamp = <25>;
};
```

Limits of the larger ranges: the shunts are rated 1 W, so continuous current
tops out near 7 A and 8 A is for peaks only. The resolution stays at 0.5 mA in
every range, set by the 10 µV shunt-voltage step, and the larger ranges bring
larger offset and gain error, so small currents read less accurately. Above
4 A, the module's own current path (pads, traces, the socket pins of a
development build) is the user's responsibility. The build fails when
`lsb-microamp` is too small to cover the range set by `pg`.

The boot log prints the shunt, range and LSB of each channel, and the
parameter service returns the range in mA: 0x30 for the 3V3 output, 0x31 for
the charger input and 0x32 for the 5V output (`RANGE_3V3_MA`, `RANGE_CHG_MA`
and `RANGE_5V_MA` in the `READ_MCU_PARAM` command of F Prime).

---

## 11. Related documents

| Document | Description |
|----------|-------------|
| [BAC-FSW-SDD-001](BAC-FSW-SDD-001.md) | Flight software architecture |
| [BAC-FSW-TN-001](BAC-FSW-TN-001.md) | Communication protocol trade study |
| [BAC-FSW-TP-001](BAC-FSW-TP-001.md) | CSP over CAN PoC test procedure |
| [BAC-FSW-QA-001](BAC-FSW-QA-001.md) | Code quality and static analysis guide |
| [BAC-SBC-SUM-001](../../large-node/docs/BAC-SBC-SUM-001.md) | The equivalent guide for the CM5 large node |

---

## 12. Getting help

Join `#flight-software` on the Discord and check the project board on Codeberg
for what is currently in progress. If you hit something not covered here it is
genuinely useful to report: several of the known issues above were only found
by someone actually trying this end to end.

---

## Appendix A – Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.3.14 | 2026-12-26 | Gui (community) | Section 5: the CM5 role at build time (#335), and what SAFE does to the 5 V rail in each role (#348). |
| 0.3.13 | 2026-12-24 | Gui (community) | Section 3: `west patch apply` after `west update`, what `west patch clean` deletes, and the build that stops when a patch is missing (#319). |
| 0.3.12 | 2026-12-16 | Gui (community) | Section 9: the `SENSOR_READ_FAIL` a desktop logs, for the BNO086 and for the CPU temperature (#334), without the INA260s the v2 carrier dropped. |
| 0.3.11 | 2026-11-24 | Gui (community) | Section 6: flashing over USB DFU without a probe, with JP801, SW801 and JP803 open, not yet tried on a v2r4, and the two paths of the MCU carrier, SWD on J102 and DFU with SW102 and SW101. |
| 0.3.10 | 2026-11-11 | Gui (community) | Header: the date of the last revision, and the status and target for v2r4, the default build, with the v2r3.1 sample boards on board revision 2.3.1. |
| 0.3.9 | 2026-11-10 | Gui (community) | Section 7: over USB the boot log always reads `input USB`, so the VPV case is read from bit 0 of `eps_status` in housekeeping. |
| 0.3.8 | 2026-11-10 | Gui (community) | Section 5: where to set `CONFIG_ROCI_HDRM_INHIBIT_S`, why 1800 s is the floor outside a bench image, and its cap at 65535 s. |
| 0.3.7 | 2026-11-10 | Gui (community) | Section 6: the first WDI_EXT pulse before the RTC bring-up, and the edge and the 0.5 s hold of a commanded REBOOT. |
| 0.3.6 | 2026-11-09 | Gui (community) | Section 5: the board revision comes before the first build command and names what else it selects. |
| 0.3.5 | 2026-11-09 | Gui (community) | Section 7: the RTC starts on the LSE with a 3 s timeout and an LSI fallback, and the boot log reports the source and whether the time survived. |
| 0.3.4 | 2026-11-09 | Gui (community) | Section 6: the rail-health monitor pulses the external watchdog, JP803 while debugging, and the `wdt_park` bench check of the reset. |
| 0.3.3 | 2026-11-09 | Gui (community) | Section 6: set the brown-out reset to level 3 in the option bytes once per board with STM32CubeProgrammer, and the boot check that reports it. |
| 0.3.2 | 2026-11-09 | Gui (community) | Section 7: the ADS1115 inputs of each revision (BAT_VSNS on AIN1 at ±1.024 V through 100k/5k1 on v2r4, AIN0 on v2r3.1) and the load-switch current in the debug log. |
| 0.3.1 | 2026-11-09 | Gui (community) | Section 7: revision 2.4.0 enumerates without VBUS sensing, since PA9 is not connected on v2r4, and the boot log names the input source from VIN_STAT. |
| 0.3.0 | 2026-11-02 | Gui (community) | Board revisions of the EPS target in section 5: 2.4.0 (v2r4, 20 mΩ INA219 shunts) is the default and 2.3.1 keeps the 2 mΩ calibration of v2r3.1. INA219 current-sense ranges in section 10: the defaults, the selectable ranges with their limits, and where the active range shows. |
| 0.2.1 | 2026-10-21 | Manuel | Corrected section 4 (JP102 only matters on battery power), section 8 (the split termination is fitted but its solder jumpers ship open on v2r3.x and v2r4; the slcan bitrate is set by `-s6`) and the prerequisite wording; noted the command-line Kconfig override and its caching in section 5. |
| 0.2.0 | 2026-08-30 | Gui (community) | Added the protocol-agreement and traffic tables to section 8: what is symmetric by construction (same libcsp module, CFP2, shared message structs) and what has to be set consistently by hand (bit rate, frame format, address, RX acceptance), the receive asymmetry between the two transports, and the note that the sample point is not pinned on either side. |
| 0.1.0 | 2026-08-29 | Gui (community), from the maintainer's bench draft | Initial release. Build, flash and bring-up for the EPS Main Board v2r3.1; USB shell and CSP-over-UART bench interfaces; CAN over bacBus v4r2 with the corrected pin order and the termination jumper defaults; native F Prime ground segment. Supersedes the bring-up notes in issue #96. |
