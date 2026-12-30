# Rocinante – EPS Node Firmware: Build, Flash & Bring-Up Guide

**Target:** EPS Main Board v2r3.1 (sample boards) · Zephyr v3.7.1 · `bac-software`, `small-node/` workspace
**Status:** Draft, compiled from bring-up notes and bench testing – pending review by the firmware maintainer. Where something is unconfirmed or currently broken, it is marked explicitly below rather than glossed over.

---

## 1. What this covers

Cloning the workspace, building and flashing the Roci EPS node firmware, talking to the board over a USB shell, bringing up CSP over CAN across the bacBus interconnect, and connecting it to a native F Prime ground segment on a desktop. Each section notes what has been verified on real hardware and what is still open.

---

## 2. Prerequisites

**Hardware**
- EPS Main Board v2r3.1 (or later)
- SWD probe – any works (ST-Link V3MINIE used in testing)
- USB-C cable
- For CAN bring-up: a CAN-USB adapter (CANable 2.0 tested; see §7 for firmware-type notes), jumper wires, 120 Ω termination, a bacBus-compatible breakout or interconnect

**Software** – Ubuntu 24.04 tested.

```sh
sudo apt install --no-install-recommends \
  git cmake ninja-build gperf ccache dfu-util \
  device-tree-compiler wget python3-dev python3-pip \
  python3-setuptools python3-tk python3-wheel xz-utils \
  file make gcc gcc-multilib g++-multilib libsdl2-dev \
  libmagic1 picocom can-utils
```

Install `uv` (used throughout this guide for Python tooling) if you don't already have it, then install `west` through it:

```sh
uv tool install west
```

**Zephyr SDK 0.17.1** – use 0.17.1 or later, not 0.17.0. The 0.17.0 host tools fail against the glibc shipped in Ubuntu 24.04, and the failure is not self-explanatory.

```sh
cd ~
wget https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v0.17.1/zephyr-sdk-0.17.1_linux-x86_64.tar.xz
tar xf zephyr-sdk-0.17.1_linux-x86_64.tar.xz
cd zephyr-sdk-0.17.1
./setup.sh -t arm-zephyr-eabi -h -c
```

**STM32CubeProgrammer** – install from ST's site for the flashing step. After installing, grant your user USB access to the probe without `sudo`:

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

This fetches Zephyr and all required modules (HAL, CMSIS, picolibc, mbedTLS, libcsp) into `zephyr/` and `modules/` next to the repo, at the revisions pinned in `small-node/west.yml`. Both are already covered by `.gitignore` – they are not part of the repository, `west` owns them, and re-running `west update` re-syncs them whenever `west.yml` changes.

**Python environment for Zephyr's own build tooling:**

```sh
cd ~/bac/bac-software
uv venv
source .venv/bin/activate
uv pip install -r zephyr/scripts/requirements.txt
```

Keep this venv active for the build steps below.

---

## 4. Prepare the board

