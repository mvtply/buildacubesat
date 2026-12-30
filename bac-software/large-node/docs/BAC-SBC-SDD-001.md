# BAC-SBC-SDD-001 – SBC Software Design Description

**Document ID:** BAC-SBC-SDD-001
**Version:** 0.10.13 (Draft)
**Date:** 2026-11-21
**Status:** Draft – aarch64 Yocto image, networking, GDS and RAUC A/B OTA validated on CM5 hardware
**License:** CC BY-SA 4.0

---

## Table of Contents

1. [Purpose](#1-purpose)
2. [Hardware Context](#2-hardware-context)
3. [Software Stack](#3-software-stack)
4. [F Prime Component Descriptions](#4-f-prime-component-descriptions)
5. [Component Base ID Allocation](#5-component-base-id-allocation)
6. [Topology Connections](#6-topology-connections)
7. [Data Flow](#7-data-flow)
8. [Shared Headers](#8-shared-headers)
9. [Ground Interface](#9-ground-interface)
10. [Platform, Boot and OTA (meta-bac)](#10-platform-boot-and-ota-meta-bac)
11. [Open Items](#11-open-items)
- [Appendix A – Revision History](#appendix-a--revision-history)

---

## 1. Purpose

This document describes the software architecture of the Single Board Computer
(SBC) subsystem of the BAC CubeSat. The SBC runs NASA F Prime (v4.x) on a minimal
Yocto Linux image on the Raspberry Pi CM5 carrier board.

## 2. Hardware Context

### 2.1 CM5 Carrier Board (v1r1)

| Component | Part | Interface | I2C Address |
|-----------|------|-----------|-------------|
| Processor | Raspberry Pi CM5 (BCM2712, Cortex-A76 × 4, 2.4 GHz) | – | – |
| CAN controller | MCP251863T-H/SS | SPI0, GPIO25 (INT) | – |
| IMU | BNO086 | I2C bus 1 | 0x4A |
| Current monitor (5V_MAIN) | INA260 | I2C bus 1 | 0x40 |
| Current monitor (3V3_BKP) | INA260 | I2C bus 1 | 0x41 |
| Camera 0 | CSI (payload) | MIPI CSI-2 | – |
| Camera 1 | CSI (star tracker) | MIPI CSI-2 | – |
| Storage | eMMC / SD | – | – |

> **Note:** The CM5 carrier board v1r1 has a single bacBus connector (Xp side)
> and a single MCP251863 CAN controller (CAN_1 only). CAN_2 failover is not
> available on this hardware revision.

#### CM5 Carrier Board v2

The v2 carrier (v2r1 sample run, v2r2 first public release; bac-hardware
`sbc/cm5-carrier-board`) has two MCP251863, one per bacBus CAN line, no current
sensor (bac-hardware #44), the BNO086 and a FRAM on SPI1, and a TCAL9538 for
the bacBus control lines.

| Component | Part | Interface | Linux device |
|-----------|------|-----------|--------------|
| CAN_1 controller | MCP251863 U1002, 40 MHz TCXO | SPI0 CE0, INT GPIO25, STBY GPIO27 | `bac-can1` |
| CAN_2 controller | MCP251863 U1003, 20 MHz crystal | SPI0 CE1, INT GPIO26, STBY GPIO13 | `bac-can2` |
| IMU | BNO086 U601 | SPI1 CE0 (mode 3), H_INTN GPIO12, NRST GPIO16, WAKE GPIO24 | `/dev/spidev1.0` |
| FRAM | CY15B102Q U603, 2 Mbit | SPI1 CE1 | `/dev/spidev1.1` |
| I/O expander | TCAL9538 U901 | I2C_1 0x70, ~INT GPIO15, ~RESET GPIO6 | gpiochip (`pca9538`) |
| PoL telemetry | FS1603 U703 | I2C_1 0x08 | `/dev/i2c-1` |
| Watchdog | TPS3813 U203, about 20 s window (11.3 s to 31.4 s worst case), on the always-on 3V3_WD | WDI from Fan_PWM (GPIO45); resets the CM5 through PMIC_Enable only with WDT ARM (SW201, off from the factory) on and RUN/FLASH (SW103) in RUN | `gpio-wdt` on GPIO45, `/dev/watchdog-u203` |
| SYNC_PULSE | bacBus | GPIO14 | GPIO14 |
| M.2 UART | – | UART2, GPIO4/5 | `uart2-pi5` |

The kernel names the two MCP251863 `canN` in probe order, which put CE1 first on a
v2r1 sample, so two `.link` files of `bac-net` name them by chip select: `bac-can1`
on CE0 and `bac-can2` on CE1, names outside the kernel's `canN`, which a rename could
collide with.

The TCAL9538 carries A_EPS_OK (P0), SAFE_MODE (P1), A_3V3_BKP_EN (P2), HDRM_EN
(P3), RF_EN (P4), PMUX1_ST and PMUX2_ST (P5 and P6) and M.2_PWR_OK (P7), all
inputs: the EPS alone drives the bacBus control lines, SAFE_MODE among them,
and the carrier reads them (carrier README §6.3, #209); an OBC that is not the
EPS asks the EPS for safe mode. So the image leaves the eight ports as the expander
starts, inputs, named after the schematic by the `bac-tcal9538` overlay (`gpio-line-names`,
no interrupt, since a 1 Hz read is enough). With the pull-ups of v2r2 (R908 and R909, on the
CM5's +3V3), PMUX1_ST reads 1 on USB power and 0 on the bus, and PMUX2_ST reads 1 with the M.2
rail from the PoL and also with no M.2 rail, so it reads together with M.2_PWR_OK; on v2r1 the
two float. Only a stack without an EPS would make P2 to P4 outputs, with
the pull-downs v2r2 has footprints for (R905 to R907, DNP) holding the lines low
until it does. GPIO14 and GPIO15 cannot be UART0 on this carrier, so the
image turns uart0 off and puts the kernel console on the system UART
(`ttyAMA10`); GPIO45 drives the watchdog from software, so the fan driver is
off. The v2r1 samples lack what v2r2 adds (the pull-down footprints on
A_3V3_BKP_EN, HDRM_EN and RF_EN, the 10k STBY bias, the corrected PCIe lane
polarity, among others; see the carrier's revision history).

### 2.2 bacBus v4r2 Interconnect

The bacBus is a custom M.2 Key-M interconnect standard used for all
board-to-board communication in the BAC CubeSat stack. The current revision is
v4r2 (released 2026-04-21), which keeps the v4r1 architecture below and swaps
the CAN H and L pin assignment for PCB layout reasons:

**Inter-node communication – CAN only:**

| Signal | Pins | Type | Description |
|--------|------|------|-------------|
| CAN_1_L / CAN_1_H | 1, 2 | Differential | Primary CAN bus (500 kbps) |
| CAN_2_L / CAN_2_H | 5, 6 | Differential | Redundant CAN bus (automatic failover) |

> **Pin order changed in v4r2.** The low line comes first: pin 1 is CAN_1_L
> and pin 2 is CAN_1_H, pin 5 is CAN_2_L and pin 6 is CAN_2_H. A harness or
> breakout built against the v4r1 order has H and L swapped, which presents as
> a transmitter that never receives an acknowledgement while the analyzer sees
> no traffic at all.

> **Important:** bacBus v4r1 removed I2C and SPI from the interconnect.
> All inter-node communication uses CAN exclusively. I2C on the CM5 is
> local only (devices on the carrier board itself).

**System control signals (active low unless noted):**

| Signal | Pin | Direction | Description |
|--------|-----|-----------|-------------|
| EPS_OK | 9 | EPS → all | High when main rails stable. Low = a main rail is not good, which is not always a shutdown: when the 3.3 V rail fails, a CM5 that is the OBC stays on (BAC-FSW-SDD-001 §3.5) |
| SYNC_PULSE | 10 | OBC → all | System-wide timing reference (rising edge, 0.1–1 Hz) |
| SAFE_MODE | 11 | EPS → all | High = enter safe mode, shut down non-essential functions. The EPS drives PC5 low at boot, and nothing raises it yet |
| 3V3_BKP_EN | 12 | OBC → all | Indicates main rails unavailable, use BKP power |
| HDRM_EN | 13 | EPS → all | High = hold-down release armed (HDRM_EN arms the release path and does not fire it); the EPS holds it low for `CONFIG_ROCI_HDRM_INHIBIT_S` of uptime (30 min by default), and the OBC can force it low by command, which only holds the release back |
| RF_EN | 14 | EPS → all | High = enable RF comms; the EPS holds it low for 45 min of uptime, and the OBC can force it low by command, which only holds the release back: a radio node that has latched its enable keeps it |
| A_PAYLOAD_EN | 15 | EPS → bus A | High = enable payload power on bus A. On the v2r2 carrier it switches the 5 V of the CM5. The EPS drives PD2 high at boot for CM5-as-OBC (default) or low for CM5-as-payload |

**Power rails:**

| Rail | Pins | Current (per bus) | Description |
|------|------|-------------------|-------------|
| 3V3_MAIN | 24–29 | 3A (6 × 0.5A) | Regulated 3.3V (enabled after EPS boot) |
| 3V3_BKP | 35 | 0.5A | Always-on backup 3.3V (EPS bootstrap) |
| VBAT | 38–41 | 2A (4 × 0.5A) | Raw battery voltage (power delivery) |
| 5V_MAIN | 64–67 | 2A (4 × 0.5A) | Regulated 5V (enabled after EPS boot) |

**Safety signals:** RBF (pin 44), DEPLOY_SW_1 (pin 45), DEPLOY_SW_2 (pin 46).

### 2.3 Hardware Limitations (CM5 Carrier v1r1)

| Limitation | Impact | Resolution |
|------------|--------|------------|
| Single CAN controller (CAN_1 only) | No CAN_2 failover | Hardware limitation – single MCP251863 |
| Single bacBus connector (Xp only) | Cannot use bacBus B | Hardware limitation |
| BNO086 IMU not functional | No orientation telemetry | Suspected clock issue – TBD |
| CAN bus untested on carrier | CspBridge untested on target | Requires Yocto image + CM5 hardware |
| No GPIO connection to bacBus control signals | Cannot read EPS_OK, SYNC_PULSE, etc. | Hardware limitation – signals not routed to CM5 GPIO |

## 3. Software Stack

```
┌─────────────────────────────────────────────┐
│  BAC F' Components (CspBridge,              │
│  HkCollector, CamCapture)  [bac-fprime]     │
├─────────────────────────────────────────────┤
│  F Prime v4 Subtopologies                   │
│  (CdhCore, ComCcsds, FileHandling)          │
├─────────────────────────────────────────────┤
│  F Prime OS Layer (POSIX)                   │
├─────────────────────────────────────────────┤
│  systemd: bac-sbc.service, networkd         │
│  [bac-fprime] [bac-net]                      │
├─────────────────────────────────────────────┤
│  Yocto Linux 6.x (ARM64) [meta-bac]         │
│  SocketCAN │ libcamera │ I2C │ SPI │ WiFi   │
│  RAUC A/B OTA (firmware/tryboot, no U-Boot) │
├─────────────────────────────────────────────┤
│  Raspberry Pi firmware bootloader           │
├─────────────────────────────────────────────┤
│  BCM2712 Hardware (CM5)                      │
└─────────────────────────────────────────────┘
```

The OS image, its boot path and the A/B OTA mechanism are described in
[section 10](#10-platform-boot-and-ota-meta-bac).

## 4. F Prime Component Descriptions

Every active instance, BacSbc's and those of the F Prime subtopologies, asks for a 256 KiB stack:
glibc's thread minimum on aarch64 is 128 KiB, and F Prime clamps a stack at or below it to the
minimum with a warning at every start (`RociConfig` overrides the subtopologies' sizes).

On Linux F Prime starts each active instance with SCHED_RR at its priority, the higher first: the rate groups
at 43, 42 and 41; `cspBridge` and `cmdSeq` at 40; the CSP threads at 39 (`CspInterface::CSP_THREAD_PRIORITY`:
`CspRouter`, `CspInterfaceRx`, and libcsp's SocketCAN receive threads, which inherit it from the thread that
opens the interfaces); `hkCollector` at 38; `cmdDisp` at 35 and the GDS link's receive thread at 34; ComCcsds
at 30 and 29; the event, telemetry, file and data product threads between 24 and 21; the on-board
event log (`comLog`) at 18; and `camCapture` at 1, the bottom of the range.

### 4.1 CspBridge (Priority 40)

Encodes and decodes the BAC protocol for the MCU nodes. The CSP transport
(libcsp over SocketCAN) is `Roci::CspInterface`; the bridge only uses its ports.

- **RX path**: `Roci::CspInterface` delivers each packet on `cspRecv`; the bridge routes it by CSP port and decodes it
- **TX path**: `cspSend` (one way) and `cspTransact` (request and reply) on `Roci::CspInterface`
- **CAN 2**: `-r` (`BAC_CAN_IF2`, `bac-can2` on the v2 carrier) opens a second interface that receives from the
  start and carries no route: CAN 2 is up and receiving, routing only on failover. The STBY pin of its
  ATA6563 stays low, the transceiver's normal mode, while `bac-can2` is up, so CAN 2 takes part in the bus and
  acknowledges frames. A raw socket watches CAN 1 for bus-off error frames on the 1 Hz tick, and the
  first one moves the default route to CAN 2 for good (`BUS_OFF`, `FAILOVER`, `canRoute` 2), the one-way rule
  of the EPS; without CAN 2 the bus offs are only reported, and a `BAC_CAN_IF2` the hardware lacks gives
  `CAN2_ABSENT`, an activity event, in place of `TRANSPORT_ERROR`. The watch closes once the route has
  moved. The image restarts a bus-off controller after
  100 ms, so a lasting fault keeps raising them and a deployment restarted on a dead CAN 1 still fails over.
  A bus off takes the controller's own transmit errors, as from a short between CAN_H and CAN_L or a bus
  stuck dominant; an open or cut CAN 1, where no node acknowledges, only takes it to error passive, so
  neither the SBC nor the EPS fails over on it (BAC-FSW-SDD-001 §5.5). The CAN 2 counters go out in
  `CanLink2`
- **Packet routing**: switch on destination port – heartbeat (8), HK (11), FDIR (17), power alert (16) – per `csp_ports.h`
- **FDIR**: emits NODE_LOST when a tracked node sends no heartbeat for `HEARTBEAT_TIMEOUT_S`, NODE_RECOVERED on the next one
- **Stub mode**: builds without libcsp (native x86) run `Roci::CspInterface` in stub mode, which reports `TRANSPORT_STUB`
- **Alerts**: FDIR (port 17) and power (port 16) alerts become `MCU_FDIR_ALERT` and `MCU_POWER_ALERT`
  events with typed fields, counted on `fdirAlertCount` and `pwrAlertCount`. Values outside the wire
  enums are reported as protocol errors.
- **Heartbeats**: counted per node on `mcu1HbCount`, `mcu2HbCount` and `epsHbCount`.
- **FPP model**: commands (RESET_COUNTERS, SEND_MCU_CMD, SET_MCU_TIME, SEND_MCU_SYNC, READ_MCU_PARAM),
  telemetry (rxCount, txCount, errCount, lastRxNode, aliveNodes, mcu1Hk/mcu2Hk/epsHk, fdirAlertCount,
  pwrAlertCount, mcu1HbCount/mcu2HbCount/epsHbCount), events (PACKET_RX, PACKET_TX, ERROR, NODE_LOST,
  NODE_RECOVERED, MCU_FDIR_ALERT, MCU_POWER_ALERT, MCU_CMD_ACK, MCU_TIME_SENT, MCU_PARAM_VALUE and their
  failure counterparts), ports (schedIn, cspSend/cspTransact/cspRecv, pingIn/pingOut)

### 4.2 HkCollector (Priority 38)

Collects housekeeping telemetry from:
- The carrier's BNO086 (orientation), on SPI1 CE0. The v2 carrier has no power monitor of its own, so the
  INA260 reads of v1r1 are gone. The EPS measures the 3V3 and 5V rails, but its housekeeping carries only
  their enable and PGOOD bits and whether the INA219 of each rail gives a reading; a reading out of limits
  comes as `MCU_POWER_ALERT`
- The CM5's CPU temperature, from the kernel's thermal zone 0

Scheduled by the 1 Hz rate group. Publishes telemetry channels for downlink.

- **sensorStatus**: bit 2 the BNO086, bit 3 the CPU temperature; bits 0 and 1, the INA260s of v1r1, stay unused
- **CPU temperature**: each cycle reads `/sys/class/thermal/thermal_zone0/temp`, in millidegrees Celsius, and
  sends `cpuTemp` in tenths of a degree, rounded, the unit of `imuTemp`. The zone's `type` is read once it
  holds a line, and a zone 0 that is not `cpu-thermal` is never sent as the CPU, which catches a kernel that
  numbers its zones another way. `SENSOR_READ_FAIL` for `CPU` carries 1 when a file of the zone does not open
  or its `type` reads empty, 2 when `temp` holds no temperature that fits I16 in tenths, 3 when zone 0 is not
  `cpu-thermal`
- **BNO086** (SH-2 over SHTP on SPI): HkCollector talks to the part itself, with no kernel driver. `imuSpi`
  (`Drv.LinuxSpiDriver`, `/dev/spidev1.0`, mode 3, 1 MHz) carries the transfers; `imuInt`, `imuReset` and
  `imuWake` (`Drv.LinuxGpioDriver` on `gpiochip0`) are H_INTN (GPIO12), NRST (GPIO16) and PS0/WAKE (GPIO24).
  The first cycle holds WAKE high and releases NRST, which boots the part in SPI mode. Each cycle then reads
  what the part holds while H_INTN is low, a whole packet per transfer, and while the part streams with no
  rotation vector yet it polls H_INTN for up to 250 ms, past the 200 ms of the stream, so a report due
  between two ticks comes in the cycle. It sends the Set Feature that streams the rotation vector at 5 Hz
  after the WAKE handshake, and again after a reset complete from the part or three cycles in a row with no
  rotation vector, since each Set Feature restarts the stream. A silent BNO086 counts as failed after three
  cycles, the time it needs to leave reset and stream, and `SENSOR_READ_FAIL` carries the `Drv.SpiStatus` of
  the step that failed: `SPI_OPEN_ERR` with the device or a pin not open, `SPI_CONFIG_ERR` when H_INTN never
  answered WAKE, `SPI_OTHER_ERR` when no rotation vector came. `IMU_CYCLE`, a diagnostic, gives for each
  cycle with no rotation vector or other than one read, ten a minute at most, H_INTN at the tick, the reads
  and rotation vectors, and the channel and first report ID of each read; one read with two rotation
  vectors, which the part sends now and then, is a normal cycle
- **Threading**: `schedIn` is async, so the transfers run on HkCollector's own thread, one cycle at a time
  with `POLL_SENSORS`, and a tick the queue cannot take is dropped
- **FPP model**: commands (RESET, POLL_SENSORS), telemetry (imuQuat[W/X/Y/Z], imuTemp, sensorStatus, cpuTemp),
  events (SENSOR_READ_OK, SENSOR_READ_FAIL, IMU_CYCLE), ports (schedIn, imuSpi, imuInt, imuReset, imuWake,
  pingIn/pingOut)

### 4.3 CamCapture (Priority 1)

Captures still images from the dual CSI cameras. Triggered by ground command,
or by the 0.25 Hz rate group when automatic capture is enabled.

- **Capture**: runs `rpicam-still` as a child process from a fixed argument array, so libcamera, the ISP tuning files and the JPEG encoder stay out of the flight process; the child is killed after `CAPTURE_TIMEOUT_MS` (20 s)
- **Storage**: `/data/images` on the persistent partition, which RAUC updates do not replace; file name convention `cam<id>_<epoch>_<seq>.jpg`, and `latest.jpg` refreshed through a staging file and a rename after every success
- **Success check**: exit status 0 and a non-empty file; otherwise the file is removed and `CAPTURE_FAIL` is reported
- **Preview**: `bac-thumbnail` scales the same frame in the DCT domain into `<image>_thumb.jpg` and `latest_thumb.jpg`; a failed preview reports `THUMBNAIL_FAIL` and the capture still succeeds
- **Storage bounds**: below `STORAGE_RESERVE_KIB` (32 MiB) free the capture is refused with `STORAGE_LOW`; systemd-tmpfiles removes images older than 30 days
- **Automatic capture**: off after every reboot; `SET_AUTO_CAPTURE` sets the period in scheduler ticks, 0 disables it
- **Downlink**: on request through `Svc::FileDownlink` (`SendFile`, or `SendPartial` for a byte range), procedure in `ground/README.md`
- **Priority**: 1, the lowest of SCHED_RR, and `SCHED_RESET_ON_FORK` on its thread, so `rpicam-still` and `bac-thumbnail` run at SCHED_OTHER, below every flight software thread
- **FPP model**: commands (CAPTURE, SET_CAMERA, SET_AUTO_CAPTURE, RESET_COUNTERS), telemetry (captureCount, captureFailCount, lastCaptureTime, lastFileSize, lastThumbSize, autoCapturePeriod, storageFreeKiB), events (CAPTURE_START, CAPTURE_COMPLETE, CAPTURE_FAIL, THUMBNAIL_READY, THUMBNAIL_FAIL, AUTO_CAPTURE_SET, STORAGE_LOW), ports (schedIn, pingIn/pingOut)

### 4.4 Framework Components (via Subtopologies)

F Prime v4 provides reusable subtopologies that bundle related framework
components. The BacSbc deployment imports three subtopologies:

| Subtopology | Components Provided | Purpose |
|-------------|-------------------|---------|
| Svc.CdhCore | CommandDispatcher, CmdSequencer, EventManager, TlmSend, Health, ChronoTime, RateGroupDriver, RateGroups | Core C&DH services |
| Svc.ComCcsds | FrameAccumulator, TcDeframer, SpacePacketDeframer, FprimeRouter, SpacePacketFramer, TmFramer, ApidManager, ComQueue, ComAggregator, BufferManager, ComStub | CCSDS framing/deframing and routing for the ground link |
| Svc.FileHandling | FileDownlink, FileUplink, FileManager | On-board file operations |

Pattern specifiers auto-wire command, event, telemetry, time, and health
connections for all components (both subtopology-provided and custom).

Beside the subtopologies, `systemResources` (`Svc.SystemResources`) runs on the
1 Hz group. On Linux its `MEMORY_USED` is total less free memory
(`BacSbc_Os_Memory_Linux`, which F Prime's own implementation matches from
v4.3.0), so it includes the page cache: it climbs with file I/O, captures on
`/data` for example, while plenty of memory is still available. Ground
software should not set a limit on it.

### 4.5 SystemdNotify (passive)

Turns the watchdog strokes of `CdhCore.health` into `WATCHDOG=1` on the systemd
notification socket, so systemd restarts BacSbc when they stop. Health strokes
at the end of every `Run`, whatever the pings, on rate group 3 (every 4 s): the
strokes stop when that rate group stalls. A component that stops answering its
ping is caught by Health itself, whose `HLTH_PING_LATE` is a FATAL event that
the Linux FatalHandler of CdhCore ends with `SIGABRT`, and systemd restarts
BacSbc after that too (§10.4).

- **Socket**: `NOTIFY_SOCKET` from systemd, a path or, with a leading `@`, an abstract name, opened once by `configure()` from `configureTopology()`; unset outside systemd, where a stroke sends nothing
- **FPP model**: port `WdogStroke` (`Svc.WatchDog`), event `NOTIFY_FAILED` (warning low, the errno, throttled to one until a send works)

## 5. Component Base ID Allocation

| Base ID | Component | Type |
|---------|-----------|------|
| (subtopology-managed) | CdhCore instances | Framework |
| (subtopology-managed) | ComCcsds instances | Framework |
| (subtopology-managed) | FileHandling instances | Framework |
| 0x10005000 | CspBridge | BAC custom |
| 0x10006000 | HkCollector | BAC custom |
| 0x10007000 | CamCapture | BAC custom |
| 0x10016000 | CspInterface | Roci |
| 0x10017000 | SystemdNotify | BAC custom |

Framework component base IDs are managed internally by the subtopologies
and do not need explicit allocation. BAC custom component base IDs use
32-bit values as defined in `instances.fpp`.

## 6. Topology Connections

The radio transport design in BAC-SBC-TN-002 keeps CSP on bacBus and carries an
opaque F Prime/CCSDS stream over RF, rather than routing CSP packets over the air.
The optional radio-node forwarder uses allocated CSP port 19; the production SBC
transport component remains a follow-up and the E2E uses a test stream adapter.
In `csp_ports.h`, 19–25 are BAC platform-service ports (20 is reserved for node
status, #279), while 26–31 belong to missions/users and will not be allocated by
the platform. The v1 forwarding format remains provisional. Ground addresses
40–43 remain for tools speaking CSP on the ground, not for routing CSP over RF.

The deployment topology (`topology.fpp`) uses v4 subtopology imports and
pattern specifiers to define connections:

| Mechanism | Description |
|-----------|-------------|
| Pattern: command | Auto-wires command dispatch for all registered components |
| Pattern: event | Auto-wires event routing to EventManager |
| Pattern: telemetry | Auto-wires telemetry routing to TlmSend |
| Pattern: time | Auto-wires time source (ChronoTime) for all components |
| Pattern: health | Auto-wires health ping for all active components |
| Explicit: RateGroups | Connects rate group driver → rate groups → scheduled components |
| Explicit: Health | Connects health pings for BAC custom components (cspBridge, hkCollector, camCapture) |

Rate group schedule (`rateGroupDriver` divisors 1, 2 and 4 of the 1 Hz timer):
- **1 Hz** (rateGroup1): tlmSend, fileDownlink, systemResources, comQueue, the
  frame aggregator's timeout, hkCollector, cspBridge, cspInterface, fileManager
  and cmdDisp, whose run sends the command counters
- **0.5 Hz** (rateGroup2): cmdSeq
- **0.25 Hz** (rateGroup3): health, the comms and data product buffer managers,
  dpWriter, dpMgr and camCapture

## 7. Data Flow

```
                           bacBus v4r2 (CAN_1 primary, CAN_2 failover)
                                          │
MCU-1 ──CAN_1──┐                         │
MCU-2 ──CAN_1──┤── bacBus ──→ MCP251863 ──SPI──→ SocketCAN (bac-can1) ──→ libcsp ──→ CspBridge
EPS   ──CAN_1──┘  (CAN_2: bac-can2, no route)                                           │
                                                                             F Prime Component Graph
                                                                                         │
                                                   ┌──────────────┬──────────────┬───────┘
                                                   ▼              ▼              ▼
                                              HkCollector    CamCapture    ComCcsds ──→ fprime-gds
```

> **Note:** The CM5 carrier board v1r1 only supports CAN_1 via a single
> MCP251863. CAN_2 failover is not available on this hardware. The v2 carrier
> has both controllers, and the image brings up `bac-can1` and `bac-can2`;
> `CspInterface` keeps `bac-can2` up and receiving, with no route until the failover (§4.1).

## 8. Shared Headers

All CSP protocol definitions are in `shared/include/bac/`:

| Header | Contents |
|--------|----------|
| `node_ids.h` | CSP node addresses (EPS=1, MCU1=8, MCU2=9, SBC=24, GND=40) |
| `csp_ports.h` | CSP port assignments: application services 8–18; platform services 19–25 (radio stream=19, node status=20 reserved for #279); mission/user services 26–31, outside BAC platform allocation |
| `msg_defs.h` | Packed message structs (heartbeat 11B, full MCU HK 64B, FDIR 12B, time 10B, power alert 10B, telecommand 20B), enums |

## 9. Ground Interface

F Prime provides an integrated ground data system (fprime-gds) that
connects to the deployment via the ComCcsds subtopology components.

- **Uplink**: fprime-gds → FrameAccumulator → TcDeframer → SpacePacketDeframer → FprimeRouter → CommandDispatcher → target component
- **Downlink**: TlmSend/EventManager → ComQueue → SpacePacketFramer → TmFramer → ComStub → fprime-gds
- **Telemetry packets**: `CdhCore.tlmSend` is a `Svc.TlmPacketizer` (`BacSbc/RociConfig/CdhCoreTlmConfig.fpp`)
  with the packet set of `BacSbc/Top/BacSbcPackets.fppi`: twenty-two packets by subsystem. A packet goes out
  whole, with the time of its newest channel and a channel never written as 0. So each small node's
  housekeeping and its heartbeat count have packets apart (`EpsNode` and `EpsHeartbeat`, the same for MCU 1
  and 2), and a heartbeat never sends old or zeroed housekeeping under its own time; and the BNO086 has a
  packet of its own (`Imu`), the CPU temperature another (`CpuTemp`) and `sensorStatus` a third (`Sensors`,
  with the SPI byte count of `imuSpi`): a silent sensor writes none of its channels, so its packet never
  carries a zero. Nothing goes out before its first reading, and after its last one that reading goes out
  again every 10 cycles, under its own time. A unit test runs the packet set
  through the `TlmPacketizer` of the pinned F Prime (`BacSbc/Top/test/ut`). Every group starts as
  `ON_CHANGE_MIN_OR_EVERY_MAX` with
  minimum 0 and maximum 10: a packet goes out on the 1 Hz cycle after one of its channels is written, and
  again every 10 cycles while none is, so a ground that connects late has every channel within 10 s.
  `CONFIGURE_GROUP_RATES`, `ENABLE_GROUP` and `SET_LEVEL` change that per group, and `SEND_PKT` sends a packet
  at once. Group 1 is the housekeeping, group 2 the versions, the packetizer's own configuration and the cores
  past the fourth, which a CM5 never writes, so that packet never goes out there. FPP refuses a channel that
  is in no packet and not omitted: a new channel goes into a packet, or into the omit list with the library
  and custom versions, which BacSbc does not declare. `imuTemp` is omitted too: HkCollector never writes it
  (#86), and in the `Imu` packet the ground would log its initial 0 as a temperature.
- **File transfer**: FileUplink/FileDownlink ↔ fprime-gds file browser
- **Event log**: EventManager → ComLoggerTee (ComSplitter → ComLogger, files on `/data/log`) and ComQueue

The topology imports `ComCcsds.Subtopology`, which frames CCSDS space packets
inside TM and TC transfer frames (`Svc.Ccsds.SpacePacketFramer` and
`Svc.Ccsds.TmFramer` on downlink, `Svc.Ccsds.TcDeframer` and
`Svc.Ccsds.SpacePacketDeframer` on uplink). That is the fprime-gds default
framing, so the ground station is launched with no `--framing-selection` flag:

```
fprime-gds
```

### 9.1 On-board event log

ComQueue holds the events of a link outage in RAM, so a reset during the
outage loses them, and a long outage overflows the queue. `ComLoggerTee`
(`Svc/Subtopologies/ComLoggerTee`) sits between `CdhCore.events.PktSend`
and the events port of `ComCcsds.comQueue`: its ComSplitter passes every
event packet on to the queue and to a ComLogger, which writes it to a file
on board as a 16 bit length and the com buffer, the same packet the downlink
carries. `configureEventLog()` sets the log up before the tasks start,
since an uninitialized ComLogger answers each event with an event of its
own.

| Item | Value |
|------|-------|
| Directory | `/data/log`, made at boot by systemd-tmpfiles and owned by the `bac-sbc` user, for which BacSbc cannot make it on `/data`; `-l` of `bac-sbc`, `BAC_LOG_DIR` of `bac-sbc.service` and `bac-event-log-trim.service`, both read from `/data/bac-sbc.env` |
| File | `ev_<time base>_<seconds>_<microseconds>.com`, a new one at each start and every 1 MiB |
| Path length | At most `FW_CMD_STRING_MAX_SIZE` (40) bytes, the size of a command string, so `FileDownlink.SendFile` takes it: a `static_assert` holds for the default directory and a longer `-l` logs a warning at start |
| Budget | 64 MiB, `BAC_LOG_BUDGET` of `bac-event-log-trim.service`, also read from `/data/bac-sbc.env`: `bac-event-log-trim.timer` runs `bac-event-log-trim` an hour, removing the oldest files over it; by size since a clock set after boot would age every file at once |
| Close | `ComLoggerTee.comLog.CloseFile` ends the current file; the next event starts another |
| Queues | 2000 entries in the EventManager, in `comLog` and in `comQueue` (`QueueSizes` in `RociConfig`) |

Every record costs two `fsync`, so the events of a burst wait in the queues, and a full queue of `comLog`
or `comQueue` can end BacSbc with an assert. 2000 entries hold the longest sequence that `cmdSeq` takes, 269
commands, with `CMD_NO_OP` and no time between them: about 1400 events. Commands that raise more, like
`DUMP_FILTER_STATE` with nine each, need time between them in a sequence that long. Of the events on the way
to the ground `comQueue` keeps 200 (`QueueDepths`) and drops the rest with a `QueueOverflow`, so the ground
may miss part of a burst that the file has.

A power cut or a crash of BacSbc loses what still waits: a CM5 takes about 3.5 s to write such a burst, at
1.1 ms per `fsync`. The ping of `comLog` waits behind the events too, and it is FATAL after 60 s, so a disk
that stands still for longer restarts BacSbc.

A ground segment gets the events of an outage back by bringing the file
down with `FileDownlink.SendFile` and reading its records against the
dictionary of the build that wrote it. On the CM5 bench (10 Nov 2026),
BacSbc restarted twice while the link was down: the ground never received
the six events of the first run, which came back from its file, and the
sixteen of the second run, queued until the link returned, were already
in its archive.

## 10. Platform, Boot and OTA (meta-bac)

The SBC runs a minimal Yocto Linux image (poky scarthgap, 5.0.x) built by the
`meta-bac` layer for `MACHINE = bac-cm5-carrier`. F Prime runs on top as a
systemd service. The whole platform is delivered and updated as an A/B image.

### 10.1 Image and kernel (meta-bac)

| Concern | Recipe / config | Notes |
|---------|-----------------|-------|
| Machine | `conf/machine/bac-cm5-carrier.conf` | derives `raspberrypi5.conf`; features, modules, DT overlays |
| CAN | `bac-can.cfg` + two `dtoverlay=mcp251xfd` | `mcp251xfd` for the MCP251863s on SPI0: CE0 `can0` (INT GPIO25, 40 MHz), CE1 `can1` (INT GPIO26, 20 MHz); `xceiver_enable` holds STBY (GPIO27, GPIO13) low while the interface is up |
| Sensors | `bac-sensors.cfg` | `ina2xx` (INA260 ×2) on v1r1; the v2 carrier has no current sensor (bac-hardware #44); the RP1's DesignWare I2C controller built in, for I2C_1 (`/dev/i2c-1`, the TCAL9538 and the FS1603) |
| Input pulls | `gpio=12,15=ip,pn` | GPIO12 (BNO086 H_INTN, R606 100k pull-up) and GPIO15 (TCAL9538 ~INT, R901 10k pull-up) as inputs with no RP1 pull: the RP1 starts them with a pull-down, which held H_INTN near 1.1 V while the IMU was in reset |
| SPI1 | `dtoverlay=spi1-2cs` | BNO086 on `/dev/spidev1.0`, FRAM on `/dev/spidev1.1` (`kernel-module-spidev`) |
| Control lines | `dtoverlay=bac-tcal9538` | TCAL9538 as a gpiochip (`kernel-module-gpio-pca953x`), its eight lines named as on the schematic, `libgpiod-tools` in the image; nothing drives its lines, which are inputs while an EPS is in the stack |
| Console and fan | `enable_uart=0`, `dtparam=uart0=off`, `dtparam=cooling_fan=off`, `console=ttyAMA10` | GPIO14/15 stay SYNC_PULSE and the expander's ~INT (`enable_uart=1` turns UART0 back on after the dtparam), GPIO45 stays the watchdog WDI |
| RTC cell | `dtparam=rtc_bbat_vchg=3000000` | The CM5 PMIC charges the RTC backup cell at 3.0 V: on the carrier the rechargeable Seiko MS621T (BT201), through R201 (1k) in series, which holds the charge current to 1 mA at 2 V, 0.4 mA at 2.6 V and 0.2 mA at 2.8 V, and D201 removed (bac-hardware #91); the v2r1 boards have R201 and D201 unfitted (bac-hardware #87). A CM5 charges no cell by default; a board with a primary cell, such as the CR2032 the CM5 IO board's socket is specified for, must not run with it |
| M.2 UART | `dtoverlay=uart2-pi5` | UART2 on GPIO4/5 |
| Watchdog window | `0001-gpio_wdt-min_hw_heartbeat_ms.patch`, `min_hw_heartbeat_ms` in `bac-u203-wdi` | U203 resets on a rising WDI edge inside its lower window boundary, and PID 1 opening `/dev/watchdog-u203` pings three times in about 20 ms; the patch lets `gpio-wdt` take `min_hw_heartbeat_ms` from the overlay, 800 ms, and the watchdog core holds back a ping that comes sooner after the last, so the rising edges stay 1.6 s to 4 s apart |
| Watchdog | `bac-watchdog.cfg`, `dtoverlay=bac-u203-wdi` (`bac-dtoverlays`), `bac-watchdog` | `gpio-wdt`, built in, toggles GPIO45 every 2 s from its probe (`hw_algo` toggle, `hw_margin_ms` 4000, `always-running`) until PID 1 opens it, and stops after 60 s if nobody does (`CONFIG_WATCHDOG_OPEN_TIMEOUT`); udev names it `/dev/watchdog-u203`, which PID 1 feeds with `RuntimeWatchdogSec=20s`; the overlay also disables the fan and `rp1_pwm1`, and the SoC watchdog stays unused |
| Camera | `bac-camera.cfg`, `camera_auto_detect=0`, `dtoverlay=imx708,cam0`, `dtoverlay=imx708`, `dtoverlay=bac-csi2-power` (`bac-dtoverlays`), `dtoverlay=cma,cma-320`, `99-bac-sbc.rules`, `libpisp`, `libcamera`, `libcamera-apps`, `jpeg-tools` | `rp1-cfe` (CSI-2 receiver) and `pisp-be` (ISP) as modules, with `imx708` and its `dw9807-vcm` focus, `imx219` and `ov5647`; the firmware detects no camera on the carrier, so `config.txt` names an IMX708 on J301 (cam0) and on J302, and `bac-csi2-power` gives J302's power enable, GPIO22, as the supply of the regulator both ports share; libcamera 0.6.0 from Raspberry Pi's fork (`v0.6.0+rpt20251202`), since upstream v0.6.0 finds no CFE on the 6.6 kernel, with only the `rpi/pisp` pipeline and IPA, on libpisp 1.3.0, and rpicam-apps 1.10.1, the first series that builds against it, on scarthgap in `recipes-multimedia`: `rpicam-still` for CamCapture; `djpeg`/`cjpeg` for `bac-thumbnail`; the `cma` overlay, from the firmware package, gives the ISP 320 MiB of CMA, and `99-bac-sbc.rules` opens `/dev/dma_heap` to the `video` group of `bac-sbc` |
| SquashFS | `squashfs.cfg` | `CONFIG_SQUASHFS` so RAUC can mount plain bundles |
| Root access | `BAC_DEV_IMAGE` (`layer.conf`, default `"1"`), `core-image-minimal.bbappend` | `ssh-server-openssh` always; with `"1"` a development image, `empty-root-password`, `allow-empty-password` and `allow-root-login`, labelled in `/etc/issue`, `/etc/motd` and the bundle's description; with `"0"` root is locked and logs in only over SSH with a key in `/data/ssh/authorized_keys`, and an image feature that opens root, such as the `debug-tweaks` of poky's default `local.conf`, stops the build |
| Power key | `bac-power-key.cfg` | `gpio-keys` built in for the CM5's `pwr_button` (PWR_BUT, SW101 on the carrier): a short press is `KEY_POWER`, which systemd-logind takes as a poweroff; held for more than 5 s, the PMIC cuts the power whatever the image does |
| Flight SW | `bac-fprime` (#77) | packages the prebuilt aarch64 BacSbc binary, autostarts via `bac-sbc.service` after systemd-networkd, without waiting for `network-online.target`: BacSbc retries the GDS itself, so a board without a network starts it at once. BacSbc runs as the `bac-sbc` system user, not root: in the `spi`, `gpio` and `video` groups, to which `99-bac-sbc.rules` gives `/dev/spidev*` and the RP1's gpiochip, by its driver `pinctrl-rp1` (the BNO086 and its lines), and `/dev/dma_heap` (the frame buffers of `rpicam-still`), while the TCAL9538's stays root's, since A_3V3_BKP_EN, HDRM_EN and RF_EN on it are the EPS's; with `LimitRTPRIO=99`, so the F Prime tasks keep their SCHED_RR priorities; with `NoNewPrivileges=yes`, so nothing it starts gains privileges through a setuid binary; and in `/data/bac-sbc`, where the topology's relative `PrmDb.dat` and `./DpCat` land. systemd-tmpfiles gives it `/data/images`, `/data/log` and `/data/bac-sbc`; `/data` and `/data/bac-sbc.env` stay root's |
| Sources and licenses | `conf/bac-release.inc`, required from `local.conf` | for an image that goes to other people: Yocto's `archiver` collects the source of the GPL, LGPL, AGPL and MPL recipes, `COPY_LIC_DIRS` puts the license texts of the packages into the image, and `BAC_DEV_IMAGE = "0"` locks it (BAC-SBC-SUM-001 step 10); `bac-fprime` brings the texts of F Prime and libcsp, which are inside the prebuilt BacSbc |
| Networking | `bac-net` (#78) | DHCP on eth0 and wlan0, with the MAC as the client ID and eth0's route first, WiFi (wlan0, CYW43455/brcmfmac), `bac-can1` and `bac-can2` bring-up via systemd-networkd, named by chip select in `10-bac-can1.link` and `11-bac-can2.link`; the image's `.network` files are in `/usr/lib/systemd/network`, and `bac-net-data` links each `/data/network/*.network` into `/run/systemd/network`, where it replaces the file of the same name |
| Wi-Fi antenna | `dtparam=ant1` (`BAC_RPI_WIFI_ANT`) | The CM5's PCB antenna, read at boot only; `ant2` takes the CM5's U.FL connector. On the v2 carrier the PCB antenna sits over the ground planes, against the CM5 datasheet (section 4.1.2), but serves on the bench: the loss seen once on a v2r1 sample, 43 of 190 pings from a wired PC on 2.4 GHz, did not come back the next day at the same spot, and board 1 lost none; an antenna on the U.FL is the way out of a weak spot |
| GDS port | `50-bac-gds-port.conf` (`bac-fprime`) | `net.ipv4.ip_local_reserved_ports = 50000`, so the kernel never takes it as a source port: without a GDS BacSbc tries this port once a second, and from the same source port it would connect to itself (#369) |
| Bring-up | `packagegroup-bac-bringup` | can-utils, i2c-tools, libgpiod-tools, spitools, nvme-cli, pciutils, usbutils, ethtool, memtester, stress-ng, and v4l-utils and media-ctl for the cameras, for the bench; a development image has them all (`BAC_DEV_IMAGE = "1"`), a locked one only can-utils, i2c-tools and libgpiod-tools, unless `local.conf` has `IMAGE_INSTALL:append = " packagegroup-bac-bringup"` |

> **IMU driver note:** the carrier IMU is a CEVA **BNO086** (SH-2), and it is
> retained for v2r1 (active part vs the NRND BNO055, stronger CEVA SH-2 fusion,
> and mag-independent rotation modes for magnetorquer-based detumble). No
> kernel driver reads it: the Bosch `bno055` autoload is gone, and HkCollector
> talks SHTP to the part over `/dev/spidev1.0` (§4.2), which the `spi1-2cs`
> overlay of the v2 carrier provides. On v1r1 it was on I2C, which the RP1
> clock-stretching issue made unreliable (#86).

### 10.2 Boot architecture (Raspberry Pi firmware, no U-Boot)

U-Boot is **not** used on the CM5. On the BCM2712 it has no PCIe support (it
stalls enumerating the carrier NVMe), its console is on UART10, and it hangs at
the boot logo. Instead the Raspberry Pi firmware acts as the bootloader and
selects the active slot directly:

- `autoboot.txt` (`tryboot_a_b=1`) picks the boot partition; the one-shot
  `tryboot` flag (set via `vcmailbox`) selects the alternate slot for one boot.
- `config.txt` uses the `[boot_partition=N]` conditional to pick the per-slot
  kernel cmdline (`cmdline-a.txt` → `root=p5`, `rauc.slot=A`; `cmdline-b.txt`
  → `root=p6`, `rauc.slot=B`), and ends with `[all]`, so a line added at the end of
  the file applies to both slots.

### 10.3 RAUC A/B OTA and rollback (#84)

Updates are delivered as RAUC bundles and installed into the inactive rootfs
slot, with automatic rollback on a failed boot.

Partition layout (`bac-cm5-rauc-fw.wks.in`):

| Part | Mount | Role |
|------|-------|------|
| p1 | /boot | firmware, autoboot.txt, cmdline-a/b |
| p2 / p3 | (fw_a / fw_b) | per-slot boot |
| p5 / p6 | / | rootfs slot A / slot B |
| p7 | /data | persistent state (survives updates) |

RAUC uses a custom `bootloader=custom` backend that reads/writes `autoboot.txt`
and arms the tryboot flag. Bundles are **plain** format (no dm-verity, which the
image lacks); the kernel ships SquashFS to mount them. RAUC checks whether the certificate
of a bundle is valid at the time the bundle was signed (`use-bundle-signing-time`), not at
the time of the board, since a CM5 that never synced its clock boots in the past and would
refuse every bundle. The update flow:

```
rauc install <bundle>   # writes the inactive slot, arms tryboot
reboot                  # WARM reboot: firmware tryboots into the new slot
rauc status             # "Booted from rootfs.1 (B)", and "Activated" once it is good
```

RAUC's `rauc-mark-good.service` commits the slot, rewriting `autoboot.txt`, once
`boot-complete.target` is reached, and `bac-boot-check.service` holds that target:
it passes when `bac-sbc` has run with no restart and `bac-can1` or `bac-can2` has
been up, together, for 30 s, within 120 s. When it fails on the first boot of an
update, the tryboot that `/chosen/bootloader/tryboot` reports, it reboots, and the
firmware boots the previous slot. On a boot of a committed slot it only fails, and
the slot stays as it is. `rauc-mark-good` then syncs, since `/boot` is vfat mounted
without `sync` and would keep the new `autoboot.txt` in the page cache for up to
30 s. The previous slot is preserved for rollback. Persistent data lives in `/data`, so it
survives updates: the WiFi supplicant config, the network files of
`/data/network`, the camera images, the journal (`/var/log/journal` points to
`/data/journal`, synced every 15 s and capped at 64 MiB), in `/data/ssh` the SSH
host keys, which stay the same in both slots, and root's `authorized_keys`, and
in `/data/timesync` the clock systemd-timesyncd saves, through a `BindPaths` of
its unit, so an update to the other slot starts from the latest saved time and
not from the older one that slot kept. `bac-timesync-data.service` makes that
directory only on a mounted `/data`, after `data.mount`.
Each slot's machine-id names its journal directory, so at boot `bac-journal-prune`
removes the directories of machine-ids neither slot has, the dead ones each update
leaves (#257), and removes nothing when it cannot read the other slot's id.
`/data/boot/config-user.txt` holds the user's options for `config.txt`, which ends
with an include of it after a bare `dtoverlay=`: the bundle's hook copies it into the
firmware slot RAUC writes, and `bac-config-user` into the running one for the next boot.
Without `/data` mounted the journal stays in RAM, the host keys are made on the rootfs
and timesyncd keeps its clock in the slot.

A bundle's version is the `projectVersion` of the BacSbc it packages, the
`git describe` string that F Prime writes into the dictionary, so
`rauc status` names the same build as the flight software. Until the
repository has a release tag that string is the commit, for example
`f433195`. The bundle's `build` field keeps the time of the build.

> **Important:** the tryboot flag is volatile and is cleared by a **cold
> power-cycle**. An update must be confirmed with a **warm reboot**, otherwise
> the board boots the old slot. Full design: `recipes-bac/rauc-rpi/README.md`.

### 10.4 Supervision by systemd

`bac-sbc.service` sets `WatchdogSec=20s` with `NotifyAccess=main`: 20 s without
`WATCHDOG=1` from SystemdNotify, five Health cycles and the same 20 s as the
FATAL threshold of most pings, and systemd aborts and restarts BacSbc
(`Restart=always`, 5 s apart). After three starts within 5 minutes
(`StartLimitIntervalSec=5min`, `StartLimitBurst=3`), the next failure reboots
the board (`StartLimitAction=reboot`): within 5 minutes of a boot, the third
failure.

A boot that never reaches `multi-user.target` reboots after 10 minutes (`JobTimeoutSec=10min` and
`JobTimeoutAction=reboot` in a drop-in of the target, from `bac-boot-timeout`), and so does emergency mode,
where a failed mount or file system check of the boot ends up: `emergency.service` stops after 10 minutes
(`RuntimeMaxSec=10min`) and its failure reboots (`FailureAction=reboot`). PID 1 keeps feeding U203 in both
cases, so without them the board waited for good; with them the first boot of an update falls back to the
old slot, since the tryboot flag holds for one boot, and a good slot tries again.

The platform layer is split across PRs #76 (meta-bac + machine), #77 (bac-fprime
+ systemd), #78 (bac-net), #79 (reliable RTC-less boot) and #84 (RAUC OTA).

## 11. Open Items

- [ ] IMU driver: HkCollector reads the BNO086 over SPI with no kernel driver and the `bno055` autoload is gone (§4.2, §10.1); the reads on the v2 carrier are a bench item (#86)
- [x] `can0` enumeration (#71) – root cause was a missing kernel driver, not the overlay: on the CM5 the 40-pin SPI0 lives on the RP1 southbridge and is a DesignWare controller (`snps,dw-apb-ssi`), so without `CONFIG_SPI_DW_MMIO` no `spi_master` registered and the `mcp251xfd@0` node was never instantiated. Fixed in `recipes-kernel/linux/files/bac-can.cfg`. `can0` still only appears on a carrier that actually fits the MCP251863
- [ ] Imagery downlink budget: how much of a pass an image may take depends on the link chosen in [BAC-SBC-TN-002](BAC-SBC-TN-002.md)
- [ ] FDIR behavior when CspBridge loses CAN connectivity (NODE_LOST event exists, autonomous safing TBD)
- [ ] Watchdog timer configuration for F Prime process
- [ ] Carrier watchdog: the kernel, then PID 1, toggle the WDI of the v2 TPS3813 on GPIO45 (§10.1); the scope checks on v2r2 with WDT ARM on and RUN/FLASH in RUN (cold boot, warm reboot, a kernel panic, a stalled BacSbc, and a poweroff that leaves the CM5 off for several windows, since v2r2 keeps U203 powered while its WDI edges stop, bac-hardware #73) are open (#232)
- [ ] MCP251863 CLKO: the carrier asks for it off, but the `mcp251xfd` driver always sets CLKODIV to /10 and has no device-tree option for it, so both controllers keep toggling CLKO (4 MHz and 2 MHz)
- [ ] Space to ground link: the deployment reaches the ground over `Drv::TcpClient` on WiFi, which is a
      bench arrangement. The radio node is in `small-node/`, and the SBC has no transport to it yet (§6).
      Options, constraints and the open decisions are in [BAC-SBC-TN-002](BAC-SBC-TN-002.md); the framing
      above is already CCSDS, so the missing pieces are the byte stream driver and the run on the BAC
      radio board
- [x] Sensor addresses: the v2 carrier has no current sensor (bac-hardware #44) and the BNO086 moved to SPI1, so `i2c_addrs.h` is gone
- [x] CspBridge to HkCollector forwarding: not needed, heartbeat counts are CspBridge channels
- [x] Validate v4 subtopology names and accessor syntax (CdhCore, ComCcsds, DataProducts, FileHandling) – validated by the native and aarch64 builds
- [x] Validate autocoded function API (configureTopology, setBaseIds, etc.) – validated by the builds
- [ ] CAN_2 failover: CAN 2 receives with no route and takes the route for good when CAN 1 goes bus off, as on the EPS (§4.1); an open CAN 1 raises no bus off and belongs with the heartbeat-driven switchover of BAC-FSW-SDD-001 §5.5; the bus test on the v2 carrier is in bac-hardware #90 (8.7)
- [ ] bacBus control signals (EPS_OK, SYNC_PULSE, SAFE_MODE, HDRM_EN, RF_EN, PAYLOAD_EN) – on the v2 carrier through the TCAL9538 and GPIO14, visible as GPIO lines in the image; no F´ component reads or drives them yet (#209)
- [ ] PAYLOAD_EN integration with CamCapture – blocked by missing GPIO routing

---

## Appendix A – Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1.0 | 2026-03-04 | Gui (community) | Initial draft – component descriptions and topology |
| 0.2.0 | 2026-03-04 | Gui (community) | Added shared headers section, data flow diagram |
| 0.3.0 | 2026-03-05 | Gui (community) | Added hardware context table, I2C address references |
| 0.4.0 | 2026-03-06 | Gui (community) | Migrated to F Prime v4 patterns – subtopologies, v4 component names, pattern specifiers |
| 0.5.0 | 2026-03-07 | Gui (community) | Phase 1 validated (native build + fprime-gds, 12/12 tests). Added ToC, header fields, framing note, revision history |
| 0.6.0 | 2026-03-11 | Gui (community) | bacBus v4r1 conformance: hardware context expanded (dual CAN, control signals, power rails), CSP port numbers aligned to TN-001, open items for CAN_2 and GPIO signals |
| 0.7.0 | 2026-06-09 | Gui (community) | Added §10 Platform, Boot and OTA (meta-bac image, firmware/tryboot boot without U-Boot, RAUC A/B OTA + rollback); updated software-stack diagram; refreshed status and open items (BNO086 driver, can0 probe). Refs #76, #77, #78, #79, #84 |
| 0.8.0 | 2026-06-12 | Gui (community) | Folded in the v2r1 carrier peripheral decisions: IMU BNO086 → BNO055 over UART (drops the SH-2 driver gap and the I2C clock-stretching risk), current sensing INA260 → INA228 + 20 mΩ shunt, MCP251863 CAN unchanged (v2 hardening). Updated §2.1, §4.2, §10.1 and §11. Refs bac-hardware #44, #45, #46 |
| 0.9.0 | 2026-06-13 | Gui (community) | Reversed the IMU portion of 0.8.0: **keep the BNO086** instead of switching to the BNO055. Rationale: active part (BNO055 is NRND), stronger CEVA SH-2 fusion, and mag-independent rotation modes for magnetorquer-based detumble. Read via an F´ component using CEVA's open-source SH-2 driver (no kernel driver), moved to SPI/UART to avoid I2C clock stretching. INA228 and MCP251863 decisions unchanged. Refs #86, bac-hardware #46 |
| 0.9.1 | 2026-08-29 | Gui (community) | Corrections against the built topology and the current hardware. The deployment imports `ComCcsds.Subtopology`, not ComFprime, so §3, §5, §7 and §9 name it correctly and the component list is replaced with what ComCcsds actually instantiates: it carries `Svc.Ccsds.TcDeframer` and `Svc.Ccsds.SpacePacketDeframer`, not `Svc.FprimeDeframer`. Consequently the GDS framing instruction is corrected: ComCcsds frames CCSDS space packets inside TM and TC transfer frames, which is the fprime-gds default, so no `--framing-selection` flag applies. The CM5 launcher never passed one. bacBus updated to v4r2 with the CAN H and L pin order corrected in §2.2. The `can0` open item closed with its root cause (missing `CONFIG_SPI_DW_MMIO` for the RP1 DesignWare SPI controller, #71). Header version corrected: it still read 0.7.0 while the revision history had reached 0.9.0. |
| 0.9.2 | 2026-11-10 | Gui (community) | §6 rate group schedule as the topology has it, with `fileManager` and `cmdDisp` now on the 1 Hz group: without its `schedIn` the file manager never listed a directory, and without its `run` the command dispatcher never sent its counters. |
| 0.9.3 | 2026-11-11 | Gui (community) | §6 `cspInterface` on the 1 Hz group, member 7 since #221. §4.4 what `MEMORY_USED` counts on Linux: total less free, the page cache included, so ground software sets no limit on it. |
| 0.9.4 | 2026-11-12 | Gui (community) | §9.1 On-board event log: `ComLoggerTee` keeps every event in files on `/data/log` whose paths `FileDownlink.SendFile` takes, within a budget of 64 MiB, so a reset or a long outage no longer loses events on the ground. Validated on the CM5 bench. |
| 0.9.5 | 2026-11-12 | Gui (community) | §9 telemetry in packets: `TlmPacketizer` with the packet set of `BacSbcPackets.fppi`, every packet again at least every 10 s, so a ground that connects late has every channel; one packet per HkCollector sensor, so a silent sensor sends no zeros, and `imuTemp`, which HkCollector never writes, in none; a node's housekeeping and heartbeat count in packets apart, so a heartbeat sends no old housekeeping. |
| 0.9.6 | 2026-11-12 | Gui (community) | §4.5 SystemdNotify, §10.4 supervision by systemd: Health's watchdog strokes become `WATCHDOG=1` for `WatchdogSec=20s`, and a failure after three starts within 5 minutes reboots the board. §5 base IDs as `instances.fpp` has them. |
| 0.10.0 | 2026-11-09 | Gui (community) | CM5 carrier v2 in §2.1, §7, §10.1 and §11: two MCP251863 (`can0` and `can1`, STBY through `xceiver_enable`), the BNO086 and the FRAM on SPI1, the TCAL9538 for the bacBus control lines, uart0 and the fan driver off with the kernel console on `ttyAMA10`, UART2 for the M.2 slot, a bring-up package group, and the carrier watchdog and CLKO as open items; the RAUC bundle takes its version from the BacSbc it packages (§10.3). Refs #209 |
| 0.10.1 | 2026-11-10 | Gui (community) | §10.3 what lives on `/data`: the journal, through `bac-journal-data`, and the SSH host keys, the same in both RAUC slots. |
| 0.10.2 | 2026-11-10 | Gui (community) | §2.1 `bac-expander-init`: A_3V3_BKP_EN, HDRM_EN and RF_EN low from the moment the expander's driver binds, as the v2r2 pull-downs keep them, since the v2r1 samples leave them floating. |
| 0.10.3 | 2026-11-12 | Gui (community) | §2.1 and §10.1 the carrier watchdog U203: the `gpio-wdt` of the `bac-u203-wdi` overlay toggles GPIO45 from its probe, and PID 1 feeds it as `/dev/watchdog-u203`. §11 what stays open for the bench (#232), the poweroff that must stay off among it. |
| 0.10.4 | 2026-11-12 | Gui (community) | §2.2, §4.2, §8 and §9 without the INA260: the v2 carrier has no power monitor of its own, so HkCollector reads the BNO086 alone, bit 2 of `sensorStatus` stays the BNO086 and the power packets go. |
| 0.10.5 | 2026-11-12 | Gui (community) | §2.1, §4.2, §8, §9, §10.1 and §11 with the BNO086 on SPI: HkCollector talks SHTP over `imuSpi`, with H_INTN, NRST and PS0/WAKE on GPIO, and its `schedIn` is async; `i2cDriver` and `i2c_addrs.h` are gone, and `Sensors` carries the SPI byte count. From the bench on a v2r1 carrier (bac-hardware #90): one transfer per packet, a wait of up to 250 ms for the stream's next report, the Set Feature again only after a reset complete or three empty cycles, and `IMU_CYCLE`. |
| 0.10.6 | 2026-11-12 | Gui (community) | §4.1, §7, §9 and §11 with CAN 2: CspInterface opens it receiving, with no route (`-r`, `BAC_CAN_IF2`), and moves the default route there for good when CAN 1 goes bus off, the rule of the EPS; `canRoute` and the `CanLink2` packet; §4.1 the STBY pin of the transceiver apart from the route, and the open CAN 1 that raises no bus off. |
| 0.10.7 | 2026-11-14 | Gui (community) | Fixes from the bring-up of a v2r1 sample (bac-hardware #90). §2.1 and §10.1 the TCAL9538's eight lines stay inputs, since the EPS alone drives the bacBus control lines: `bac-expander-init` is gone. §10.1 the RP1's DesignWare I2C controller built into the kernel, so I2C_1 comes up as `/dev/i2c-1`, and `gpio-keys`, so a short press of the power button shuts the CM5 down. §10.1 and §10.3 DHCP on eth0 and wlan0, with the `.network` files of `/data/network` and root's `/data/ssh/authorized_keys` kept across RAUC updates. §10.1 BacSbc no longer waits for `network-online.target`, and GPIO12 and GPIO15 have no RP1 pull, so R606 and R901 set their idle level. |
| 0.10.8 | 2026-11-16 | Gui (community) | §2.1, §4.1, §7 and §10.1 the CAN interfaces named by chip select, `bac-can1` on CE0 and `bac-can2` on CE1, through two `.link` files: the kernel's `canN` follow the probe order, which put CE1 first on a v2r1 sample (bac-hardware #90). `bac-sbc.service` comments out the `can0` and `can1` that a `/data/bac-sbc.env` seeded before took from the example. §10.2 `config.txt` ends with `[all]`, so a line added at its end applies to both slots, not to slot B alone. §4 every task asks for a 256 KiB stack, above glibc's 128 KiB minimum on aarch64, so F Prime no longer clamps one with a warning at each start. |
| 0.10.9 | 2026-11-19 | Gui (community) | §10.3 the clock systemd-timesyncd saves on `/data/timesync`, shared by both RAUC slots, so an update starts from the latest saved time; `bac-timesync-data.service` makes the directory only on a mounted `/data`. |
| 0.10.10 | 2026-11-18 | Gui (community) | §10.1 the RTC cell: the CM5 PMIC charges the carrier's MS621T at 3.0 V (`dtparam=rtc_bbat_vchg=3000000`), as measured on board 1 (bac-hardware #90), with R201 and D201 unfitted (bac-hardware #87); `v4l-utils` and `media-ctl` in `packagegroup-bac-bringup` for the camera bench (bac-hardware #90). |
| 0.10.11 | 2026-11-19 | Gui (community) | §10.1 DHCP on eth0 and wlan0 with the interface's MAC as the client ID: networkd's default derives from the machine-id, which each RAUC slot has of its own, so the address changed with every update (#247). |
| 0.10.12 | 2026-11-21 | Gui (community) | §4.1 a `BAC_CAN_IF2` the hardware lacks gives `CAN2_ABSENT`, not `TRANSPORT_ERROR`, and the bus-off watch closes at the failover; §4.2 `IMU_CYCLE` only for a cycle with no rotation vector or other than one read, ten a minute at most (#258) |
| 0.10.13 | 2026-11-21 | Gui (community) | §2.1 and §10.1 the TCAL9538 lines named by the `bac-tcal9538` overlay, and what PMUX1_ST and PMUX2_ST read with the pull-ups of v2r2; §10.3 `bac-journal-prune` (#257) and `/data/boot/config-user.txt` with the bundle's hook and `bac-config-user` |
