# CSP over CAN Proof-of-Concept Test Procedure

**Document ID:** BAC-FSW-TP-001
**Version:** 0.1.4 (Draft)
**Date:** 2026-12-24
**Status:** Draft
**License:** CC BY-SA 4.0

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Hardware Setup](#2-hardware-setup)
3. [Software Setup](#3-software-setup)
4. [Board Definition](#4-board-definition)
5. [Application Architecture](#5-application-architecture)
6. [Test Procedures](#6-test-procedures)
7. [Monitoring and Verification](#7-monitoring-and-verification)
- [Appendix A – File Structure](#appendix-a--file-structure)
- [Appendix B – Kconfig Reference](#appendix-b--kconfig-reference)
- [Appendix C – Revision History](#appendix-c--revision-history)

---

## 1. Introduction

### 1.1 Purpose

This document defines the test procedure for the BAC CubeSat CSP over CAN proof-of-concept (PoC). The PoC validates the protocol decision from BAC-FSW-TN-001 (Hybrid CSP + SpaceCAN services) by exercising CAN bus communication, CSP transport, and baseline application services on target hardware.

### 1.2 Scope

The PoC covers six tests of increasing complexity:

| Test | Description | Protocol Layer |
|------|-------------|----------------|
| T1 | Raw CAN TX/RX | Zephyr CAN API (no CSP) |
| T2 | CSP Ping | CSP built-in service |
| T3 | Heartbeat 2 Hz / 10 min | Application service (CSP port 8) |
| T4 | Fragmented HK (64-byte) | CSP fragmentation (CFP) |
| T5 | Bus Error Recovery | CAN error management |
| T6 | CAN Pair Failover | CAN error management and CSP routing, on the EPS node |

### 1.3 Reference Documents

| ID | Document | Source |
|----|----------|--------|
| RD-1 | BAC-FSW-SDD-001 – Flight Software Architecture | BAC Project |
| RD-2 | BAC-FSW-TN-001 – Communication Protocol Trade Study | BAC Project |
| RD-3 | CubeSat Space Protocol (CSP) v2.1 | libcsp |
| RD-4 | Zephyr RTOS v3.7.1 Documentation | Zephyr Project |

---

## 2. Hardware Setup

### 2.1 Required Components

| Qty | Component | Notes |
|-----|-----------|-------|
| 2 | SparkFun MicroMod STM32F405 Processor Board | bxCAN native |
| 2 | SparkFun MicroMod carrier board | USB-serial console |
| 2 | ATA6571 CAN transceiver breakout | External, 3.3 V logic |
| 2 | 120 ohm resistor | CAN bus termination |
| – | Jumper wires, breadboard | Point-to-point wiring |

### 2.2 Wiring Diagram

```
   Node A (CSP addr 8)                           Node B (CSP addr 9)
  +------------------+                           +------------------+
  |  STM32F405       |                           |  STM32F405       |
  |                  |                           |                  |
  |  PB9 (CAN1_TX)--+--+                   +--+--PB9 (CAN1_TX)  |
  |  PB8 (CAN1_RX)--+--+--+             +--+--+--PB8 (CAN1_RX)  |
  |                  |  |  |             |  |  |                  |
  +------------------+  |  |             |  |  +------------------+
                        |  |             |  |
                   +----+--+---+    +----+--+---+
                   |  ATA6571  |    |  ATA6571  |
                   |           |    |           |
                   |  CANH  ---+----+--  CANH   |
                   |  CANL  ---+----+--  CANL   |
                   |           |    |           |
                   +-----------+    +-----------+
                        |                |
                      [120R]           [120R]
                     (term.)           (term.)
```

### 2.3 Bus Parameters

- **Bitrate:** 500 kbps
- **CAN ID format:** 29-bit extended (CSP CFP v2)
- **Sample point:** 87.5%
- **Termination:** 120 ohm between CANH and CANL at each bus end
- **Console:** USART1 (PA9/PA10) via MicroMod USB-serial, 115200 baud

> **On the EPS main board** (`eps_stm32f405`), the T1 to T5 images, `eps_t4.conf`
> in the CI matrix among them, never pulse WDI_EXT, and U802 cannot be switched
> off (main board README §9.2). Keep JP803 open for them: with it closed, U802
> resets the MCU every 6.3 to 11.6 s.

---

## 3. Software Setup

### 3.1 Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Zephyr SDK | 0.16.8+ | ARM toolchain required |
| west | 1.3+ | Zephyr build/workspace tool |
| Python | 3.10+ | Required by Zephyr 3.7.x |
| CMake | 3.20+ | Build system |
| DFU-util / STM32CubeProgrammer / J-Link | – | For flashing firmware |

### 3.2 Workspace Initialization

The west manifest (`west.yml`) pulls Zephyr v3.7.1 and libcsp (pinned to commit `aceef30a`). Only essential modules are imported (cmsis, hal_stm32, picolibc, mbedtls) to keep `west update` fast.

```bash
cd small-node
west init -l .
west update
west patch apply
```

`west patch apply` adds the patches of `small-node/zephyr/patches.yml`, and a build without them stops.

### 3.3 Build Commands

Each test is selected via Kconfig choice. Build separately for each node using overlay configs:

```bash
# General pattern
west build -b micromod_stm32f405 app -- \
  -DOVERLAY_CONFIG="<node>.conf" -DCONFIG_BAC_TEST_<Tn>=y

# Flash via DFU (default runner)
west flash
```

Node overlay configs:

| File | CSP Address | Peer Address | Role |
|------|-------------|--------------|------|
| `node_a.conf` | 8 | 9 | Server (listener) |
| `node_b.conf` | 9 | 8 | Client (sender) |

> **Note:** Node A and Node B take the addresses of MCU-1 and MCU-2. The allocation is defined in `shared/include/bac/node_ids.h`: 1 = EPS, 8 = MCU-1, 9 = MCU-2, 24 = SBC.

---

## 4. Board Definition

A custom Zephyr board definition (`micromod_stm32f405`) is provided for the SparkFun MicroMod STM32F405 Processor Board, registered via `zephyr/module.yml`.

### 4.1 SoC Configuration

| Parameter | Value |
|-----------|-------|
| SoC | STM32F405RGT6 |
| Core | ARM Cortex-M4 (168 MHz) |
| Flash | 1 MB |
| SRAM | 192 KB (128 KB main + 64 KB CCM) |
| HSE | 12 MHz crystal |
| PLL | 12 MHz / 6 * 168 / 2 = 168 MHz |

### 4.2 Peripheral Configuration

| Peripheral | Pins | Function |
|------------|------|----------|
| USART1 | PA9 (TX), PA10 (RX) | Console (115200 baud) |
| CAN1 | PB8 (RX), PB9 (TX) | CAN bus (500 kbps, AF9) |
| GPIO | PA15 | STAT LED |

### 4.3 Flash Runners

Three flash runners are configured: DFU-util (default, USB bootloader), STM32CubeProgrammer (via SWD), and J-Link (via SWD).

---

## 5. Application Architecture

### 5.1 Overview

The PoC application (`app/`) uses a Kconfig choice to select exactly one test mode at build time. CSP initialization is conditionally compiled (only for T2-T5).

### 5.2 CSP Configuration

| Parameter | Value |
|-----------|-------|
| Node addresses | 8 (Node A), 9 (Node B) |

> **Note:** Node A and Node B take the addresses of MCU-1 and MCU-2. The allocation is defined in `shared/include/bac/node_ids.h`: 1 = EPS, 8 = MCU-1, 9 = MCU-2, 24 = SBC.

| CAN interface | `roci_csp_can_open()`, which calls `csp_can_open_and_add_interface()` (Zephyr driver) and bounds the wait for each frame |
| Router | Dedicated thread (priority 5, 1024-byte stack) |
| CSP port 8 | Heartbeat service |
| CSP port 11 | Housekeeping service |

### 5.3 Services

**Heartbeat (CSP port 8)**

- TX thread broadcasts at configurable interval (default 500 ms)
- 11-byte packed payload: `node_state` (u8), `error_count` (u16), `uptime_ms` (u32), `seq` (u32)
- RX thread monitors peer heartbeats, detects gaps after configurable miss threshold (default 3 = 1.5 s)
- Loss callback for FDIR integration

**Housekeeping (CSP port 11)**

- Request/response cycle matching SDD-001 MCU HK parameters
- 64-byte packed payload (forces CSP fragmentation over CAN)
- The fields of a sensor that the node does not have are 0 (MCU temp, GNSS, IMU, bus V/I, FRAM)

---

## 6. Test Procedures

### 6.1 T1 – Raw CAN TX/RX

**Objective:** Validate CAN bus connectivity at 500 kbps using Zephyr CAN API directly (no CSP overhead).

**Procedure:**

1. Build and flash Node A (server):
   ```bash
   west build -b micromod_stm32f405 app -- \
     -DOVERLAY_CONFIG="node_a.conf" -DCONFIG_BAC_TEST_T1=y
   west flash
   ```
2. Build and flash Node B (client):
   ```bash
   west build -b micromod_stm32f405 app -- \
     -DOVERLAY_CONFIG="node_b.conf" -DCONFIG_BAC_TEST_T1=y
   west flash
   ```
3. Node A (server) adds an RX filter and waits for frames.
4. Node B (client) transmits 100 CAN frames with sequence numbers at 100 ms intervals.
5. Node A logs each received frame and reports final count.

**Success criteria:** 100/100 frames received without error.

### 6.2 T2 – CSP Ping

**Objective:** Validate CSP transport over CAN using the built-in ping service.

**Procedure:**

1. Build and flash Node A (server):
   ```bash
   west build -b micromod_stm32f405 app -- \
     -DOVERLAY_CONFIG="node_a.conf" -DCONFIG_BAC_TEST_T2=y
   west flash
   ```
2. Build and flash Node B (client):
   ```bash
   west build -b micromod_stm32f405 app -- \
     -DOVERLAY_CONFIG="node_b.conf" -DCONFIG_BAC_TEST_T2=y
   west flash
   ```
3. Node A binds to all ports and runs `csp_service_handler()` for built-in services.
4. Node B sends 10 pings via `csp_ping()` with 1 s timeout, logging round-trip time.

**Success criteria:** 10/10 pings return valid RTT, all below 50 ms.

### 6.3 T3 – Heartbeat 2 Hz / 10 min

**Objective:** Validate continuous heartbeat supervision over an extended window.

**Procedure:**

1. Build and flash both nodes with T3 config (use `node_a.conf` / `node_b.conf`):
   ```bash
   west build -b micromod_stm32f405 app -- \
     -DOVERLAY_CONFIG="node_a.conf" -DCONFIG_BAC_TEST_T3=y
   west flash  # Flash Node A

   west build -b micromod_stm32f405 app -- \
     -DOVERLAY_CONFIG="node_b.conf" -DCONFIG_BAC_TEST_T3=y
   west flash  # Flash Node B
   ```
2. Both nodes start heartbeat TX and RX threads.
3. Test runs for 10 minutes, reporting status every 60 seconds.
4. Sequence gaps are detected and counted.

**Success criteria:** Heartbeat counter increments without gaps over 10 minutes.

### 6.4 T4 – Fragmented HK (64-byte)

**Objective:** Validate CSP fragmentation (CFP) with a multi-frame housekeeping transfer.

**Procedure:**

1. Build and flash Node A as HK server, Node B as client (use respective overlays with `-DCONFIG_BAC_TEST_T4=y`).
2. Node A listens on CSP port 11, responds to HK requests with its housekeeping packet.
3. Node B sends 5 HK requests at 2 s intervals.
4. Node B compares `mcu_temp_dC`, `vbus_mV`, `node_state` and `sensor_stale` of each response with a packet it fills itself, and checks that `can_rx_count` is not 0.

**Success criteria:** All 5 requests return 64-byte packets that pass these checks.

### 6.5 T5 – Bus Error Recovery

**Objective:** Validate CAN bus error recovery after physical disconnect/reconnect.

**Procedure:**

1. Build and flash both nodes with T5 config.
2. Both nodes start heartbeat TX/RX and HK services.
3. Monitor CAN state via `can_get_state()` for 5 minutes.
4. During the test, **manually disconnect** and **reconnect** the CAN bus.
5. Monitor error counters (TX_ERR, RX_ERR) and CAN state transitions.
6. On BUS_OFF, the firmware calls `can_recover()` with a 2 s timeout.

**Success criteria:** Communication resumes within heartbeat timeout (1.5 s) after reconnect.

### 6.6 T6 – CAN Pair Failover

**Objective:** Measure the failover of the EPS node from CAN1 to CAN2 on a primary-bus fault, from the fault to the first packet acknowledged on CAN2, and check that the route stays on CAN2 afterwards.

**Fault covered:** T6 drives STB of the CAN1 TCAN334G (PB4) high. In standby the transceiver no longer drives the bus and RXD stays recessive, so the controller reads back recessive bits where it sent dominant ones: every transmit attempt ends in a bit error, the transmit error counter rises by 8 each time and CAN1 reaches BUS_OFF within a few frames. That is the fault `bac_csp_failover()` triggers on. An open or cut CAN1 pair gives ACK errors instead, and the CAN rules hold a lone transmitter at ERROR_PASSIVE without reaching BUS_OFF, so a severed CAN1 does not trigger the failover and T6 does not cover it.

**Equipment:**

| Item | Notes |
|------|-------|
| EPS Main Board v2r3 or later | Two TCAN334G: CAN1 on PB8/PB9 with STB on PB4, CAN2 on PB12/PB13 |
| bacBus v4r2, or two terminated pairs | CAN1 and CAN2 at 500 kbit/s |
| A node on CAN1 that acknowledges frames | The SBC, or a CAN adapter in normal (not listen-only) mode |
| A node on CAN2 that acknowledges frames | A CAN adapter in normal mode; the SBC opens one CAN interface only |
| USB console of the EPS | 115200 baud |

A CSP send waits at most `CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS` (100 ms) for each CAN frame to complete. Without a node acknowledging on CAN2, no frame there completes, every packet the EPS sends after the switch, the FDIR alerts of the health monitor among them, fails after that wait and counts as a transmit error, and T6 reports that no packet was acknowledged on CAN2. Without a node on CAN1, T6 stops before the fault and reports that no packet was acknowledged on CAN1.

**Procedure:**

1. Build and flash the EPS node with T6 on top of it (`eps_stm32f405@2.3.1` for a v2r3.1 board):
   ```bash
   west build -b eps_stm32f405 small-node/app -- -DOVERLAY_CONFIG="eps_node.conf;eps_t6.conf"
   west flash
   ```
2. Connect the two acknowledging nodes, reset the EPS and open its console.
3. After `CONFIG_ROCI_TEST_T6_SETTLE_S` (10 s), T6 sends a CSP ping to the peer address every 10 ms through the default route, and checks for 100 ms that CAN1 acknowledges them. The SBC logs these pings as packets on an unhandled port.
4. T6 drives STB of CAN1 high, logs the uptime, and from that moment records the first BUS_OFF of CAN1 from the CAN state change callback, the route switch to CAN2 and the first packet acknowledged on CAN2, sampling the route and the CAN2 transmit counter every 1 ms.
5. STB stays high for `CONFIG_ROCI_TEST_T6_WINDOW_MS` (2 s). With automatic bus-off recovery CAN1 leaves BUS_OFF after 128 occurrences of 11 recessive bits, a few milliseconds with the transceiver in standby, and falls back into BUS_OFF on its next attempt. T6 then releases STB for another window, so CAN1 can return to ERROR_ACTIVE. The route has to stay on CAN2 through both windows.
6. T6 logs each time, how many times CAN1 entered BUS_OFF, and `T6 PASS`, or `T6 FAIL:` with the first check that failed.
7. The EPS stays on CAN2 until reset, since failover is one-way (BAC-FSW-SDD-001 R11).

While STB is high the EPS node logs the CAN1 state it reads on each poll and raises the matching FDIR events; these are expected.

**Success criteria:** the first packet acknowledged on CAN2 within `CONFIG_ROCI_TEST_T6_TARGET_MS` (100 ms) of STB high, and the route on CAN2 from the switch to the end of both windows.

**Reading the times:** the EPS node reads the CAN1 state every `CONFIG_BAC_RAIL_MONITOR_INTERVAL_MS` (200 ms) and switches the route on a read that returns BUS_OFF, so the switch comes up to one poll after the BUS_OFF, and later when a read falls in a moment where CAN1 has recovered from it. The gap from the BUS_OFF to the switch is that detection latency. The gap from the switch to the first packet on CAN2 is bounded by the 10 ms ping period.

---

## 7. Monitoring and Verification

### 7.1 Serial Console

Connect to each node's serial console at 115200 baud:

```bash
# Linux
picocom -b 115200 /dev/ttyACM0   # Node A
picocom -b 115200 /dev/ttyACM1   # Node B
```

All tests produce structured log output with PASS/FAIL results.

### 7.2 Expected Results Summary

| Test | Success Criteria | Measurement |
|------|-----------------|-------------|
| T1 | 100/100 frames received | Frame count in UART log |
| T2 | 10/10 pings, RTT < 50 ms | RTT values in UART log |
| T3 | 10 min, 0 sequence gaps | Gap counter in UART log |
| T4 | 5/5 requests pass the checks | `ok` and `fail` counts in UART log |
| T5 | Resume within 1.5 s | CAN state transitions in UART log |
| T6 | First packet on CAN2 within 100 ms of STB high, route stays on CAN2 | Timeline in UART log |

### 7.3 Build Verification

All test configurations have been verified to compile successfully:

| Test | Flash Usage | RAM Usage |
|------|-------------|-----------|
| T1 | 52.8 KB (5.0%) | 21.1 KB (16.1%) |
| T2 | 53.8 KB (5.1%) | 22.3 KB (17.0%) |
| T3 | 55.8 KB (5.3%) | 23.5 KB (17.9%) |
| T4 | 53.8 KB (5.1%) | 22.8 KB (17.4%) |
| T5 | 57.0 KB (5.4%) | 25.2 KB (19.2%) |
| T6 | 103.1 KB (9.8%) | 50.3 KB (38.4%) |

Target: STM32F405RGT6 – 1 MB Flash, 128 KB SRAM, 64 KB CCM. The T6 row is the EPS node image with T6 on top (`eps_stm32f405`, `eps_node.conf;eps_t6.conf`); the other rows are the PoC images.

---

## Appendix A – File Structure

```
small-node/
├── west.yml                              # West manifest (Zephyr v3.7.1 + libcsp)
├── zephyr/
│   └── module.yml                        # Registers boards/ as custom board root
├── boards/
│   └── sparkfun/
│       └── micromod_stm32f405/           # Custom board definition
│           ├── board.yml
│           ├── board.cmake
│           ├── Kconfig.micromod_stm32f405
│           ├── Kconfig.defconfig
│           ├── micromod_stm32f405_defconfig
│           ├── micromod_stm32f405.dts
│           └── micromod_stm32f405-pinctrl.dtsi
├── app/                                  # PoC application
│   ├── CMakeLists.txt
│   ├── Kconfig
│   ├── prj.conf
│   ├── node_a.conf
│   ├── node_b.conf
│   └── src/
│       ├── main.c
│       ├── csp_setup.c/.h
│       ├── test_t1_can_raw.c/.h
│       ├── test_t2_csp_ping.c/.h
│       ├── test_t3_heartbeat.c/.h
│       ├── test_t4_fragmented.c/.h
│       ├── test_t5_bus_error.c/.h
│       ├── roci_t6.c/.h
│       └── services/
│           ├── heartbeat.c/.h
│           └── hk.c/.h
└── docs/
    ├── BAC-FSW-SDD-001.md
    ├── BAC-FSW-TN-001.md
    ├── BAC-FSW-TP-001.md                # This document
    └── BAC-FSW-QA-001.md                # Code quality and static analysis guide
```

---

## Appendix B – Kconfig Reference

### Test Selection

| Symbol | Description |
|--------|-------------|
| `BAC_TEST_T1` | T1: Raw CAN TX/RX |
| `BAC_TEST_T2` | T2: CSP Ping (requires LIBCSP) |
| `BAC_TEST_T3` | T3: Heartbeat (requires LIBCSP) |
| `BAC_TEST_T4` | T4: Fragmented HK (requires LIBCSP) |
| `BAC_TEST_T5` | T5: Bus Error Recovery (requires LIBCSP, selects CAN_MANUAL_RECOVERY_MODE) |

### T6

T6 is an option on top of the EPS node app (`BAC_NODE_EPS`), not a runtime mode.

| Symbol | Type | Default | Range | Description |
|--------|------|---------|-------|-------------|
| `ROCI_TEST_T6` | bool | n | – | Run T6 after the EPS node starts |
| `ROCI_TEST_T6_SETTLE_S` | int | 10 | 0-300 | Seconds after boot before T6 starts |
| `ROCI_TEST_T6_WINDOW_MS` | int | 2000 | 100-60000 | Time STB stays high, and the time after its release (ms) |
| `ROCI_TEST_T6_TARGET_MS` | int | 100 | 1-10000 | Failover time limit (ms) |

### Node Configuration

| Symbol | Type | Default | Range | Description |
|--------|------|---------|-------|-------------|
| `BAC_NODE_ADDRESS` | int | 2 | 1-30 | CSP node address |
| `BAC_PEER_ADDRESS` | int | 3 | 1-30 | CSP peer address |
| `BAC_NODE_ROLE_SERVER` | bool | y | – | Server (listener) role |
| `BAC_HEARTBEAT_INTERVAL_MS` | int | 500 | 100-5000 | Heartbeat interval (ms) |
| `BAC_HEARTBEAT_MISS_THRESHOLD` | int | 3 | 1-10 | Consecutive misses before loss |

---

## Appendix C – Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1.4 | 2026-12-24 | Gui (community) | Section 3.2: `west patch apply` after `west update` (#319). |
| 0.1.3 | 2026-12-07 | Gui (community) | Sections 5.2 and 6.6: a CSP send waits at most `CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS` for each CAN frame, so without a node acknowledging on CAN2 the EPS senders fail instead of waiting forever. |
| 0.1.2 | 2026-11-10 | Gui (community) | Section 2.3: keep JP803 open for the PoC images on the EPS main board, which never pulse WDI_EXT. |
| 0.1.1 | 2026-11-09 | Gui (community) | T6 procedure in section 6.6: the fault it covers, the nodes each bus needs, the timeline the EPS node logs and how to read it. T6 options in Appendix B. |
| 0.1.0 | 2026-02-28 | BAC Contributors | Initial draft – PoC test procedures, hardware setup, build instructions |
