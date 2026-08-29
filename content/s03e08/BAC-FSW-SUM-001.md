# BAC-FSW-SUM-001 — EPS Build, Flash and Bring-up Guide

**Target:** EPS Main Board v2r3.1 (sample boards), Zephyr v3.7.1, the `small-node/` workspace of `bac-software`.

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
  the firmware-type distinction), jumper wires, 120 ohm termination, and a
  bacBus-compatible breakout or interconnect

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
```

This fetches Zephyr and the required modules (HALs, CMSIS, picolibc, mbedTLS,
libcsp) into `zephyr/` and `modules/` next to the repository, at the revisions
pinned in `small-node/west.yml`. Both are covered by `.gitignore`: they are not
part of the repository, west owns them, and re-running `west update` re-syncs
them whenever the manifest changes.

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
- Remove **JP101 (RBF)** and **JP102 (DSW)**. With either jumper fitted the
  board will not boot. This is intentional, they are the flight-safety
  inhibits, and it is the first thing anyone hits on a fresh board. D801 lights
  dimly once the MCU is powered.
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

```sh
west build -b eps_stm32f405 small-node/app -- \
  -DDTC=/usr/bin/dtc \
  -DOVERLAY_CONFIG="eps_node.conf"
```

- `-DDTC=/usr/bin/dtc` is required on Ubuntu 24.04. The SDK's bundled `dtc`
  crashes with SIGFPE; the system `dtc` (1.7.0 or later, installed above) works.
- `-DOVERLAY_CONFIG="eps_node.conf"` is **not optional**. The application's
  default build role is a CAN test mode used for protocol validation. Without
  this overlay the firmware builds, flashes and boots, and does nothing you
  would expect from an EPS node. If a board seems dead after flashing, check
  this first.
- If you switch board target or overlay between builds, add `-p always` to
  clear the build cache. Stale-cache errors do not resemble their actual cause.

To add the CSP-over-UART bench interface on top, see section 8:

```sh
west build -b eps_stm32f405 small-node/app -p always -- \
  -DDTC=/usr/bin/dtc \
  -DOVERLAY_CONFIG="eps_node.conf;eps_bench.conf"
```

Output: `build/zephyr/zephyr.hex` and `.elf`.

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

Fallback runners if you are not using an ST-Link: `--runner jlink`,
`--runner openocd`, `--runner dfu-util`.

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
and it disappears on every reset. Press Enter for a clean `uart:~$` prompt if
boot-log lines are still scrolling. Exit picocom with `Ctrl-A` then `Ctrl-X`.

A healthy boot looks like this:

```
*** Booting Zephyr OS build v3.7.1 ***
<inf> main: Node address: 4
<inf> watchdog: WDI kick thread started, period=1000 ms
<inf> csp_setup: Initializing CSP - node address 4
<inf> eps_node: EPS node starting, CSP address 4, peer 1
<inf> eps_node: Rail monitor started - interval 200 ms
<inf> eps_node: EPS node init complete
```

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
> That reads the raw conversion register on I2C1. Convert to millivolts with
> `raw * 6625 / 16000`. The ratio is specific to the v2r3.x R207/R208 divider;
> v2r4 changes it.

**Other useful commands:**

```
kernel threads
date get
log disable ads1115
```

`kernel threads` shows every RTOS thread by name (heartbeat, housekeeping, CAN
router and so on) with its priority, where a lower number runs first under
contention. `date get` reads the RTC; on reworked sample boards the backup cell
is not charged in circuit, so time does not survive a power cycle and
`rtc_epoch` reads 0 until the SBC sets the clock over CSP port 10. The `log`
commands come from `CONFIG_LOG_CMDS`, enabled in `eps_node.conf`, and let you
mute a noisy module in place instead of rebuilding.

### Known issues

| Symptom | Cause and status |
|---|---|
| `ADS1X1X[0x48]: error writing/reading register 0x1 (-5)` | I2C transaction failure, most likely the part itself. The manual ADS1115 rework on v2r3.1 sample boards has proven inconsistent and some boards do not respond at all. Run `i2c scan i2c@40005400`: you should see both `0x48` and `0x49`. If `0x48` is absent, treat the battery reading on that board as unavailable. |
| AIN1 to AIN3 unused | The load-switch sense (LSW_VSNS) is wired to AIN1 but the firmware does not read it yet. |
| EPS is CSP address 4 | A renumbering is proposed that would make the EPS address 1, as the power and safety authority. Check `shared/include/bac/node_ids.h` for the current values. |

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
> climbs while the analyser sees no traffic at all.

Connect the adapter to the broken-out CAN_1 pins: CANH, CANL, **and a ground
reference to the system**. Do not skip the ground.

**Termination is not fitted by default.** JP901 (CAN-1) and JP1001 (CAN-2) ship
open on the EPS board, and the bacBus standard puts termination at the physical
ends of the stack. With everything powered down, a correctly terminated bus
measures about 60 ohm across CANH and CANL. Reading 120 ohm means only one end
is terminated.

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

Run these as **two separate commands**. A swallowed line break leaves the
interface down with no error.

Verify before going further:

```sh
ip -details link show can0
```

You want `state ERROR-ACTIVE`, `bitrate 500000`, and no `LISTEN-ONLY` flag.

Bring the host interface up **before** powering the EPS. A lone node with
nobody to acknowledge its frames walks itself toward `BUS_OFF`. If that
happens, fix the host side first, then power-cycle the EPS.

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
| `rx_err` climbing, `tx_err` low or zero | The EPS is receiving something it cannot decode cleanly. Check CANH and CANL polarity first, including the v4r2 pin order above. |
| `tx_err` climbing, `rx_err` zero | The EPS transmits cleanly but gets no acknowledgement. Check that the host interface is actually up and not in listen-only mode, and check termination. |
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

### CSP over UART, without a CAN bus

`eps_bench.conf` adds a CSP KISS interface on UART4 (header J803, 115200 8N1)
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

- `HkCollector ... SENSOR_READ_FAIL ... INA260 / BNO086`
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
| 1 | SBC (CM5, F Prime) |
| 2 | MCU-1 |
| 3 | MCU-2 |
| 4 | EPS |
| 16 | Ground station |

A renumbering that would swap the EPS and the SBC is proposed but not merged.
The header is the authority.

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
