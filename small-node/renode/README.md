# Renode – MCU Simulation

Renode platform, scripts, and automated tests for simulating the BAC CubeSat
MCU nodes (STM32F405) without physical hardware.

## Status

**Functional** – Zephyr boots correctly in Renode and the repository-local
`BacStmCan` compatibility wrapper supports bxCAN initialization and receive
callback dispatch without patching firmware binaries.

| Milestone | Status |
|-----------|--------|
| Zephyr boots in Renode | Done |
| bxCAN initialization handshake | Done (`BacStmCan`) |
| CAN filter callback dispatch | Done (`BacStmCan`) |
| Robot Framework test harness | Done (keywords, testerId pattern) |
| Headless dual-node simulation | Done (dual-node-headless.resc) |
| CAN RX interrupt delivery | Done |
| T1 Raw CAN TX/RX | Passing |
| T2–T5 CSP/CAN tests | Passing |

## Documentation

| Document | ID | Description |
|----------|----|-------------|
| [PoC Test Procedure](../docs/BAC-FSW-TP-001.md) | BAC-FSW-TP-001 | Test definitions (T1–T5) that the Robot Framework tests validate |
| [Radio Node Guide](../docs/BAC-FSW-SUM-002.md#71-lr2021-driver-smoke-test) | BAC-FSW-SUM-002 | Build/run the LR2021 driver smoke test with SPI/GPIO model, packet logs and fault checks |

## Quick Start

### Prerequisites

- Renode 1.16.1 (validated version; `renode` and `renode-test` on `PATH`)
- Zephyr SDK 0.17.x, west
- Python dependencies from Renode's `tests/requirements.txt`

### Build Firmware

```bash
# From bac-software/ root; builds the ten T1-T5 role images, the EPS and the bxCAN test.
small-node/renode/tools/build-renode-images.sh
```

### Interactive Simulation (Headless, 3 Terminals)

```bash
# Terminal 1 – Renode (stays running with interactive monitor)
cd small-node
~/.local/renode/renode --console --disable-xwt --plain \
    renode/scripts/dual-node-headless.resc
# Type 'start' in the Renode monitor

# Terminal 2 – MCU-1 UART (server, Node A)
nc localhost 3457

# Terminal 3 – MCU-2 UART (client, Node B)
nc localhost 3458
```

The simulation takes ~3–4 minutes wall time for 16 virtual seconds.

### GUI Simulation

```bash
cd small-node
renode renode/scripts/dual-node.resc
# (monitor) start
```

### EPS Main Board Bring-Up

```bash
# From bac-software/ root, build the EPS node app
west build -b eps_stm32f405 small-node/app \
    -d small-node/app/build_eps_node \
    -- -DOVERLAY_CONFIG=eps_node.conf -DPython3_EXECUTABLE=$(which python3.11)

# Launch the EPS single-node simulation (uart4 = J803 debug console)
cd small-node
renode renode/scripts/single-node-eps.resc
# (monitor) start
```

This script does not model the off-board sensors (TMP1075, INA219 x3,
ADS1115), so the housekeeping fields they fill are 0 and `sensor_stale` is
0x1F. The TMP1075, the three INA219 and the ADS1115 send one FDIR alert
each. CSP and CAN1 init still run; the
rail-health monitor reads the PGOOD inputs at their Renode default
level (low), which exercises the PGOOD-loss FDIR path once on first
poll and then leaves `EPS_OK` low / LED in `SAFE` (fast blink). For a
nominal trace the PGOOD pins can be forced high in the Renode monitor
with `sysbus.gpioPortC OnGPIO 1 true; sysbus.gpioPortC OnGPIO 2 true`
before `start`.

### EPS with Modelled Sensors

`scripts/eps-sensors.resc` adds `BacIna219`, `BacAds1115` and `BacTmp1075` at
the I2C addresses of `eps_stm32f405.dts` (EPS v2r4, 20 mOhm shunts), starts
with both PGOOD inputs high and bridges CAN1 to a host vcan. Inputs are set
from the monitor, for example `sysbus.i2c2.inaChg Current 0.35` or
`sysbus.i2c1.tmp1075 Temperature 25.0`. The battery is the ADS1115 `AIN1`
voltage behind the BAT_VSNS divider.

`tools/eps_sensors.py verify` runs the image through 34 virtual seconds of
nominal readings, a battery ramp through 7.20 V, a 3V3 overvoltage, a 5V
undervoltage, 75 °C and a 5V PGOOD loss. It checks the housekeeping values,
the power alerts, the FDIR alert, SAFE and the 5V cut on CAN. It creates
vcan0, so it runs in the e2e image:

```bash
# From bac-software/ root, after building the EPS image as above
docker run --rm --cap-add NET_ADMIN -v "$PWD":/work -w /work bac-e2e:local \
    python3 small-node/renode/tools/eps_sensors.py verify --out build/eps-sensors
```

With `--skew 0.05` the nominal battery input is 50 mV off, and the run must
fail. Validated with Renode 1.16.1.

### Radio-Node Foundation with SocketCAN

`scripts/radio-socketcan.resc` connects one radio-node firmware instance to
native F Prime over virtual CAN, with UART on TCP port 3461. See the
[radio-node guide](../docs/BAC-FSW-SUM-002.md#7-renode-to-native-f-prime-over-can)
for build and launch commands. This models CAN/CSP integration, not LoRa RF.

### Automated Tests

```bash
cd small-node
renode-test renode/tests/t1_can_raw.robot
renode-test renode/tests/t2_csp_ping.robot
renode-test renode/tests/t3_heartbeat.robot
renode-test renode/tests/t4_fragmented.robot
renode-test renode/tests/t5_bus_error.robot
renode-test renode/tests/eps_dual_can_init.robot
renode-test renode/tests/eps_silent_bus.robot
renode-test renode/tests/bxcan_completions.robot

# Or run all suites in one Renode test process.
renode-test renode/tests/t[1-5]*.robot renode/tests/eps_dual_can_init.robot \
    renode/tests/eps_silent_bus.robot renode/tests/bxcan_completions.robot
```

## Directory Layout

```
renode/
├── README.md
├── peripherals/
│   ├── BacStmCan.cs                   Repository-local STMCAN compatibility wrapper
│   ├── BacIna219.cs                   TI INA219 for the ti,ina219 driver
│   ├── BacAds1115.cs                  TI ADS1115 for the ti,ads1115 driver
│   └── BacTmp1075.cs                  TI TMP1075 for the ti,tmp112 driver
├── platforms/
│   ├── micromod_stm32f405.repl       Extends stm32f4.repl (CCM RAM, Cortex-M4F, 168 MHz)
│   ├── eps_stm32f405.repl            Extends stm32f4.repl (CCM RAM, Cortex-M4F, 72 MHz)
│   ├── bac_stmcan.repl               Replaces CAN1 with BacStmCan
│   └── bac_eps_sensors.repl          EPS sensors at their devicetree addresses
├── scripts/
│   ├── single-node.resc              1 MCU (MicroMod) – debug and unit testing
│   ├── single-node-eps.resc          1 MCU (EPS Main Board v2r3) – EPS node app
│   ├── dual-node.resc                2 MCUs via virtual CAN bus (GUI mode)
│   ├── dual-node-headless.resc       2 MCUs headless – UART via TCP sockets
│   ├── dual-node-socketcan.resc      2 MCUs + SocketCAN bridge to host
│   ├── eps-sensors.resc              EPS with modelled sensors + SocketCAN bridge to host
│   └── radio-socketcan.resc          Radio foundation + SocketCAN (see ../docs/BAC-FSW-SUM-002.md)
├── tests/
│   ├── t1_can_raw.robot              T1: Raw CAN TX/RX (100 frames)
│   ├── t2_csp_ping.robot             T2: CSP Ping (10 exchanges)
│   ├── t3_heartbeat.robot            T3: Heartbeat 2 Hz
│   ├── t4_fragmented.robot           T4: Fragmented HK 64B
│   └── t5_bus_error.robot            T5: Bus Error Recovery
└── tools/
    ├── eps_sensors.py                EPS with modelled sensors, checked on CAN
    ├── eps-sensors-test.py           eps_sensors.py against the devicetree and msg_defs.h
    └── setup-vcan.sh                 Create vcan0 interface on host Linux
```

## Simulation Modes

| Script | Nodes | CAN | UART | Use case |
|--------|-------|-----|------|----------|
| `single-node.resc` | 1 (MicroMod, 168 MHz) | No | GUI (usart1) | Debug, unit tests, GDB attach |
| `single-node-eps.resc` | 1 (EPS, 72 MHz) | No (libcsp+can1 init still runs) | GUI (uart4 J803) | EPS node app boot, sensor bring-up |
| `eps-sensors.resc` | 1 (EPS, 72 MHz) | CANHub + vcan0 | None | EPS with modelled sensors, `tools/eps_sensors.py` |
| `dual-node.resc` | 2 (MicroMod) | CANHub | GUI (showAnalyzer) | PoC tests T1–T5 with GUI |
| `dual-node-headless.resc` | 2 (MicroMod) | CANHub | TCP sockets (3457/3458) | Headless CI/WSL testing |
| `dual-node-socketcan.resc` | 2 (MicroMod) | CANHub + vcan0 | GUI | SBC integration, Wireshark |

### Headless Mode

The headless script uses `--console --disable-xwt --plain` to run Renode
without a GUI.  UART output is available via TCP sockets (`nc localhost 3457`
for MCU-1, `nc localhost 3458` for MCU-2).  CAN debug logs appear in the Renode
console (Terminal 1).

Diagnostic macros are available in the Renode monitor:

| Macro | Description |
|-------|-------------|
| `candiag` | Pause and dump CAN registers (IER, FA1R, RF0R, filter banks) |

## Platforms

Two platform descriptions live in `platforms/`, both extending Renode's
official `stm32f4.repl` with STM32F405-specific overrides. They differ
only on the systick frequency, which mirrors the per-board DTS clock
configuration.

### `micromod_stm32f405.repl` (and Shared with `stm32f405_core`)

Dev-kit class boards used during the PoC validation (T1–T5). Same
silicon (F405RGT6), 168 MHz SYSCLK.

| Override | Value | Notes |
|----------|-------|-------|
| CPU | `cortex-m4f` | F405 has hardware FPU |
| Systick | 168 MHz | Default stm32f4.repl uses 72 MHz |
| Flash | 1 MB | F405 has 1 MB (default is 2 MB) |
| SRAM | 128 KB | F405 has 128 KB (default is 256 KB) |
| CCM RAM | 64 KB @ 0x10000000 | Not in default stm32f4.repl |

### `eps_stm32f405.repl`

EPS Main Board v2r3 production target. Same silicon family (F405RGT7
vs RGT6, functionally compatible). The platform definition matches
the dev-kit overrides except for the systick frequency, which follows
the EPS DTS clock config (HSE 20 MHz → PLL → 72 MHz SYSCLK, traded for
lower dynamic power and reduced thermal load on the EPS board).

| Override | Value | Notes |
|----------|-------|-------|
| CPU | `cortex-m4f` | F405 has hardware FPU |
| Systick | 72 MHz | EPS DTS clock target (div-m=10, mul-n=72, div-p=2) |
| Flash | 1 MB | F405 has 1 MB |
| SRAM | 128 KB | F405 has 128 KB |
| CCM RAM | 64 KB @ 0x10000000 | Not in default stm32f4.repl |

External devices on the EPS board (TMP1075, INA219 x3, ADS1115,
TCAN334G x2, TPS3813K33 watchdog, TPS1HB08 load switch) are not
modelled in the .repl – they are off-chip peripherals reached through
the STM32 I2C / CAN / GPIO controllers that the upstream stm32f4.repl
already provides. The simulation boots fine; sensor reads fail and
`sensor_stale` marks all five sensors. `bac_eps_sensors.repl`
adds models of the TMP1075, the three INA219 and the ADS1115 on top of it.

### Peripherals Inherited from `stm32f4.repl`

CAN1, CAN2, USART1-3, UART4-5, SPI1-3, I2C1-3, DMA1-2, GPIO A-F, RTC,
RCC, IWDG, RNG, EXTI, timers.

## Automated Tests

| Test | Description | Timeout |
|------|-------------|---------|
| `t1_can_raw.robot` | Raw CAN TX/RX – 100 frames between 2 nodes | 120 s |
| `t2_csp_ping.robot` | CSP ping – 10 request/reply exchanges | 120 s |
| `t3_heartbeat.robot` | Heartbeat 2 Hz – validates 20+ exchanges | 300 s |
| `t4_fragmented.robot` | Fragmented HK – 64-byte CSP packets over CAN | 600 s |
| `t5_bus_error.robot` | Bus error recovery – CAN error state monitoring | 300 s |
| `eps_dual_can_init.robot` | EPS image opens both CAN interfaces | 60 s |
| `eps_silent_bus.robot` | EPS alone on a bus that acknowledges nothing, its sends give up after the frame timeout and resume once the bus acknowledges (`BacStmCan` `Acknowledge false`) | 120 s |
| `bxcan_completions.robot` | Three frames complete while the interrupt of the first one runs, and each send gets its callback, which needs the bxCAN patch of `zephyr/patches.yml` | 120 s |

The timeout is the `Test Timeout` each suite sets. T4 is the slow one: the
5 µs global quantum lets the receiving CPU drain the three-entry bxCAN FIFO
during each nine-frame CSP/CFP response, and a shared Linux host took up to
348 s for its five exchanges.

Tests use Robot Framework and the `renode-test` runner. Each test creates two
machines with `BacStmCan`, connects them through a CANHub, and validates UART
output from unmodified Zephyr firmware.

### Robot Framework Notes

- **Version**: the suite is validated with Renode 1.16.1 and the Python
  dependencies shipped in its `tests/requirements.txt`.
- **Keywords**: Test files define a `Setup Simulation` keyword for machine
  creation; the suite-level `Setup` comes from `renode-keywords.robot` (injected
  by `renode-test`) and starts the Renode remote server.
- **Terminal Tester**: Use `testerId=` (not `machine=`) with `Wait For Line On
  Uart`.  The tester ID is captured from `Create Terminal Tester`:
  ```robot
  ${mcu1_uart}=  Create Terminal Tester  sysbus.usart1  machine=mcu1  timeout=180
  Set Suite Variable  ${MCU1}  ${mcu1_uart}
  Wait For Line On Uart  T1 PASS  testerId=${MCU1}
  ```

## Renode bxCAN Compatibility Wrapper

The simulation loads `peripherals/BacStmCan.cs` and replaces the CAN1 and CAN2
instances from Renode's STM32F4 platform with `platforms/bac_stmcan.repl`.
CAN2 keeps CAN1 as its shared filter-bank master, matching the upstream
platform. This keeps the workaround entirely in the simulation and runs the
same ELF that is flashed to hardware.

The wrapper addresses two STMCAN/Zephyr integration differences:

1. STM32 bxCAN resets with `MCR.SLEEP` set. Zephyr requests initialization
   before clearing sleep, while Renode 1.16.1 only acknowledges `MCR.INRQ` when
   sleep is already clear. The wrapper clears `MCR.SLEEP` on that write before
   delegating to STMCAN.
2. STMCAN generates `RDTR` before filter evaluation assigns
   `FilterMatchIndex`. Zephyr uses the RDTR filter-match index to locate the RX
   callback. The wrapper regenerates RDTR after a successful filter match.

No firmware function addresses, forced CAN register values, or test-specific
binary patches are required.

T4 uses a 5 microsecond global quantum because Renode completes CAN
transmission without modeling physical wire time. The tighter scheduling lets
the receiving CPU drain the three-entry modeled bxCAN FIFO during each
nine-frame CSP/CFP response; this is why T4 takes longer in wall-clock time.

Related upstream model discussions include
[renode/renode#643](https://github.com/renode/renode/issues/643) and
[renode/renode#660](https://github.com/renode/renode/issues/660). The local
wrapper can be removed once upstream STMCAN handles both compatibility cases.

## Limitations

- Not cycle-accurate – functional emulation only
- CAN error injection (BUS_OFF) depends on STMCAN model completeness
- Virtual time != wall clock – ~10-15x slower (16 s virtual ≈ 200 s wall)
- SocketCAN bridge requires Linux `vcan` kernel module (not available in stock WSL2)
- picolibc module required (`CONFIG_PICOLIBC_USE_MODULE=y`) due to SDK 0.17.0 missing `struct itimerspec`
- WSL2 NTFS (drvfs) file stability – files on `/mnt/` may occasionally disappear; prefer native Linux filesystem for scripts