- Connect USB-C. On v2r3.1 sample boards, USB power alone is sufficient – the USB power path fix is already applied.
- Remove **JP101 (RBF)** and **JP102 (DSW)**. With either jumper in place the board will not boot – this is intentional (they're the flight-safety inhibits) and is the first thing anyone hits on a fresh board.
- **Watchdog note:** on v2r3.1 sample boards, the external watchdog (U802) has been desoldered, because it was found to interfere with flashing (it can assert `nRST` while erasing if nothing is kicking `WDI`). Production v2r4 boards will carry a DIP switch to bypass it during development instead.

> **If you have an earlier v2r3 (not v2r3.1) board:** the USB power path fix above is not present. You will additionally need to (1) jumper VPV/VUSB across R1115/D1204 to bypass the power mux, (2) jumper across R303 to bypass UVLO, and (3) close the battery bypass jumper JP401 (or bridge J401 pins 1–4 to 12–15) if no buck module is installed. See `bac-hardware#48`. Sample boards shipped are v2r3.1 and don't need this.

---

## 5. Build the firmware

```sh
west build -b eps_stm32f405 small-node/app -- \
  -DDTC=/usr/bin/dtc \
  -DOVERLAY_CONFIG="eps_node.conf" \
  -DCONFIG_LOG_CMDS=y
```

- **`-DDTC=/usr/bin/dtc`** – required on Ubuntu 24.04. The SDK's bundled `dtc` crashes with SIGFPE; the system `dtc` (1.7.0+, installed above) works.
- **`-DOVERLAY_CONFIG="eps_node.conf"`** – this is not optional. The application's default build role is a CAN test mode used for protocol validation. Without this overlay, the firmware builds, flashes, and boots – and does nothing you'd expect from an EPS node. If a board seems dead after flashing, this is the first thing to check.
- **`-DCONFIG_LOG_CMDS=y`** – not in the tracked overlay; adds the interactive `log` shell command (`log disable/enable/halt/go`), useful for quieting noisy log output during bench work. Optional but recommended.
- If you switch board target or overlay between builds, add `-p always` to clear the build cache – stale-cache errors do not resemble their actual cause.

Output: `build/zephyr/zephyr.hex` / `.elf`.

---

## 6. Flash

```sh
west flash --runner stm32cubeprogrammer
```

If `west flash` can't find `STM32_Programmer_CLI`, it's usually just not on `PATH`:

```sh
export PATH=$PATH:~/STMicroelectronics/STM32Cube/STM32CubeProgrammer/bin
```

**Alternative – STM32CubeProgrammer GUI**, if the CLI path gives you trouble: connect the probe to J801, interface ST-LINK / port SWD / mode Normal → Connect (expect Device ID `0x413`, ~3.3 V) → Erasing & Programming tab → select `build/zephyr/zephyr.elf` → leave start address blank → tick Verify → Start Programming.

Fallback runners if you're not using an ST-Link: `--runner jlink`, `--runner openocd`, `--runner dfu-util`.

---

## 7. First contact – the shell

Once flashed, disconnect the probe if you like – the board should run on USB power alone. Find the console:

```sh
ls -l /dev/serial/by-id/
```

If you have more than one board or adapter plugged in, `/dev/ttyACM*` numbers are handed out in plug-in order and will shift around; the names under `/dev/serial/by-id/` are stable. Then:

```sh
picocom -b 115200 /dev/serial/by-id/<your-eps-device>
```

The console is a USB CDC device – it only exists once the board has enumerated, and it disappears on every reset. Press Enter to get a clean `uart:~$` prompt if boot-log lines are still scrolling. Exit picocom with `Ctrl-A` then `Ctrl-X`.

**Sanity check:**

```
device list
```

Lists every driver and whether it bound. All entries should read `READY`, including both I2C buses, the CAN controllers, and the sensors.

**Sensor reads:**

```
sensor get tmp1075@49
sensor get ina219@40      # 3V3 rail
sensor get ina219@42      # charger
sensor get ina219@45      # 5V rail
```

> ### ⚠ Do not run `sensor get ads1115@48`
> The ADS1115 is an ADC-API device, not a sensor-API device. The sensor shell calls through the wrong function table for it and will hang the board. Use a direct register read instead:
> ```
> i2c read i2c@40005400 48 0 2
> ```
> This reads the raw conversion register on I2C1. Convert to millivolts with `raw × 6625 ÷ 16000`. Note this ratio is specific to the v2r3.x divider network – the firmware's own comments flag that v2r4 will use a different ratio. See the known-issues box below – this measurement has open bugs and, on some sample boards, unreliable hardware.

```
kernel threads
date get
```

`kernel threads` shows every RTOS thread by name (heartbeat, housekeeping, CAN router, etc.) with its priority – lower number runs first when there's contention. `date get` reads the RTC. Note: on reworked sample boards the RTC backup cell is not charged in circuit, so time will not survive a power cycle.

### Known firmware issues – as of this writing

| Symptom | Cause / status |
|---|---|
| `ADS1X1X: unsupported resolution 16` | The driver wrapper hardcodes `.resolution = 16`; Zephyr's `adc_ads1x1x` driver expects 15 for single-ended reads. **Local fix:** change to 15 in `sensors/ads1115.c`. May already be merged – check first. |
| `ADS1X1X: unsupported channel id '1'` | With the above fixed, only AIN0 is currently usable – Zephyr's driver models this chip as single-channel; AIN0–3 selection needs a code change (`input_positive` + `CONFIG_ADC_CONFIGURABLE_INPUTS`). Not yet fixed as of this writing. |
| `ADS1X1X[0x48]: error writing/reading register 0x1 (-5)` | I2C transaction failure – likely the chip itself. The manual ADS1115 rework on v2r3.1 sample boards has proven inconsistent; some boards' chips don't respond at all. Run `i2c scan i2c@40005400` – you should see both `0x48` and `0x49`. If `0x48` is absent, treat the battery-voltage reading on that board as not available. |
| Boot log: `[CAN2] No more RX thread can be created` / `Redundant CAN open failed` | The redundant CAN interface currently fails to open at boot (`CONFIG_CSP_CAN_RX_THREAD_NUM` limit), so CAN failover is disabled. Only CAN 1 is usable at this time. |
| Node shows CSP address `4` for the EPS | A renumbering is in progress that will make the EPS address `1` (system power & safety authority). Check `shared/include/bac/node_ids.h` for the current values – this document may be ahead of or behind whatever's merged. |

---

## 8. CAN over bacBus

**Status: bring-up in progress.** The steps below are the current best-known procedure; end-to-end CAN over a bacBus interconnect has not yet been fully validated as of this writing. Treat this section as a starting point, not a guaranteed recipe, and see the troubleshooting table – it's built directly from real debugging, not hypothetical.

**Wiring:** EPS on a bacBus connector; CAN adapter on the broken-out CAN 1 pins (CANH, CANL, **and a ground reference to the system** – don't skip this). 120 Ω termination at both ends of the bus.

**Bringing up the host interface** – confirm your adapter's firmware type first. If it enumerates directly as `can0` (candleLight/gs_usb):

```sh
sudo ip link set can0 type can bitrate 500000
sudo ip link set up can0
```

If it shows up as a serial device instead (slcan firmware – check with `ls -l /dev/serial/by-id/`, and confirm in `dmesg` after plugging in):

```sh
sudo slcand -o -c -s6 /dev/serial/by-id/<your-adapter-device> can0
sudo ip link set up can0
```

Run these as **two separate commands** – don't paste them together, a swallowed line break will leave the interface down with no error.

**Verify before going further:**

```sh
ip -details link show can0
```

You want `state ERROR-ACTIVE`, `bitrate 500000`, and no `LISTEN-ONLY` flag. Bring this interface up **before** powering the EPS – a lone node with nobody to acknowledge its frames will walk itself toward `BUS_OFF`, and it cannot currently recover from that on its own (see the CAN2/failover issue above – there is no automatic fallback). If that happens, fix the host side first, then power-cycle the EPS.

**Watch:**

```sh
candump -td can0
```

Expect the 64-byte housekeeping packet arriving as roughly nine CFP fragments in a burst, plus heartbeat frames every 500 ms.

### Troubleshooting – reading the EPS's own error counters

The firmware logs its CAN state to the console, and the two counters tell you which half of the link is broken:

```
CAN state degraded/BUS_OFF (tx_err=X rx_err=Y)
```

| Pattern | Meaning |
|---|---|
| `rx_err` climbing, `tx_err` low/zero | The EPS is receiving something it can't decode cleanly – check **CANH/CANL polarity** first, this is the single most common cause. |
| `tx_err` climbing, `rx_err` zero | The EPS is transmitting cleanly but getting no acknowledgment – check that your host interface is actually up and not in listen-only mode, and check termination. |
| Both high | General bus fault – termination, ground reference, or a broken physical connection. |

Also check, in rough order of likelihood:
1. `can0` still up (`ip -details link show can0` – it can silently drop if the adapter is unplugged/re-enumerated)
2. CANH/CANL not swapped
3. ~60 Ω across CANH–CANL, measured with everything powered off
4. Ground reference actually connected
5. You're on the CAN 1 pins, not CAN 2 (which the EPS never opens – see known issues)
6. Continuity through the physical bacBus interconnect itself, at both ends

A quick way to confirm your adapter and host stack are fine in isolation, independent of the EPS: `cansend can0 123#DEADBEEF` in one terminal while `candump` runs in another – if you see your own frame echoed, the problem is downstream of the adapter.

---

## 9. Ground segment – native F Prime

This runs the same F Prime application that will run on the CM5, built for a plain x86 desktop instead – no CM5 required.

**9.1 Fetch the F Prime framework** (a git submodule, not a West module – `west update` does not populate this):

```sh
cd ~/bac/bac-software
git submodule update --init --recursive
```

**9.2 Enable the native CSP/CAN option.** This build option (`BAC_ENABLE_NATIVE_LIBCSP`) may or may not be merged to `main` yet – check `large-node/fprime/BacSbc/Components/CspInterface/CMakeLists.txt` for it. If it's not there, both `if(CMAKE_SYSTEM_PROCESSOR STREQUAL "aarch64")` gates in that file need `OR BAC_ENABLE_NATIVE_LIBCSP` added.

**9.3 Set up the F Prime Python environment.** The launch script expects a venv at this exact path and name:

```sh
cd large-node/fprime
uv venv fprime-venv
source fprime-venv/bin/activate
uv pip install -r lib/fprime/requirements.txt
```

**9.4 Build:**

```sh
cd BacSbc
fprime-util generate -DBAC_ENABLE_NATIVE_LIBCSP=ON
fprime-util build
```

**9.5 Launch – two processes.** Nothing starts the flight-software binary for you on a desktop (systemd does this on the real CM5), so run both by hand.

Terminal 1 – the ground station, pointed at the native build's dictionary:

```sh
cd ~/bac/bac-software/large-node/fprime && source fprime-venv/bin/activate && cd BacSbc
fprime-gds --dictionary ../build-artifacts/Linux/BacSbc/dict/BacSbcTopologyDictionary.json
```

Terminal 2 – the flight software itself:

```sh
cd ~/bac/bac-software/large-node/fprime
./build-artifacts/Linux/BacSbc/bin/BacSbc -a 127.0.0.1 -p 50000
```

Neither needs `sudo`.

**9.6 Confirm it's real, not a decoy.** Watch the flight-software terminal's startup output:

- ✅ Real build: `INIT CAN: device: [can0], bitrate: 500000, promisc: 1`
- ❌ Stub build (no CAN, no traffic, but reports itself as connected regardless): `CspInterface: libcsp not available - stub mode`

If you see the stub line, `BAC_ENABLE_NATIVE_LIBCSP` didn't take – rebuild with it explicitly set.

**Expected harmless noise on a desktop** (all CM5-specific hardware that isn't present):
- `HkCollector ... SENSOR_READ_FAIL ... INA260 / BNO086`
- `CamCapture ... capture failed ... cameras not initialized`
- A one-time note about insufficient permissions for realtime task priority (cosmetic; `sudo setcap 'cap_sys_nice=eip' <binary>` silences it if it bothers you)
- `ReceiveTask failed to open port` before the GDS side is up – start order matters: `can0` → EPS power → GDS → flight software.

Open `http://localhost:5000`. With the EPS on the bus, expect its heartbeat and housekeeping to appear as telemetry.

---

## 10. Reference

**CSP address ranges** (proposed scheme, may still be landing – check `shared/include/bac/node_ids.h`):

| Range | Class |
|---|---|
| 0–7 | System (1 = power & safety authority / EPS) |
| 8–15 | Small nodes |
| 16–23 | Medium nodes |
| 24–31 | Large nodes |
| 40–43 / 44–47 | Ground segment / bench & test rigs |
| 16383 | Broadcast |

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

**EPS sensor map:**

| Bus | Address | Device |
|---|---|---|
| I2C1 (`i2c@40005400`) | 0x48 | ADS1115 (battery divider) |
| I2C1 (`i2c@40005400`) | 0x49 | TMP1075 (board temperature) |
| I2C2 (`i2c@40005800`) | 0x40 | INA219 – 3V3 rail |
| I2C2 (`i2c@40005800`) | 0x42 | INA219 – charger |
| I2C2 (`i2c@40005800`) | 0x45 | INA219 – 5V rail |

---

## 11. Getting help

Join `#flight-software` on the Discord, and check the project board on Codeberg for what's currently in progress. If you hit something not covered here, it's genuinely useful to report – several of the known issues above were only found by someone actually trying this end to end.
