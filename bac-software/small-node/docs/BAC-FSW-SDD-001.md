# Build a CubeSat – Flight Software Architecture

**Document ID:** BAC-FSW-SDD-001
**Version:** 0.4.13 (Draft)
**Date:** 2026-12-26
**Status:** Draft – Community Review
**License:** CC BY-SA 4.0

---

> **Implementation status (v0.4.0):** Much of this architecture has moved from design to implemented and (for the SBC and EPS) building cleanly. The EPS is now an active controller: the STM32F405 EPS firmware (Zephyr) implements power rail control, charger and load switch handling, a NOMINAL/SAFE state machine, autonomous FDIR, dual CAN failover, RTC and time distribution, power threshold alerts, telecommands, and parameter read, and it boots on the EPS Main Board v2r3. The SBC runs NASA F Prime with a CspBridge component bridging CSP to F Prime telemetry and commands. Items still marked [PLANNED] are genuinely not yet implemented; items now real are noted inline. Bench validation on the real EPS board is in progress, so behavior described here is verified in build and logic, not yet on orbit.

## Table of Contents

1. [Introduction](#1-introduction)
2. [System Overview](#2-system-overview)
3. [Node Architecture](#3-node-architecture)
4. [Operating Modes and State Machines](#4-operating-modes-and-state-machines)
5. [Communication Architecture](#5-communication-architecture)
6. [Command and Telemetry](#6-command-and-telemetry)
7. [Boot and Initialization](#7-boot-and-initialization)
8. [Timing and Scheduling](#8-timing-and-scheduling)
9. [Fault Detection, Isolation, and Recovery](#9-fault-detection-isolation-and-recovery)
10. [Testing and Simulation Strategy](#10-testing-and-simulation-strategy)
11. [Implementation Roadmap](#11-implementation-roadmap)
- [Appendix A – Housekeeping Parameter Catalog](#appendix-a--housekeeping-parameter-catalog)
- [Appendix B – Telecommand Catalog](#appendix-b--telecommand-catalog)
- [Appendix C – Reference Documents](#appendix-c--reference-documents)
- [Appendix D – Revision History](#appendix-d--revision-history)
- [Appendix E – Risks and Open Questions](#appendix-e--risks-and-open-questions)

---

## 1. Introduction

### 1.1 Purpose

This document defines the flight software architecture for the Build a CubeSat (BAC) project. It establishes node roles, operating modes, communication interfaces, fault management strategy, and testing approach for the CubeSat flight segment.

This document serves as the baseline for community-driven development. All design decisions are subject to review and refinement as hardware matures and the community contributes.

> **Dev Kit Configuration:** This document describes the architecture for the BAC Dev Kit v1 – a 2U form factor with 2× STM32F405 MCU nodes, 1× Raspberry Pi CM5 (serving as SBC), and 1× EPS controller. The Dev Kit configuration is intended for development and validation. Flight hardware configuration (node count, SBC selection, form factor) is TBD and may differ. Where the CM5 is described as the SBC, this reflects the Dev Kit v1 decision; flight SBC selection is an open architectural decision.

### 1.2 Scope

This architecture covers the onboard flight software for all nodes within the BAC CubeSat flight segment:

- Single Board Computer (SBC) on Raspberry Pi Compute Module 5 (Dev Kit v1; flight SBC TBD)
- Two Microcontroller Unit (MCU) nodes on STM32F405 (SparkFun MicroMod)
- Electrical Power System (EPS) controller on STM32

Items outside this scope are listed in Section 1.6.

### 1.3 Applicable Documents

| ID | Document | Source |
|----|----------|--------|
| AD-1 | CubeSat Design Specification Rev. 14.1 | CalPoly |
| AD-2 | ECSS-E-ST-70-41C – Packet Utilization Standard | ESA / ECSS |
| AD-3 | SpaceCAN Standard | LibreCube |
| AD-4 | CubeSat Space Protocol (CSP) v2.1 | libcsp |
| AD-5 | BAC Hardware Design – bac-hardware | BAC Project |
| AD-6 | BAC Structure Design – bac-structure | BAC Project |
| AD-7 | BAC Documentation – bac-docs | BAC Project |
| AD-8 | bacBus Pinout v4r2 (released 2026-04-21) | BAC Project |
| AD-9 | BAC-FSW-TN-001 – Communication Protocol Trade Study | BAC Project |

### 1.4 Definitions and Acronyms

| Term | Definition |
|------|------------|
| ADCS | Attitude Determination and Control System |
| bacBus | BAC custom M.2 Key-M based interconnect standard |
| C&DH | Command and Data Handling |
| CAN FD | Controller Area Network with Flexible Data-rate |
| CBOR | Concise Binary Object Representation (RFC 8949) |
| CCSDS | Consultative Committee for Space Data Systems |
| CDDL | Concise Data Definition Language (RFC 8610) |
| CM5 | Raspberry Pi Compute Module 5 |
| CSP | CubeSat Space Protocol |
| EPS | Electrical Power System |
| FDIR | Fault Detection, Isolation, and Recovery |
| GNSS | Global Navigation Satellite System |
| HK | Housekeeping |
| LEO | Low Earth Orbit |
| MCU | Microcontroller Unit |
| MPPT | Maximum Power Point Tracking |
| SBC | Single Board Computer |
| RTOS | Real-Time Operating System |
| SBC | Single Board Computer |
| SCET | Spacecraft Elapsed Time |
| SSP | SpaceCAN Service Protocol |
| TC | Telecommand |
| TM | Telemetry |
| WDT | Watchdog Timer |

### 1.5 Architectural Assumptions

This architecture relies on the following assumptions. Each must be validated before the first flight software baseline is accepted.

| # | Assumption | Status | Validation Path |
|---|-----------|--------|-----------------|
| A1 | CAN bus is the sole inter-node communication path (I2C is sensor-only) | Design decision | Bus topology review |
| A2 | EPS is the first node to power on and the last to power off | Requires active EPS [PLANNED] | EPS hardware design review |
| A3 | SBC (CM5) boots significantly slower than MCU nodes (~15-30 s vs ~1-2 s) | Expected from Linux vs Zephyr | Boot timing measurement (S3) |
| A4 | STM32F405 provides sufficient resources (1 MB flash, 192 KB RAM) for protocol stack + application | Likely sufficient for CSP/SpaceCAN | Memory budget analysis after protocol selection |
| A5 | MCP251863 SPI CAN controller is functional on CM5 Carrier Board (CM5 has no native CAN) | Untested on CM5 board | CAN loopback test (IT-01) on CM5 |
| A6 | MCU-1 and MCU-2 are separate carrier boards, each with one SparkFun MicroMod processor slot | Confirmed by hardware lead | Hardware schematic review |
| A7 | GNSS is available for most of the LEO orbit (acquisition time ~30-90 s after cold start) | Standard for LEO missions | On-orbit GNSS lock statistics |
| A8 | LoRa 868 MHz is viable for LEO uplink/downlink at the selected link budget | Requires link budget analysis | Link margin calculation + ground test |
| A9 | Total power budget supports all four nodes operating simultaneously in NOMINAL mode | Requires power budget analysis | EPS power budget document |
| A10 | Single bacBus (Bus A) with CAN_1/CAN_2 failover is acceptable for Dev Kit; dual bacBus (A+B) deferred to flight | Design decision | Risk acceptance |
| A11 | CM5 serves as the SBC for the Dev Kit v1 configuration; flight SBC selection is TBD | Dev Kit v1 decision | Flight SBC trade study |

### 1.6 Out of Scope

The following items are explicitly outside the scope of this architecture document:

- Ground segment software (ground station, mission control, cloud services)
- Payload-specific data processing algorithms (image compression, ML inference)
- RF link-layer protocols (LoRa modulation parameters, Notecard AT command sequences)
- Mechanical and structural design (handled by bac-structure)
- Thermal analysis and thermal control system design
- Radiation tolerance analysis and single-event effect mitigation
- Launch vehicle integration and deployment mechanism design
- Regulatory compliance (ITU frequency coordination, ITAR, debris mitigation)
- SatNOGS ground station network integration (format-agnostic; requires Kaitai Struct decoder definition)

---

## 2. System Overview

### 2.1 Mission Summary

The Build a CubeSat project develops a 2U CubeSat for Low Earth Orbit (LEO) deployment. The mission demonstrates a modular, open-source CubeSat platform with imaging payload capability.

| Parameter | Value |
|-----------|-------|
| Form Factor | 2U (227 x 100 x 100 mm) |
| Mass Budget | ≤ 2.66 kg (per CDS Rev. 14.1 for 2U) |
| Target Orbit | LEO |
| Launch Target | No later than 2035 |
| Primary Payload | Dual camera imaging (Raspberry Pi cameras) |
| Primary Comms | UHF LoRa (868 MHz, SF12, BW 125 kHz) |
| Secondary Comms | LTE (Blues Wireless Notecard) |
| Power | 2s2p 18650 battery pack, solar charging |
| Standard | CDS Rev. 14.1 compliant |

### 2.2 Hardware Configuration

The flight segment comprises four processing nodes interconnected via CAN bus through the bacBus interconnect system.

```mermaid
graph TD
    subgraph CubeSat["2U CubeSat"]
        SBC["SBC / CM5 / Linux / MCP251863 SPI"]
        MCU1["MCU-1 / STM32F405 / Zephyr / bxCAN + ATA6571"]
        MCU2["MCU-2 / STM32F405 / Zephyr / bxCAN + ATA6571"]
        EPS["EPS / STM32F405 / Zephyr / bxCAN + 2x TCAN334G"]
        CAN["CAN Bus - bacBus M.2 Key-M - Pinout v4r2"]
        I2C["I2C Bus - local sensors only (removed from bacBus in v4)"]

        SBC --- CAN
        MCU1 --- CAN
        MCU2 --- CAN
        EPS --- CAN
        SBC -.- I2C
        MCU1 -.- I2C
        MCU2 -.- I2C
        EPS -.- I2C
    end

    style SBC fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style MCU1 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style MCU2 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style EPS fill:#d9534f,stroke:#a33a37,color:#fff
    style CAN fill:#f0ad4e,stroke:#c77c25,color:#000
    style I2C fill:#f7e9c1,stroke:#c77c25,color:#000
```

**Node Hardware Summary:**

| Node | Processor | Carrier Board | CAN Interface | OS | Status |
|------|-----------|---------------|---------------|----|--------|
| SBC (Dev Kit v1) | Raspberry Pi CM5 | CM5 Carrier v1r1 | MCP251863T-H/SS (SPI CAN FD) | Linux | Released (known issues) |
| MCU-1 | STM32F405RGT6 (MicroMod) | MCU-1 Carrier (redesign pending) | bxCAN (native) + ATA6571 transceiver | Zephyr RTOS | Archived – redesign in progress |
| MCU-2 | STM32F405RGT6 (MicroMod) | MCU-2 Carrier (redesign pending) | bxCAN (native) + ATA6571 transceiver | Zephyr RTOS | Archived – redesign in progress |
| EPS | STM32F405RGT7 | EPS Main Board v2r3 | bxCAN (native) + 2× TCAN334G transceivers (CAN_1 + CAN_2) | Zephyr RTOS | In development – sample boards being tested |

> **Note:** MCU-1 and MCU-2 are separate carrier boards, each hosting a single SparkFun MicroMod processor slot. The MCU Carrier Board v1r1 (which hosted two slots on a single PCB) has been archived and is under redesign as separate boards. The EPS Main Board v2r3 (released 2026-05-20) integrates an STM32F405RGT7 controller, USB-C PD, a charger module, a buck regulator module, external watchdog (TPS3813K33), and on-board sensors (TMP1075 on I2C1; INA219 ×3 on I2C2 for charger/3V3/5V; ADS1115 ADC on I2C1 for battery voltage). The firmware target is `eps_stm32f405` and the application overlay is `eps_node.conf`. Sample boards are being characterised; flight qualification is not yet in scope. On the v2r3.1 sample boards the manual ADS1113 to ADS1115 rework (bac-hardware #41) is not reliable on every sample board: on some the part does not respond on the bus, so battery voltage over the ADC should be treated as unavailable there; v2r4 specifies the ADS1115 directly. The previous EPS Main Board v1r1 was a passive power distribution board with no microcontroller and is superseded by v2r3.

### 2.3 Interconnect Topology

All inter-node communication uses the bacBus system – a custom interconnect standard based on the M.2 Key-M mechanical form factor with a project-specific pinout (v4r2, released 2026-04-21).

**bacBus v4r2 Signal Allocation (flight software relevant):**

| Signal | Pins | Description |
|--------|------|-------------|
| CAN_1_L / CAN_1_H | 1, 2 | Primary CAN bus (500 kbps, inter-node communication) |
| CAN_2_L / CAN_2_H | 5, 6 | Redundant CAN bus (automatic failover) |
| EPS_OK | 9 | EPS status – high when main rails stable. In SAFE a 5V_MAIN that is off does not count (section 3.5) |
| SYNC_PULSE | 10 | System-wide timing reference (OBC output, 0.1–1 Hz) |
| SAFE_MODE | 11 | High = enter safe mode, shut down non-essential functions. EPS output (PC5), low at boot, and nothing raises it yet |
| 3V3_BKP_EN | 12 | Backup power enable (OBC output) |
| HDRM_EN | 13 | Hold-down release enable, driven low by the EPS until its delay is defined |
| RF_EN | 14 | RF subsystem enable, driven by the EPS: low until 45 min of EPS uptime, and low while a command forces it |
| PAYLOAD_EN | 15 | Payload operations enable (per bus). On the v2r2 carrier it switches the 5 V of the CM5. On bus A it is EPS output PD2, high at boot for CM5-as-OBC (default), low with `CONFIG_ROCI_CM5_AS_PAYLOAD=y` |
| 3V3_MAIN | 24–29 | Regulated 3.3V (3A per bus, enabled after EPS boot) |
| 3V3_BKP | 35 | Always-on backup 3.3V (EPS bootstrap) |
| VBAT | 38–41 | Raw battery voltage (2A per bus, power delivery) |
| RBF | 44 | Remove Before Flight safety inhibit |
| DEPLOY_SW_1 | 45 | Deployment switch group 1 |
| DEPLOY_SW_2 | 46 | Deployment switch group 2 (redundant) |
| 5V_MAIN | 64–67 | Regulated 5V (2A per bus, enabled after EPS boot) |
| GPIO 1–16 | 16–23, 50–57 | User-defined GPIO (per bus) |

> **Pin order changed in v4r2.** The low line comes first: pin 1 is CAN_1_L
> and pin 2 is CAN_1_H, pin 5 is CAN_2_L and pin 6 is CAN_2_H. A harness or
> breakout built against the v4r1 order has H and L swapped, which presents as
> a transmitter whose error counter climbs while the analyzer sees no traffic.

> **Key change in v4:** I2C and SPI have been **removed** from the bacBus interconnect. All inter-node communication uses CAN exclusively. I2C on each node is local only (on-board sensors). The Dev Kit uses bacBus A only; failover occurs between CAN_1 and CAN_2 on the same bacBus. bacBus B is present on the EPS as a pass-through but is not actively used in the Dev Kit.

**Physical Topology:**

```mermaid
graph LR
    T1["120 Ohm"]
    EPS["EPS Board"]
    IC1["bacBus"]
    MCU1["MCU-1 Carrier Board"]
    IC2["bacBus"]
    MCU2["MCU-2 Carrier Board"]
    IC3["bacBus"]
    CM5["CM5 Carrier Board"]
    T2["120 Ohm"]

    T1 --- EPS
    EPS ---|CAN + I2C + Power| IC1
    IC1 --- MCU1
    MCU1 ---|CAN + I2C + Power| IC2
    IC2 --- MCU2
    MCU2 ---|CAN + I2C + Power| IC3
    IC3 --- CM5
    CM5 --- T2

    style EPS fill:#d9534f,stroke:#a33a37,color:#fff
    style MCU1 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style MCU2 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style CM5 fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style IC1 fill:#f0ad4e,stroke:#c77c25,color:#000
    style IC2 fill:#f0ad4e,stroke:#c77c25,color:#000
    style IC3 fill:#f0ad4e,stroke:#c77c25,color:#000
    style T1 fill:#eee,stroke:#999,color:#666
    style T2 fill:#eee,stroke:#999,color:#666
```

> **Note:** MCU-1 and MCU-2 are separate carrier boards, each with one SparkFun MicroMod processor slot. The four boards are stacked in the 2U structure and interconnected via bacBus PCBs. CAN bus termination (120 ohm) is placed at each end of the stacked bus (EPS and CM5 ends).

Each bacBus interconnect PCB bridges the gap between stacked boards. Maximum bus length is approximately 450 mm for a 4U configuration.

### 2.4 Software Stack Overview

```mermaid
graph TD
    subgraph APP["APPLICATION LAYER"]
        CDH["C and DH / Mission / Payload"]
        ADCS["ADCS / Sensors / Actuators"]
        COMMS["Comms / Radio / GNSS"]
        PWR["Power Mgmt / Battery"]
    end

    subgraph SVC["SERVICE LAYER"]
        SVC1["Heartbeat / Time Sync / Housekeeping / Parameter Mgmt"]
        SVC2["TC-TM / FDIR / Mode Mgmt / Logging"]
    end

    subgraph COM["COMMUNICATION LAYER"]
        COM1["CAN Protocol: SpaceCAN or CSP"]
        COM2["Packet Fragmentation / Message Framing / Addressing"]
    end

    subgraph HAL["HARDWARE ABSTRACTION LAYER"]
        HAL1["CAN Driver / I2C / SPI / UART / GPIO / ADC / Timer"]
    end

    subgraph OS["OPERATING SYSTEM"]
        LINUX["Linux - CM5 SBC"]
        ZEPHYR["Zephyr RTOS - MCU-1 / MCU-2 / EPS"]
    end

    subgraph HW["HARDWARE"]
        HW1["CM5 + MCP251863 SPI CAN FD"]
        HW2["STM32F405 + bxCAN native + ATA6571"]
    end

    APP --> SVC --> COM --> HAL --> OS --> HW

    style APP fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style SVC fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style COM fill:#f0ad4e,stroke:#c77c25,color:#000
    style HAL fill:#d9534f,stroke:#a33a37,color:#fff
    style OS fill:#8e6bb5,stroke:#5e3d85,color:#fff
    style HW fill:#555,stroke:#333,color:#fff
```

### 2.5 Lessons from Previous Architecture

The habSat-25.1 test flight (July 2025) used a MicroPython/Python architecture with three independent nodes. Key findings that inform this architecture:

| Finding | Impact on New Architecture |
|---------|---------------------------|
| No inter-node communication existed (each node used cloud as relay) | CAN bus is the primary driver for the new architecture |
| LoRa payload limited to 3 bytes due to driver bug | Proper CAN-to-radio gateway with validated framing required |
| FRAM logging failed due to SPI/UART pin conflicts | Hardware abstraction must account for peripheral conflicts |
| RTC timestamps unreliable when GPS had no fix | Time distribution via CAN ensures consistent timestamps |
| Only SBC had flight phase awareness | System-level mode management distributed via CAN |
| IMU and current sensors did not record data | Hardware validation required before flight software integration |

---

## 3. Node Architecture

### 3.1 Node Identification

Each node on the CAN bus is assigned a unique CSP address. Address 0 is reserved by libcsp for internal routing and cannot be used. The EPS receives the lowest assignable address (1) because it is the one node present in every configuration of the stack, which makes it the fixed point the rest of the scheme is relative to. These addresses are defined in `shared/include/bac/node_ids.h`.

| CSP Address | Node | Rationale |
|-------------|------|-----------|
| 1 | EPS | Power and safety authority; present in every configuration (firmware implemented on EPS Main Board v2r3; bench validation in progress) |
| 8 | MCU-1 | Primary MCU subsystem, small node band |
| 9 | MCU-2 | Secondary MCU subsystem, small node band |
| 24 | SBC (CM5) | Large node band |
| 40 | GND | Ground station (via radio link) |

For the Dev Kit the SBC holds the OBC role. The OBC is a role, not a node: small nodes bind to it only through `CONFIG_BAC_PEER_ADDRESS`, so moving the role changes their configuration, not their code.

> **Note:** The Hybrid protocol decision (CSP transport + SpaceCAN services, per BAC-FSW-TN-001 v0.2.1) uses CSP addressing. CSP address 0 is reserved and cannot be assigned to nodes. Address 1 is the EPS: the EPS Main Board v2r3 (STM32F405RGT7) runs the EPS node firmware at CSP address 1 and is on the bench. The "no CAN hardware yet" caveat applies to the SBC dev board (a stock CM4 IO board with no MCP251863), not to the EPS, so the SBC-to-EPS CAN path only exercises on the real BAC carrier.

### 3.2 SBC – Single Board Computer (CM5) [Dev Kit v1]

**Role:** Central command authority, mission scheduler, payload operator, ground link manager, time authority.

> **Dev Kit v1 Decision:** The Raspberry Pi CM5 serves as the SBC in the Dev Kit configuration. The CM5 was originally intended as a payload computer; its role as the central SBC is a Dev Kit v1 decision to enable early software development. Flight SBC selection is an open architectural decision – the CM5 may not be suitable as the permanent SBC due to power constraints (CM5 cannot run from the 3V3_BKP LDO rail and requires MAIN power rails to be active). See Assumption A11.

**Responsibilities:**

| Category | Function |
|----------|----------|
| Command & Data Handling | Receive ground telecommands, dispatch to subsystems, aggregate telemetry |
| Mission Scheduling | Execute time-tagged command sequences, manage operating modes |
| Payload Operation | Control dual cameras (image capture, video), manage onboard storage |
| Ground Link Management | Coordinate downlink/uplink sessions via MCU-1 (LoRa) or MCU-2 (LTE) |
| Time Authority | Maintain spacecraft reference clock, distribute time to all nodes |
| FDIR Coordination | Monitor node health via housekeeping, initiate recovery actions |
| Data Storage | Store housekeeping logs, payload data, command history |

**Flight Software Framework:** The SBC runs NASA F Prime (deployment `BacSbc`). A custom `CspBridge` active component bridges CAN/CSP to F Prime: a child task blocks on `csp_accept()` for inbound packets, a router task pumps `csp_route_work()`, and outbound F Prime commands are forwarded to CSP destinations via libcsp. It opens SocketCAN at 500 kbps (MCP251863) as CSP node 24, routes inbound packets by destination port (heartbeat, HK, FDIR, power alert), and decodes the 64-byte MCU housekeeping packet into one `NodeHk` telemetry channel per source node (mcu1Hk, mcu2Hk, epsHk); a `NODE_LOST` FDIR event is defined for lost heartbeat contact but is not yet emitted. Alongside it run the standard F Prime command and data handling, CCSDS comms, file uplink/downlink, and data-products services across three rate groups. The `HkCollector` (carrier sensors) and `CamCapture` (imaging) application components are covered in their own sections.

**Hardware Interfaces (CM5 Carrier Board v1r1):**

| Interface | Controller | Connected To |
|-----------|-----------|--------------|
| CAN FD | MCP251863T-H/SS via SPI | bacBus (all nodes) |
| I2C | CM5 native | BNO086 IMU, 2x INA260 current sensors |
| CSI-2 (x2) | CM5 native | Dual cameras (IMX708) |
| USB-C | CM5 native | Debug, data transfer |
| Ethernet | CM5 native (PicoBlade) | Development / test |
| M.2 PCIe | CM5 native (Key-E/A+E) | Expansion (untested) |

**Known Hardware Issues (v1r1):**
- BNO086 IMU not functional (suspected clock issue)
- Ethernet and M.2 slot untested
- CAN bus untested on this board
- No onboard 3.3V supply for PCIe slot

**SBC Application Components:**

| Component | Function | Status |
|-----------|----------|--------|
| HkCollector | Reads the BNO086 IMU rotation vector (quaternion) over SHTP / SH-2 on SPI1, and the CM5's CPU temperature from thermal zone 0 (`cpuTemp`, tenths of a degree), and publishes them as F Prime telemetry; the v2 carrier has no power monitor of its own | BNO086 rotation-vector read implemented and tested against a simulated part, the CPU temperature against a zone of the tests. `imuTemp` is reserved (the SH-2 rotation-vector report carries no ambient temperature). The reads on the v2 carrier are a hardware-validation item (the dev board has no BNO086). |
| CamCapture | Dual CSI camera control (capture, set-camera) modeled around libcamera | Modeled (component, commands, telemetry, dual Primary/Secondary cameras), but the libcamera initialization and capture sequence are not yet implemented (scaffold). |

### 3.3 MCU-1 – Microcontroller Unit 1

**Role:** Primary radio communications and navigation subsystem.

The optional Rocinante stream-forwarding implementation is enabled by
`ROCI_RADIO_FORWARD` in the normal radio-node app; it is off by default.
It connects a source-filtered CSP client to bounded LoRa TX/RX queues, with
framing, fragmentation, acknowledgements, retries and duplicate rejection.
CSP port 19 is allocated to this service; the v1 stream format remains
provisional. CSP stays on bacBus: the radio carries an opaque stream, not CSP
packets. Ground CSP addresses 40–43 remain for ground-side tools. The production
F Prime radio transport of BAC-SBC-TN-002 remains a follow-up; this PR uses a
test adapter at the SBC. This does not replace the encoding design in section
6.3. Queue acceptance,
peer delivery and application execution remain separate observations.
[BAC-FSW-SUM-002 section 7.2](BAC-FSW-SUM-002.md#72-radio-forwarding-and-gds-e2e)
describes its limits and the shared-CAN/GDS simulation. The radio air profile
(#207), operational cease-emission policy (#226), authenticated transport and
hardware validation remain separate.

> **Note:** MCU role assignments are preliminary and based on the habSat-25.1 test flight configuration. The community may reassign roles as the orbital architecture matures.

**Responsibilities:**

| Category | Function |
|----------|----------|
| LoRa Communications | Manage SX1276 transceiver for UHF telemetry downlink (868 MHz) |
| GNSS Navigation | Acquire and process GNSS position, velocity, and time |
| Telemetry Encoding | Encode housekeeping and payload data for RF downlink |
| Sensor Acquisition | Read local sensors (IMU, current sensors, temperature) |
| Time Backup | Maintain DS3231 RTC as secondary time source |

**Hardware Interfaces (MCU Carrier Board – redesign pending):**

| Interface | Controller | Connected To |
|-----------|-----------|--------------|
| CAN | bxCAN (STM32 native) + ATA6571 transceiver | bacBus (all nodes) |
| SPI | STM32F405 native | SX1276 LoRa transceiver |
| UART | STM32F405 native | GNSS receiver |
| I2C | STM32F405 native | BNO086 IMU, 2x INA260, DS3231 RTC |
| SPI | STM32F405 native | FRAM (16 kbit) |

### 3.4 MCU-2 – Microcontroller Unit 2

**Role:** Secondary communications and telemetry subsystem.

**Responsibilities:**

| Category | Function |
|----------|----------|
| LTE Communications | Manage Blues Wireless Notecard for cellular telemetry |
| Backup Navigation | Notecard built-in GNSS as redundant position source |
| Sensor Acquisition | Read local sensors (IMU, current sensors, temperature) |
| Telemetry Relay | Forward telemetry to cloud/ground via cellular link |

**Hardware Interfaces:** Identical to MCU-1 except UART is connected to Blues Wireless Notecard instead of a standalone GNSS receiver.

### 3.5 EPS – Electrical Power System

**Role:** Power authority, battery management, power distribution, autonomous protection, system watchdog.

> **Note:** The active EPS controller is implemented. The EPS Main Board v2r3 (STM32F405RGT7) runs the `eps_node` Zephyr firmware (board target `eps_stm32f405`); the software is ready and hardware testing is in progress. Items below that remain design-only (MPPT, inter-node power cycling) are marked [PLANNED].

**Responsibilities:**

| Category | Function | Status |
|----------|----------|--------|
| Power Distribution | Drive the regulator enables (VREG_1 = 5V, VREG_2 = 3V3) and 3V3_BKP with a PGOOD-gated power-up sequence; per-rail enable/disable by command. PGOOD (open drain, 100k pull-ups on the main board) counts only with the rail enabled and `CONFIG_ROCI_RAIL_PGOOD_BLANK_MS` (5 ms) after its enable edge; PGOOD high while the rail's INA219 reads under half the nominal voltage on two readings in a row raises FDIR 0x10/0x0004 (regulator module missing or PGOOD stuck high) | Implemented |
| Battery Management | Monitor battery voltage (ADS1115), charger and rail current/voltage (INA219), and temperature (TMP1075); enable/disable the BQ25306 charger | Implemented (monitor + charger enable) |
| Autonomous Protection | NOMINAL/SAFE state machine; edge-triggered power threshold alerts (UV/OV/OC/OT) on the power-alert port; autonomous rail-loss recovery then local safing | Implemented |
| Solar Charging | Manage MPPT for solar panel strings | [PLANNED] (flight; dev kit uses the BQ25306 charger module) |
| System Watchdog | Kick the external TPS3813K33 watchdog (WDI on PC13); raise FDIR on CAN bus faults | Implemented (local kick + FDIR); node power-cycling of others is SBC-coordinated [PLANNED] |
| Deployment Control | Load switch is gated by the deployment-switch inhibit hardware; firmware drives the load-switch diagnostics only | Implemented (diag enable); inhibit is hardware |
| Time and Telemetry | RTC on the LSE crystal with backup battery, brought up with a 3 s LSE timeout and an LSI fallback and left running across resets, straight on the LSI when a kept LSE does not run and with an LSI time taken as lost after a power-on or brown-out reset (`roci_rtc`), time distribution listener, periodic 64-byte HK packet and HK responder, telecommands, read-only parameter read | Implemented |

**Power Distribution Architecture:**

```mermaid
graph TD
    BAT["Battery Pack 2s2p 18650 LG MJ1 - 7.4V nominal"]
    CHG["Solar Charger - BQ25306 dev kit / MPPT flight - solar input"]
    LDO["LDO Regulator"]
    BKP["3V3_BKP - always on when battery connected"]
    EPSMCU["EPS MCU - powered from 3V3_BKP"]
    BUCK["TPSM5D1806 Buck Module - enabled by EPS MCU"]
    R5V["5V_MAIN at 4A"]
    R3V3["3V3_MAIN at 4A"]
    BUS5["bacBus 5V_MAIN rail - MCU-1, MCU-2, CM5"]
    BUS3["bacBus 3V3_MAIN rail - MCU-1, MCU-2, CM5"]

    CHG --> BAT
    BAT --> LDO --> BKP --> EPSMCU
    EPSMCU -.->|enable| BUCK
    BAT --> BUCK
    BUCK --> R5V --> BUS5
    BUCK --> R3V3 --> BUS3

    style BAT fill:#f0ad4e,stroke:#c77c25,color:#000
    style CHG fill:#5bc0de,stroke:#31b0d5,color:#000
    style LDO fill:#8e6bb5,stroke:#5e3d85,color:#fff
    style BKP fill:#8e6bb5,stroke:#5e3d85,color:#fff
    style EPSMCU fill:#d9534f,stroke:#a33a37,color:#fff
    style BUCK fill:#5bc0de,stroke:#31b0d5,color:#000
    style R5V fill:#d9534f,stroke:#a33a37,color:#fff
    style R3V3 fill:#f0ad4e,stroke:#c77c25,color:#000
    style BUS5 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style BUS3 fill:#5ba55b,stroke:#3a7a3a,color:#fff
```

> **Power Sequencing:** When the battery is connected, the LDO regulator produces 3V3_BKP immediately. The EPS MCU boots from 3V3_BKP, initializes its watchdog and CAN bus, and then enables the TPSM5D1806 buck converter to produce 5V_MAIN and 3V3_MAIN. All other nodes (MCU-1, MCU-2, CM5) require MAIN rails to operate. In SAFE mode 3V3_MAIN stays on. 5V_MAIN stays on while the CM5 is the OBC, because the CM5 runs from it, and goes off when the CM5 is a payload (`CONFIG_ROCI_CM5_AS_PAYLOAD=y`). A 5V_MAIN that failed goes off in both cases. A CM5 that is the OBC then stays off until the EPS is reset, unless USB C powers it. EPS_OK is high while both MAIN rails report power good, and in SAFE a 5V_MAIN that is off does not count. When 3V3_MAIN fails, EPS_OK stays low and a CM5 that is the OBC stays on.

**Hardware Interfaces (planned):**

| Interface | Controller | Connected To |
|-----------|-----------|--------------|
| CAN | bxCAN (STM32F405 native) + 2x TCAN334G transceivers | bacBus (CAN_1 + CAN_2) |
| ADC | STM32 native | Battery voltage, solar panel voltage |
| I2C | STM32 native | INA260 current sensors, temperature sensors |
| GPIO | STM32 native | Power switches, deployment switches, RBF |

### 3.6 Node Interface Matrix

This matrix defines data flows between nodes. Entries indicate the type of data exchanged.

| Source / Destination | SBC | MCU-1 | MCU-2 | EPS |
|----------------------|-----|-------|-------|-----|
| **SBC** | – | TC, Time, SYNC | TC, Time, SYNC | TC, Time, SYNC |
| **MCU-1** | TM, HK, GNSS, RF status | – | (via SBC or direct*) | (via SBC or direct*) |
| **MCU-2** | TM, HK, Cell status | (via SBC or direct*) | – | (via SBC or direct*) |
| **EPS** | HK, Power alerts | (via SBC or direct*) | (via SBC or direct*) | – |

> *Direct node-to-node communication is available only with CSP (peer-to-peer). With SpaceCAN (controller/responder), all data routes through the SBC. See AD-9 for protocol selection details.

### 3.7 Node Responsibility Matrix

This matrix clarifies which node is responsible for each key function. Where boundaries between SBC and MCU nodes could be ambiguous, the "Notes" column explains the division.

> **Note:** In this table, "SBC" refers to the CM5 in the Dev Kit v1 configuration. For flight, the SBC selection is TBD (see Assumption A11). Functions assigned to the SBC may be redistributed depending on the flight SBC choice.

| Function | Responsible Node | Notes |
|----------|-----------------|-------|
| Time authority (reference clock) | SBC | SBC maintains and distributes spacecraft time |
| GNSS time acquisition | MCU-1 (primary), MCU-2 (backup) | MCU acquires GNSS PVT and sends to SBC via CAN |
| RTC holdover | MCU-1, MCU-2 | DS3231 RTC is on MCU carrier boards, not on SBC |
| Time distribution | SBC | SBC sends a time frame to each node |
| Telemetry encoding for RF | SBC | SBC aggregates HK and encodes CBOR for downlink |
| RF transmission (LoRa) | MCU-1 | MCU-1 operates SX1276 transceiver on SBC command |
| RF transmission (LTE) | MCU-2 | MCU-2 operates Notecard on SBC command |
| Telecommand validation | SBC | SBC validates and dispatches all ground commands |
| System mode management | SBC | SBC decides mode transitions based on state and commands |
| Autonomous power protection | EPS [PLANNED] | EPS forces SAFE/LOW_POWER on critical power conditions |
| Node power cycling (FDIR L2) | EPS [PLANNED] on SBC request | SBC decides which node to cycle; EPS executes |
| Heartbeat (boot phase) | EPS [PLANNED] | EPS sends a bootstrap heartbeat until the OBC is ready |
| Heartbeat (nominal phase) | OBC [PLANNED] | OBC adds its heartbeat to the nodes; nodes keep sending theirs to the OBC |
| Sensor data acquisition | Each node locally | Each node reads its own I2C/SPI sensors |
| Housekeeping assembly | Each node locally | Each node formats its own HK report |
| Housekeeping collection | SBC | SBC polls or receives HK from all nodes via CAN |

---

## 4. Operating Modes and State Machines

### 4.1 System-Level Modes

The CubeSat operates in one of the following system-level modes. The SBC is responsible for managing mode transitions. The EPS can autonomously force transitions to SAFE or LOW_POWER when power conditions require it **[PLANNED – requires active EPS controller]**.

| Mode | Description | Active Subsystems | Power Profile |
|------|-------------|-------------------|---------------|
| **BOOT** | System initialization after power-on or reset | EPS, then sequential node startup | Minimal |
| **SAFE** | Minimum operations; default after deployment or critical fault | EPS (3V3_BKP and 3V3_MAIN on, 5V_MAIN as in section 3.5) | Low |
| **DETUMBLE** | Post-deployment attitude stabilization (ADCS actuators TBD) | EPS, SBC, ADCS | Low-Medium |
| **COMMISSIONING** | Post-deployment checkout and subsystem calibration | All subsystems, reduced duty cycle | Medium |
| **NOMINAL** | Standard orbital operations | All subsystems, normal duty cycle | Medium |
| **PAYLOAD** | Active payload operations (imaging, data collection) | All subsystems, cameras active | High |
| **LOW_POWER** | Battery conservation during eclipse or degraded power | EPS, SBC (reduced), Comms (beacon) | Minimal |
| **GROUND_CONTACT** | Active uplink/downlink session with ground station | All subsystems, radio TX active | High |

### 4.2 System Mode State Machine

```mermaid
stateDiagram-v2
    [*] --> BOOT : Power On

    BOOT --> SAFE : All nodes initialized

    SAFE --> DETUMBLE : Ground cmd (deployment active)
    SAFE --> NOMINAL : Ground cmd (no faults)

    DETUMBLE --> COMMISSIONING : Attitude rates below threshold

    COMMISSIONING --> NOMINAL : Ground cmd (checkout complete)

    NOMINAL --> PAYLOAD : Ground cmd / schedule
    NOMINAL --> GROUND_CONTACT : GS in range
    NOMINAL --> LOW_POWER : Battery below V_low

    PAYLOAD --> NOMINAL : Sequence complete / timeout
    GROUND_CONTACT --> NOMINAL : Pass complete / link lost
    LOW_POWER --> NOMINAL : Battery above V_recovery

    DETUMBLE --> SAFE : Critical fault
    COMMISSIONING --> SAFE : Critical fault
    NOMINAL --> SAFE : Critical fault / ground cmd
    PAYLOAD --> SAFE : Critical fault
    GROUND_CONTACT --> SAFE : Critical fault
    LOW_POWER --> SAFE : Critical fault
```

### 4.3 Mode Transition Rules

| # | From | To | Trigger | Guard Condition |
|---|------|----|---------|-----------------|
| T1 | – | BOOT | Power on or system reset | Always |
| T2 | BOOT | SAFE | Boot sequence complete | All nodes report ready |
| T3 | SAFE | DETUMBLE | Ground command | Deployment switches active |
| T4 | SAFE | NOMINAL | Ground command | No critical faults active |
| T5 | DETUMBLE | COMMISSIONING | Automatic | Attitude rates below threshold |
| T6 | COMMISSIONING | NOMINAL | Ground command | All checkout items pass |
| T7 | NOMINAL | PAYLOAD | Ground command or schedule | Power sufficient, attitude stable |
| T8 | NOMINAL | GROUND_CONTACT | Automatic | Ground station in range, link established |
| T9 | NOMINAL | LOW_POWER | EPS alert | Battery voltage below V_low threshold |
| T10 | PAYLOAD | NOMINAL | Automatic | Payload sequence complete or timeout |
| T11 | GROUND_CONTACT | NOMINAL | Automatic | Pass complete, link lost, or timeout |
| T12 | LOW_POWER | NOMINAL | EPS report | Battery voltage above V_recovery threshold |
| T13 | Any | SAFE | Critical fault or ground command | Watchdog timeout, SBC command, or ground override |

### 4.4 Node-Level State Machine

Each individual node follows a common state machine independent of the system-level mode.

```mermaid
stateDiagram-v2
    [*] --> OFF

    OFF --> BOOT : Power applied

    BOOT --> IDLE : Init complete
    BOOT --> ERROR : Init failed

    IDLE --> ACTIVE : Activated by SBC
    ACTIVE --> IDLE : Deactivated

    ACTIVE --> ERROR : Fault detected
    IDLE --> ERROR : Fault detected

    ERROR --> IDLE : Recovery successful
    ERROR --> BOOT : Software reset (L1)

    note right of ERROR : Report fault to SBC
    note right of IDLE : Respond to heartbeat, report HK on request
    note right of ACTIVE : Execute tasks, report telemetry
```

**Node State Definitions:**

| State | Description | Behavior |
|-------|-------------|----------|
| **OFF** | No power applied | No activity |
| **BOOT** | Hardware initialization, self-test | Configure peripherals, join CAN bus, run POST, report to SBC |
| **IDLE** | Initialized, awaiting activation | Respond to heartbeat, report HK on request, minimal power |
| **ACTIVE** | Performing assigned functions | Execute application tasks, report telemetry, process commands |
| **ERROR** | Fault detected, attempting recovery | Log fault, attempt local recovery, report fault to SBC |

---

## 5. Communication Architecture

### 5.1 Physical Layer

| Parameter | Value |
|-----------|-------|
| Bus Standard | CAN 2.0B (29-bit extended ID) – CSP CFP v2 |
| CAN Interface (CM5) | MCP251863T-H/SS (SPI CAN FD controller with integrated transceiver) |
| CAN Interface (MCU-1, MCU-2) | bxCAN (STM32F405 native) + ATA6571 transceiver |
| CAN Interface (EPS) | bxCAN (STM32F405 native) + 2x TCAN334G transceivers (CAN_1 + CAN_2) |
| Bit Rate | 500 kbps nominal (to be validated on hardware) |
| Termination | 120 ohm at each end of the stacked bus |
| Topology | Linear bus via bacBus M.2 interconnects |
| Redundancy | CAN_1 + CAN_2 per bacBus (failover within same bacBus); bacBus B pass-through on EPS (Dev Kit: bacBus A only) |
| Max Bus Length | ~450 mm (4U stack maximum) |

> **Note:** The MCP251863 (SPI CAN FD controller with integrated transceiver) is used only on the CM5, which has no native CAN peripheral. MCU-1 and MCU-2 use the STM32 native bxCAN controller with an ATA6571 CAN transceiver; the EPS uses the same controller with two TCAN334G transceivers, one per bacBus CAN bus. The hybrid protocol (AD-9) uses CSP over CAN 2.0B with 29-bit extended IDs (CFP v2).

### 5.2 Protocol Requirements

The following requirements derive from the mission architecture and inform the protocol selection documented in AD-9.

| ID | Requirement | Priority |
|----|-------------|----------|
| COM-01 | The protocol shall support at least 4 nodes on a single CAN bus | Mandatory |
| COM-02 | The protocol shall provide heartbeat-based node health monitoring | Mandatory |
| COM-03 | The protocol shall support time distribution from SBC to all nodes | Mandatory |
| COM-04 | The protocol shall support periodic housekeeping data collection | Mandatory |
| COM-05 | The protocol shall support telecommand dispatch from SBC to nodes | Mandatory |
| COM-06 | The protocol shall support message fragmentation for payloads exceeding 8 bytes | Mandatory |
| COM-07 | The protocol shall support dual-bus redundancy with automatic failover | Desired |
| COM-08 | The protocol shall have existing Zephyr RTOS support or a documented porting path | Desired |
| COM-09 | The protocol shall allow EPS to broadcast power alerts to all nodes | Desired |
| COM-10 | The protocol should minimize implementation complexity | Desired |

### 5.3 Message Categories

| Category | Direction | Frequency | CAN Priority | Description |
|----------|-----------|-----------|--------------|-------------|
| **Heartbeat** | Node -> OBC (implemented, unicast); OBC -> nodes [PLANNED] | 2 Hz (500 ms) | Highest | Node liveness; OBC loss detection for bus failover |
| **SYNC** | SBC -> Node | 0.2-1 Hz | High | Trigger synchronized measurements |
| **Time** | SBC -> Node | 1 Hz | High | SCET / UTC time distribution |
| **Telecommand** | SBC -> Node | On demand | Medium | Command execution requests |
| **Telemetry** | Node -> SBC | Periodic or on request | Medium | Housekeeping parameter reports |
| **Alert** | Node -> SBC | On event | High | Fault notification, power warning |
| **Acknowledgment** | Node -> SBC | Per telecommand | Medium | Command acceptance / execution status |
| **Data Transfer** | Node <-> SBC | On demand | Low | Large data blocks (fragmented) |

The heartbeat carries two purposes under one name. Node to OBC is unicast and implemented, with one consumer: the OBC tracks node liveness. OBC to nodes is what lets a node detect a lost OBC and fail over the bus. That direction is one-to-many, since with unicast MCU-1 cannot hear MCU-2 and no node sees the bus beyond its own link, so it waits for broadcast reception on the Zephyr nodes (issue #125).

SYNC is per-node unicast: across N nodes the k-th trigger leaves the OBC after the k - 1 before it, each one CAN frame (at most about 0.32 ms of bus time at 500 kbit/s, for a full extended frame with worst-case bit stuffing) plus the command dispatch between them, so SYNC aligns housekeeping to within one dispatch cycle per node rather than to a common instant, which is what the SYNC_PULSE line (bacBus pin 10) is for.

**CSP Application Port Allocation:**

CSP application traffic uses fixed destination ports (defined in `shared/include/bac/csp_ports.h`). Ports 0 to 7 are reserved by libcsp and the project, 8 to 18 are BAC application services, 19 to 25 are BAC platform services, and 26 to 31 are reserved for missions/users and will not be allocated by the BAC platform. Port 19 is allocated to radio stream forwarding and port 20 is reserved for the node-status service of #279; its packet is not implemented here.

Broadcast is defined by CFP2 at address `0x3FFF` and is reserved rather than in use. Both node types receive it: the large node's SocketCAN driver installs a filter for it, and the Zephyr nodes add a second CAN filter for `0x3FFF` next to the driver's exact-match one, on each CAN interface, feeding a shadow CSP interface with its own fragment buffers and RX thread (`CONFIG_ROCI_CSP_BROADCAST_RX`). A broadcast is delivered as addressed to the receiving node. The firmware still refuses to send one, since no BAC service uses broadcast yet. Tracked in issue #125.

| Port | Name | Direction | Purpose |
|------|------|-----------|---------|
| 8 | HEARTBEAT | EPS -> OBC | Node-alive, unicast |
| 9 | SYNC | SBC -> node | Synchronized-measurement trigger (EPS publishes a fresh HK snapshot) |
| 10 | TIME | SBC -> node | Time distribution (sets the node RTC) |
| 11 | HK | request / reply | Housekeeping (64-byte `bac_mcu_hk_pkt`) |
| 12 | CMD | ground -> SBC -> node | Telecommand, with an acked response |
| 13 | PARAM | SBC <-> node | Read-only parameter read (configuration constants) |
| 14 | FUNC | SBC -> node | Function call |
| 15 | VERIFY | node -> SBC | Verification report |
| 16 | PWR_ALERT | EPS -> SBC | Power threshold alert (UV/OV/OC/OT) |
| 17 | FDIR | node -> SBC | FDIR notification |
| 18 | FILE | node <-> SBC | File transfer (CFDP-lite or custom) |
| 19 | RADIO_FORWARD | SBC <-> radio node | Opaque stream forwarding; provisional v1 format |
| 20 | NODE_STATUS | node -> SBC | Reserved for #279; not implemented |
| 21–25 | Reserved platform | — | Future BAC platform services |
| 26–31 | Mission/user | — | Available to missions/users, outside BAC platform allocation |

The 64-byte `bac_mcu_hk_pkt` is sized so it intentionally fragments over CAN (CSP CFP v2, roughly nine classic CAN frames at the 8-byte MTU), so the fragmentation path is exercised on every housekeeping cycle.

### 5.4 Data Flow Diagram

```mermaid
graph LR
    subgraph GND["Ground Station"]
        GS["Ground Segment"]
    end

    subgraph SAT["CubeSat"]
        SBC["SBC CM5"]
        MCU1["MCU-1"]
        MCU2["MCU-2"]
        EPS["EPS"]

        SBC ---|CAN bacBus| MCU1
        SBC ---|CAN bacBus| MCU2
        SBC ---|CAN bacBus| EPS
    end

    GS ---|LoRa| MCU1
    GS ---|LTE| MCU2

    style GND fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style SAT fill:#2c3e50,stroke:#1a252f,color:#fff
    style SBC fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style MCU1 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style MCU2 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style EPS fill:#d9534f,stroke:#a33a37,color:#fff
    style GS fill:#f0ad4e,stroke:#c77c25,color:#000
```

**Telemetry Flow (spacecraft to ground):**
1. Each node collects local sensor data at configured rates
2. SBC polls nodes for housekeeping reports (or receives periodic reports via SYNC)
3. SBC aggregates telemetry into downlink frames
4. SBC dispatches frames to MCU-1 (LoRa) or MCU-2 (LTE) for RF transmission

**Telecommand Flow (ground to spacecraft):**
1. MCU-1 (LoRa) or MCU-2 (LTE) receives ground command via RF
2. MCU forwards raw command to SBC via CAN bus
3. SBC validates command, checks authorization, schedules execution
4. SBC dispatches validated command to target node via CAN bus
5. Target node executes command and reports acceptance/completion status

### 5.5 Bus Redundancy

Each bacBus connector carries two CAN pairs (CAN_1 and CAN_2), providing physical redundancy within the same bacBus. The active CAN pair is determined by heartbeat monitoring.

> **Dev Kit:** The Dev Kit uses bacBus A only. Failover occurs between CAN_1 and CAN_2 on the same bacBus. bacBus B is present on the EPS as a pass-through but is not actively used in the Dev Kit configuration. Full dual-bacBus (A + B) redundancy is planned for flight hardware.

```mermaid
graph TD
    subgraph BUSA["bacBus A"]
        CAN1["CAN_1 - Primary"]
        CAN2["CAN_2 - Redundant"]
    end

    SBC["SBC"]
    MCU1["MCU-1"]
    MCU2["MCU-2"]
    EPS["EPS"]

    CAN1 --- SBC
    CAN1 --- MCU1
    CAN1 --- MCU2
    CAN1 --- EPS

    CAN2 --- SBC
    CAN2 --- MCU1
    CAN2 --- MCU2
    CAN2 --- EPS

    style CAN1 fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style CAN2 fill:#f0ad4e,stroke:#c77c25,color:#000
    style SBC fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style MCU1 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style MCU2 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style EPS fill:#d9534f,stroke:#a33a37,color:#fff
```

**Failover Procedure:**
1. SBC transmits heartbeat frames on the active CAN pair (CAN_1 by default)
2. All nodes listen for heartbeat on the active CAN pair
3. If a node misses N consecutive heartbeats, it switches to CAN_2 on the same bacBus
4. SBC initiates pair switchover by stopping heartbeat on CAN_1 and starting on CAN_2
5. Nodes detect heartbeat on CAN_2 and adopt it as the new active pair

**What a bus off misses:** today the EPS and the SBC each fail over when their own CAN_1 controller goes bus off (R11). A bus off takes the controller's own transmit errors, as from a short between CAN_H and CAN_L or a bus stuck dominant. An open or cut CAN_1, where no other node acknowledges, only takes the controller to error passive: under ISO 11898-1 an acknowledgement error while error passive raises the transmit error count no further, so it never goes bus off and neither node fails over. That case, and a CAN_1 lost by one node alone, are for the heartbeat-driven switchover above.

**A send on a bus that acknowledges nothing:** on the Zephyr nodes each CAN frame of a CSP send waits at most `CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS` (100 ms) to complete (`small-node/app/src/roci_csp_can.c`, #253). Past that the packet is dropped and the sender goes on instead of waiting for good. A frame given up on stays in its bxCAN mailbox and goes out once a node acknowledges again, up to three of them, one per mailbox. When that frame was the last one of its packet, the packet arrives late but complete, which under CFP2 is always the case for a packet of up to four bytes, such as a telecommand response, since it fits in one frame. Heartbeats, housekeeping and telecommand responses carry a sequence number that tells such a late packet apart. A packet whose CAN send fails counts twice in `can_err_count`, once in the CAN interface of libcsp (`csp_if_can.c`) and once when `csp_send_direct_iface` drops it (`csp_io.c`).

**Bus Access Architecture:**
- **Selective Access:** Single CAN controller with multiplexer between CAN_1 and CAN_2 transceivers (one pair active at a time)
- **Parallel Access (planned):** Two CAN controllers + two transceivers per node, allowing simultaneous monitoring of CAN_1 and CAN_2 (recommended for EPS as the system watchdog)

---

## 6. Command and Telemetry

### 6.1 Telecommand Model

Telecommands originate from the ground segment and are routed through the SBC to target nodes. Each telecommand follows a verification lifecycle derived from ECSS PUS Service 01.

**Telecommand Lifecycle:**

```mermaid
sequenceDiagram
    participant GND as Ground
    participant MCU as MCU (Radio)
    participant SBC as SBC
    participant TGT as Target Node

    GND->>MCU: TC (RF uplink)
    MCU->>SBC: TC (CAN)
    SBC->>TGT: TC (CAN)

    alt Accepted
        TGT-->>SBC: (1,1) Accept OK
        TGT->>TGT: Execute command
        alt Success
            TGT-->>SBC: (1,7) Exec OK
        else Failure
            TGT-->>SBC: (1,8) Exec Fail
        end
    else Rejected
        TGT-->>SBC: (1,2) Accept Fail
    end

    SBC->>SBC: Aggregate verification reports
    SBC->>MCU: Downlink status (CAN)
    MCU->>GND: Status (RF downlink)
```

**Verification Stages:**

| Stage | Report Code | Description |
|-------|-------------|-------------|
| Acceptance Success | (1,1) | Command received, validated, and queued |
| Acceptance Failure | (1,2) | Command rejected (invalid format, unknown target, unauthorized) |
| Execution Success | (1,7) | Command executed successfully |
| Execution Failure | (1,8) | Command execution failed (hardware fault, timeout, precondition not met) |

### 6.2 Housekeeping Telemetry

Each node maintains a set of housekeeping parameters reported periodically or on request from the SBC.

**SBC Housekeeping Parameters:**

| Parameter | Type | Unit | Nominal Rate |
|-----------|------|------|-------------|
| CPU temperature | f32 | deg C | 1 Hz |
| CPU load | u8 | percent | 1 Hz |
| RAM usage | u32 | bytes | 1 Hz |
| Disk usage | u32 | bytes | 0.1 Hz |
| System uptime | u32 | seconds | 1 Hz |
| CAN bus error count | u16 | count | 1 Hz |
| System mode | u8 | enum | 1 Hz |
| IMU quaternion (w,x,y,z) | 4 x f32 | – | 10 Hz |
| IMU acceleration (x,y,z) | 3 x f32 | m/s2 | 10 Hz |
| 5V rail voltage (INA260-1) | f32 | V | 1 Hz |
| 5V rail current (INA260-1) | f32 | A | 1 Hz |
| 3V3 rail voltage (INA260-2) | f32 | V | 1 Hz |
| 3V3 rail current (INA260-2) | f32 | A | 1 Hz |

**MCU-1 Housekeeping Parameters:**

| Parameter | Type | Unit | Nominal Rate |
|-----------|------|------|-------------|
| MCU temperature | f32 | deg C | 1 Hz |
| System uptime | u32 | seconds | 1 Hz |
| Node state | u8 | enum | 1 Hz |
| CAN bus error count | u16 | count | 1 Hz |
| GNSS fix status | u8 | enum | 1 Hz |
| GNSS latitude | f64 | degrees | 1 Hz |
| GNSS longitude | f64 | degrees | 1 Hz |
| GNSS altitude | f32 | m | 1 Hz |
| LoRa TX count | u32 | count | 0.1 Hz |
| LoRa last RSSI | i8 | dBm | 0.1 Hz |
| IMU quaternion (w,x,y,z) | 4 x f32 | – | 10 Hz |
| Bus voltage (INA260) | f32 | V | 1 Hz |
| Bus current (INA260) | f32 | A | 1 Hz |
| RTC time | u32 | UNIX epoch | 1 Hz |
| FRAM usage | u16 | bytes | 0.1 Hz |

**MCU-2 Housekeeping Parameters:**

| Parameter | Type | Unit | Nominal Rate |
|-----------|------|------|-------------|
| MCU temperature | f32 | deg C | 1 Hz |
| System uptime | u32 | seconds | 1 Hz |
| Node state | u8 | enum | 1 Hz |
| CAN bus error count | u16 | count | 1 Hz |
| Notecard GNSS fix status | u8 | enum | 1 Hz |
| Notecard GNSS latitude | f64 | degrees | 1 Hz |
| Notecard GNSS longitude | f64 | degrees | 1 Hz |
| Notecard GNSS altitude | f32 | m | 1 Hz |
| Notecard cellular signal | i8 | dBm | 0.1 Hz |
| Notecard TX count | u32 | count | 0.1 Hz |
| IMU quaternion (w,x,y,z) | 4 x f32 | – | 10 Hz |
| Bus voltage (INA260) | f32 | V | 1 Hz |
| Bus current (INA260) | f32 | A | 1 Hz |
| RTC time | u32 | UNIX epoch | 1 Hz |
| FRAM usage | u16 | bytes | 0.1 Hz |

**EPS Housekeeping Parameters:**

| Parameter | Type | Unit | Nominal Rate |
|-----------|------|------|-------------|
| Battery voltage | f32 | V | 1 Hz |
| Battery current | f32 | A | 1 Hz |
| Battery temperature | f32 | deg C | 1 Hz |
| Battery charge state | u8 | percent | 0.1 Hz |
| Solar panel voltage (x4 sides) | 4 x f32 | V | 1 Hz |
| Solar panel current (x4 sides) | 4 x f32 | A | 1 Hz |
| 5V_MAIN rail voltage (per bacBus) | f32 | V | 1 Hz |
| 5V_MAIN rail current (per bacBus) | f32 | A | 1 Hz |
| 3V3_MAIN rail voltage (per bacBus) | f32 | V | 1 Hz |
| 3V3_MAIN rail current (per bacBus) | f32 | A | 1 Hz |
| 3V3_BKP rail voltage | f32 | V | 1 Hz |
| Power switch states | u8 | bitmask | 1 Hz |
| EPS temperature | f32 | deg C | 1 Hz |
| Charger status | u8 | enum | 1 Hz |
| Deployment switch state | u8 | enum | 1 Hz |
| RBF state | u8 | enum | 1 Hz |

### 6.3 Data Serialization

The system uses two serialization strategies depending on context:

#### 6.3.1 CAN Bus Internal Encoding

All housekeeping parameters, telecommand payloads, and inter-node messages on the CAN bus use **fixed-size binary encoding**. Byte order is big-endian (network byte order) for all multi-byte fields, consistent with ECSS and CCSDS conventions.

**Supported Types:**

| Format | Size (bytes) | Description |
|--------|-------------|-------------|
| bool | 1 | Boolean (0x00 = false, 0x01 = true) |
| u8 / i8 | 1 | Unsigned / signed 8-bit integer |
| u16 / i16 | 2 | Unsigned / signed 16-bit integer |
| u32 / i32 | 4 | Unsigned / signed 32-bit integer |
| u64 / i64 | 8 | Unsigned / signed 64-bit integer |
| f32 | 4 | IEEE 754 single-precision float |
| f64 | 8 | IEEE 754 double-precision float |

Fixed binary encoding is used on the CAN bus because CAN frames have small payloads (8 bytes classic, 64 bytes FD) and all nodes share the same schema at build time. There is no need for self-describing encoding on the internal bus.

#### 6.3.2 RF Downlink Encoding (CBOR)

> **Under review.** This section predates the F Prime deployment on the SBC, which already frames
> telemetry as CCSDS Space Packets inside TM frames and is decoded by fprime-gds without configuration.
> Re-encoding to CBOR would mean maintaining a second ground decoder. See BAC-SBC-TN-002 section 7.

Telemetry frames destined for RF downlink (LoRa or Notecard) are encoded using **CBOR (RFC 8949)** – Concise Binary Object Representation.

**Rationale:**
- CBOR is a self-describing binary format, allowing ground segment tools to decode frames without compile-time schema knowledge
- Zephyr includes **zcbor** as a native library, with CDDL (RFC 8610) schema-based code generation
- CBOR overhead is 15-50% compared to fixed binary, but the self-describing property simplifies ground tooling and supports schema evolution
- SatNOGS ground station network is format-agnostic; CBOR frames can be decoded with a Kaitai Struct definition

**Encoding Pipeline:**
1. SBC collects housekeeping from all nodes via CAN bus (fixed binary)
2. SBC assembles a telemetry frame aggregating selected parameters
3. SBC encodes the frame as CBOR using a CDDL-generated encoder (zcbor)
4. SBC passes the CBOR frame to MCU-1 (LoRa) or MCU-2 (Notecard) for RF transmission

> **Note:** The CDDL schema defining the telemetry frame structure will be developed during the protocol implementation phase and maintained under version control alongside the flight software. Ground segment decoders will be generated from the same schema.

#### 6.3.3 Future UHF Radio and SatNOGS COMMS Compatibility

The current architecture uses LoRa (SX1276, 868 MHz) on MCU-1 and LTE (Notecard) on MCU-2 for RF links. A future upgrade to a dedicated UHF transceiver – such as the SatNOGS COMMS board – is anticipated.

**Architectural provisions for UHF upgrade:**

- **Encoding is radio-agnostic:** The CBOR encoding pipeline (Section 6.3.2) operates entirely on the SBC. The SBC produces encoded telemetry frames and passes them to a radio node via CAN. Replacing the LoRa transceiver on MCU-1 with a UHF radio requires no changes to the encoding layer – only the MCU-1 radio driver changes.
- **CDDL schema supports SatNOGS decoding:** The same CDDL schema used to generate the zcbor encoder can generate a Kaitai Struct decoder for the SatNOGS DB, enabling any SatNOGS ground station to decode BAC telemetry regardless of the RF link used.
- **SatNOGS COMMS integration path:** The SatNOGS COMMS board runs Zephyr RTOS with CAN-FD and could connect directly to the bacBus as a fifth CAN node, or replace MCU-1's radio subsystem. In either case, the CAN-side interface (fixed binary HK + CBOR telemetry frames) remains unchanged.
- **No architectural changes required:** The separation between CAN-side encoding (fixed binary) and RF-side encoding (CBOR) ensures that adding or replacing a radio subsystem is a hardware and driver change, not an architectural change.

> **Note:** Detailed UHF radio selection, link budget analysis, and SatNOGS COMMS integration are deferred to a future revision. The encoding architecture described here is designed to accommodate this upgrade without modification.

---

## 7. Boot and Initialization

### 7.1 Power-On Sequence

The EPS controls power distribution to all nodes **[PLANNED – requires active EPS controller]**. The boot sequence is ordered to ensure safe and deterministic system startup. Until the active EPS is available, development testing uses external power with all nodes starting simultaneously.

```mermaid
sequenceDiagram
    participant EPS
    participant MCU1 as MCU-1
    participant MCU2 as MCU-2
    participant SBC

    Note over EPS: Battery connected - 3V3_BKP LDO powers EPS MCU
    EPS->>EPS: Init from 3V3_BKP (always-on LDO rail)
    EPS->>EPS: Init watchdog, ADC, power monitoring
    EPS->>EPS: Initialize bxCAN + 2x TCAN334G
    EPS->>EPS: Begin bootstrap heartbeat transmission
    EPS->>EPS: Enable 5V_MAIN + 3V3_MAIN rails (TPSM5D1806)
    Note over MCU1,SBC: MAIN rails now active - other nodes can boot

    par MCU-1 Boot
        MCU1->>MCU1: Boot Zephyr RTOS
        MCU1->>MCU1: Init bxCAN + ATA6571
        MCU1->>MCU1: Listen for heartbeat
    and MCU-2 Boot
        MCU2->>MCU2: Boot Zephyr RTOS
        MCU2->>MCU2: Init bxCAN + ATA6571
        MCU2->>MCU2: Listen for heartbeat
    and SBC Boot
        SBC->>SBC: Boot Linux kernel - CM5 slower
        SBC->>SBC: Start flight software services
        SBC->>SBC: Init CAN SocketCAN + MCP251863 SPI
    end

    MCU1-->>SBC: Report IDLE
    MCU2-->>SBC: Report IDLE
    SBC->>SBC: Discover nodes - poll for responses
    SBC->>SBC: Assume controller role
    SBC->>SBC: Take over heartbeat transmission from EPS
    EPS->>EPS: Stop bootstrap heartbeat
    Note over SBC: Transition system to SAFE mode
```

> **Heartbeat Handover:** During boot, the EPS transmits a bootstrap heartbeat [PLANNED] so that MCU nodes can confirm bus activity before the OBC is online; reaching the MCU nodes needs broadcast reception on the Zephyr nodes (issue #125). Once the OBC completes initialization, it adds its own heartbeat to the nodes [PLANNED] and the EPS stops its bootstrap heartbeat. The nodes keep sending their heartbeat to the OBC throughout.

### 7.2 Bus Initialization

1. EPS initializes its CAN controller and begins transmitting bootstrap heartbeat frames
2. MCU nodes boot, initialize CAN controllers, and listen for heartbeat to confirm bus activity
3. Each MCU node sends a registration message containing node ID, firmware version, and initial status
4. SBC boots, initializes CAN interface, and discovers registered nodes by polling
5. SBC requests initial housekeeping from each node to confirm functionality
6. SBC assumes controller role and takes over heartbeat transmission; EPS stops bootstrap heartbeat
7. SBC declares system initialized and transitions to SAFE mode

### 7.3 Safe Mode Entry on Boot

After successful initialization, the system enters SAFE mode by default [PLANNED]. The EPS firmware starts in NOMINAL today, and enters SAFE by command or when a rail does not come back. In SAFE mode:

- EPS keeps 3V3_BKP and 3V3_MAIN on, and 5V_MAIN too while the CM5 is the OBC (section 3.5)
- SBC runs minimal processes (no payload, no scheduled tasks) – requires MAIN rails active
- MCU-1 transmits beacon-only telemetry (minimal LoRa packets at low duty cycle) – requires MAIN rails active
- MCU-2 enters idle (Notecard in low-power sleep mode)
- All non-essential peripherals powered down
- System awaits ground command to transition to NOMINAL or DETUMBLE

---

## 8. Timing and Scheduling

### 8.1 Time Sources

| Source | Accuracy | Availability | Role |
|--------|----------|-------------|------|
| GNSS (via MCU-1) | ~100 ns | When locked (most LEO orbits) | Primary time source |
| DS3231 RTC (MCU-1, MCU-2) | +/- 2 ppm (+/- 63 s/year) | Always | Holdover time source |
| SBC system clock (CM5) | Varies (free-running or GNSS-disciplined) | Always | Time authority after GNSS sync |
| Ground uplink | Session-dependent | During ground contact | Time correction capability |

### 8.2 Time Distribution

The SBC maintains the spacecraft reference clock and sends a time frame to each node over the CAN bus.

> **Note:** The SBC (Raspberry Pi CM5) does not have a battery-backed RTC. Its system clock resets on every power cycle. The SBC depends on GNSS time acquisition via CAN to establish an absolute time reference after boot.

**Time Formats:**

| Format | Content | Payload Size |
|--------|---------|-------------|
| SCET (Spacecraft Elapsed Time) | Seconds since mission epoch (CCSDS CUC) | 4-8 bytes |
| UTC | Day count + milliseconds of day (CCSDS CDS) | 6-8 bytes |

**Time Source Fallback Chain:**

The system acquires absolute time from the highest-accuracy available source, falling back as needed:

| Priority | Source | Provider | Accuracy | Condition |
|----------|--------|----------|----------|-----------|
| 1 | GNSS PVT | MCU-1 (standalone GNSS receiver) | ~100 ns | GNSS fix acquired |
| 2 | Notecard GNSS | MCU-2 (Blues Wireless Notecard built-in GNSS) | ~1 µs | GNSS fix acquired |
| 3 | DS3231 RTC | MCU-1 or MCU-2 via CAN | ±2 ppm (~63 s/year drift) | Always available if battery-backed |
| 4 | SBC free-running clock | SBC (CM5 crystal oscillator) | Unbounded drift after power cycle | Always available (no absolute reference) |
| 5 | Ground uplink | Ground segment via telecommand | Session-dependent | During ground contact |

**GNSS Time CAN Message:**

MCU-1 reports GNSS time to the SBC via a dedicated CAN message:

| Field | Type | Size | Description |
|-------|------|------|-------------|
| UTC seconds | u32 | 4 bytes | Seconds since UNIX epoch |
| UTC nanoseconds | u32 | 4 bytes | Sub-second component |

This message fits in a single CAN 2.0 frame (8 bytes). MCU-1 transmits this at 1 Hz when GNSS fix is available. MCU-2 can provide backup GNSS time using the same message format on its own CAN ID.

**Distribution Procedure:**
1. MCU-1 acquires GNSS time and reports it to SBC via CAN (1 Hz when fix is valid)
2. If MCU-1 has no fix, MCU-2 provides Notecard GNSS time as backup
3. SBC validates GNSS time against its own clock and DS3231 RTC (via CAN)
4. SBC sends a time synchronization frame to each node at 1 Hz
5. All nodes update their local clocks upon reception
6. Between synchronization frames, nodes use local timers for sub-second accuracy

**Boot-Time Time Acquisition:**
1. SBC boots with no absolute time reference (no RTC)
2. SBC sets clock to a default epoch and begins counting (SCET mode)
3. MCU-1 acquires GNSS fix (typically 30-90 s cold start in LEO)
4. MCU-1 sends GNSS time CAN message to SBC
5. SBC validates and sets its system clock; begins distributing UTC
6. If GNSS is unavailable after timeout, SBC requests DS3231 RTC time from MCU-1 or MCU-2 via CAN
7. Time accuracy is logged in housekeeping as a quality indicator (GNSS / RTC / free-running)

### 8.3 Task Scheduling

**MCU Nodes (Zephyr RTOS):**

Tasks are organized by priority. Lower numeric priority indicates higher execution priority in Zephyr.

| Priority | Task | Period | Description |
|----------|------|--------|-------------|
| -1 (cooperative) | CAN RX handler | Interrupt-driven | Receive and buffer CAN frames |
| 0 | Heartbeat monitor | 500 ms | Monitor SBC heartbeat, trigger bus failover |
| 1 | Time synchronization | On time frame | Update local clock from the SBC time frame |
| 2 | SYNC handler | On SYNC frame | Trigger synchronized sensor measurements |
| 3 | Sensor acquisition | 100 ms (10 Hz) | Read IMU, GNSS, current sensors |
| 4 | Application task | Variable | Node-specific logic (radio TX, ADCS, etc.) |
| 5 | Housekeeping assembly | 1 s | Collect and format HK parameter report |
| 6 | Telemetry report | On request or periodic | Transmit HK data to SBC via CAN |
| 7 | Command handler | On CAN TC frame | Parse and execute incoming telecommands |

**SBC (Linux):**

SBC tasks run as separate processes managed by systemd.

| Process | Description |
|---------|-------------|
| can-protocol-daemon | CAN bus protocol manager (SpaceCAN controller or CSP router) |
| heartbeat-sender | Periodic OBC heartbeat to the nodes [PLANNED] |
| time-distributor | Time synchronization (1 Hz) |
| cdh-manager | Command and data handling, TC validation and dispatch |
| hk-collector | Housekeeping aggregation from all nodes |
| mission-scheduler | Time-tagged command sequence execution |
| payload-controller | Camera control and imaging pipeline |
| ground-link-manager | Downlink/uplink session coordination |
| fdir-monitor | Fault detection and recovery coordination |

---

## 9. Fault Detection, Isolation, and Recovery

### 9.1 Fault Detection Mechanisms

| Mechanism | Monitored By | Fault Indicator |
|-----------|-------------|-----------------|
| CAN heartbeat timeout | All nodes monitor SBC | Missed heartbeat count exceeds threshold |
| HK response timeout | SBC monitors all nodes | Missing or late HK response after poll |
| Current draw anomaly | EPS monitors all rails | Current outside expected range |
| Hardware watchdog (WDT) | Each node self-monitors | Task scheduling failure, infinite loop |
| CAN bus error counter | CAN controller on each node | Error count exceeds threshold |
| Parameter range check | Each node self-monitors | Sensor reading outside valid range |
| Battery voltage monitor | EPS | Voltage below V_low or above V_max |
| Temperature monitor | Each node self-monitors | Temperature outside operational limits |

### 9.2 Fault Isolation

```mermaid
graph TD
    FAULT["Fault Detected"]
    LOCAL{"Local fault?"}
    L0["Attempt local recovery L0"]
    L0FAIL{"Recovery successful?"}
    REPORT["Report to SBC"]
    FDIR["SBC FDIR Logic: Log, Assess, Classify, Select action"]
    L1["Node Reset L1"]
    L1FAIL{"Node recovered?"}
    L2["Subsystem Power Cycle L2"]
    L2FAIL{"Node recovered?"}
    L3["Subsystem Isolation L3"]
    L4["System SAFE L4"]
    L5["Ground Intervention L5"]
    DONE["Resolved"]

    FAULT --> LOCAL
    LOCAL -- Yes --> L0
    LOCAL -- No --> REPORT
    L0 --> L0FAIL
    L0FAIL -- Yes --> DONE
    L0FAIL -- No --> REPORT
    REPORT --> FDIR
    FDIR --> L1
    L1 --> L1FAIL
    L1FAIL -- Yes --> DONE
    L1FAIL -- No --> L2
    L2 --> L2FAIL
    L2FAIL -- Yes --> DONE
    L2FAIL -- "No (N cycles)" --> L3
    L3 --> L4
    L4 --> L5

    style FAULT fill:#d9534f,stroke:#a33a37,color:#fff
    style LOCAL fill:#f0ad4e,stroke:#c77c25,color:#000
    style L0 fill:#5bc0de,stroke:#31b0d5,color:#000
    style L0FAIL fill:#f0ad4e,stroke:#c77c25,color:#000
    style FDIR fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style L1 fill:#5bc0de,stroke:#31b0d5,color:#000
    style L1FAIL fill:#f0ad4e,stroke:#c77c25,color:#000
    style L2 fill:#d9534f,stroke:#a33a37,color:#fff
    style L2FAIL fill:#f0ad4e,stroke:#c77c25,color:#000
    style L3 fill:#d9534f,stroke:#a33a37,color:#fff
    style L4 fill:#d9534f,stroke:#a33a37,color:#fff
    style L5 fill:#8B0000,stroke:#5c0000,color:#fff
    style DONE fill:#5ba55b,stroke:#3a7a3a,color:#fff
```

### 9.3 Recovery Escalation

| Level | Action | Trigger | Initiator | Scope |
|-------|--------|---------|-----------|-------|
| **L0** | Local retry | Transient fault (sensor read fail, CAN TX timeout) | Node (self) | Single operation |
| **L1** | Software reset | Persistent local fault, task timeout, WDT expiry | Node (self) or SBC (command) | Single node |
| **L2** | Hardware reset (power cycle) | Node unresponsive after L1 | SBC requests EPS to cycle power [PLANNED] | Single node |
| **L3** | Subsystem isolation | Node unresponsive after N power cycles | SBC commands EPS to disable rail [PLANNED] | Single subsystem |
| **L4** | System SAFE mode | Multiple subsystem failures or SBC failure | EPS (autonomous) [PLANNED] or ground | Entire spacecraft |
| **L5** | Ground intervention | SAFE mode with no autonomous recovery path | Ground segment | Mission-level |

### 9.4 Watchdog Architecture

Three levels of watchdog provide defense-in-depth against software and hardware faults.

```mermaid
graph TD
    subgraph TIER1["Tier 1: EPS - Ultimate Watchdog PLANNED"]
        E1["Monitors CAN heartbeat from SBC"]
        E2["Timeout: T_eps sec - Action: Power-cycle SBC"]
        E3["Also monitors current draw on power rails"]
    end

    subgraph TIER2["Tier 2: SBC - System Watchdog"]
        O1["Monitors HK responses from MCU-1, MCU-2, EPS"]
        O2["Timeout: T_obc sec - Action: Power-cycle node"]
        O3["Also monitors own internal processes via WDT"]
    end

    subgraph TIER3["Tier 3: Node - Local Watchdog"]
        N1["Each MCU/EPS runs hardware WDT"]
        N2["Main loop feeds WDT - expiry causes reset"]
    end

    TIER1 -->|Power-cycle / isolate| TIER2
    TIER2 -->|Reset command| TIER3

    style TIER1 fill:#d9534f,stroke:#a33a37,color:#fff
    style TIER2 fill:#f0ad4e,stroke:#c77c25,color:#000
    style TIER3 fill:#5bc0de,stroke:#31b0d5,color:#000
```

> **Status:** The active EPS controller now exists, so Tier 1 is partially realized. The EPS rail-health monitor pulses its own external hardware watchdog (TPS3813K33, U802) every 2.5 s as the last step of each loop, inside the 0.49 s to 6.3 s worst-case window, with the first pulse before the RTC bring-up and, for a commanded REBOOT, one more edge out of the lower window and a 0.5 s hold before the reset, so a hang of that loop resets the MCU once JP803 is closed and performs autonomous protection locally: on a power-rail PGOOD loss it re-enables the rail up to a configured number of retries and then drops itself to SAFE, and it raises FDIR alerts on CAN bus faults, all without the SBC in the loop. SAFE leaves the 5V rail on while the CM5 is the OBC, which is the only sender of `EXIT_SAFE`, and sheds it when the CM5 is a payload. A 5V rail that failed is cut in both cases (section 3.5). An `EXIT_SAFE` that comes while a rail is still bad starts its retries again. If the rail does not come back, the EPS returns to SAFE with a new alert. The FDIR alerts, and the power threshold alerts of port 16, go through a queue that a sender thread of its own drains, so a bus that acknowledges nothing delays that thread, by at most the CAN frame timeout of section 5.5 for each frame, and never the loop or its watchdog pulses (#234, #253). What remains [PLANNED] is the EPS power-cycling or isolating other nodes on the SBC's request (no inter-node power switching is wired yet). Tier 2 (SBC) and Tier 3 (per-node hardware watchdog) are as described.

---

## 10. Testing and Simulation Strategy

### 10.1 Simulation Environment

A virtual CAN (vCAN) simulation environment enables flight software development and integration testing without physical hardware.

```mermaid
graph TD
    SBC["SBC Sim - Linux process"]
    MCU1["MCU-1 Sim - Zephyr native_sim or QEMU"]
    MCU2["MCU-2 Sim"]
    EPS["EPS Sim"]

    VCAN["vCAN0 - Linux"]

    SBC --- VCAN
    MCU1 --- VCAN
    MCU2 --- VCAN
    EPS --- VCAN

    style SBC fill:#4a90d9,stroke:#2c5f8a,color:#fff
    style MCU1 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style MCU2 fill:#5ba55b,stroke:#3a7a3a,color:#fff
    style EPS fill:#d9534f,stroke:#a33a37,color:#fff
    style VCAN fill:#2c3e50,stroke:#1a252f,color:#fff
```

### 10.2 Simulation Tiers

| Tier | Name | Description | Hardware Required |
|------|------|-------------|-------------------|
| S1 | Software-in-the-Loop (SIL) | All nodes simulated on host, vCAN bus | None (host PC only) |
| S2 | Processor-in-the-Loop (PIL) | MCU firmware on QEMU or Zephyr native_sim, SBC on host | None (host PC only) |
| S3 | Hardware-in-the-Loop (HIL) | Real hardware nodes on physical CAN bus | Dev kit boards + CAN wiring |
| S4 | Dev Kit | Full flight-representative hardware on bench | Complete dev kit assembly |

### 10.3 Integration Test Cases

| Test ID | Test | Description | Tier |
|---------|------|-------------|------|
| IT-01 | CAN loopback | Verify CAN TX/RX on a single node | S3 |
| IT-02 | Two-node communication | CAN message exchange between two nodes | S3 |
| IT-03 | Full bus integration | All four nodes on bus, command/response verified | S3, S4 |
| IT-04 | Boot sequence | Verify power-on order and initialization | S3, S4 |
| IT-05 | Heartbeat failover | Inject heartbeat loss, verify bus switch | S1, S3 |
| IT-06 | Mode transitions | Exercise all state machine transitions | S1, S3 |
| IT-07 | FDIR Level 0-2 | Inject faults, verify detection and recovery | S1, S3 |
| IT-08 | Housekeeping collection | SBC polls all nodes, verify data integrity | S1, S3 |
| IT-09 | Telecommand execution | End-to-end TC from ground sim to target node | S1, S3 |
| IT-10 | Long-duration soak | Run system for 24+ hours, monitor stability | S3, S4 |
| IT-11 | Power cycling | EPS power-cycles nodes, verify clean recovery | S3, S4 |

### 10.4 First Baseline Acceptance Criteria

The following criteria define the minimum acceptance threshold for the first flight software baseline. All criteria must be met before the software is approved for integration testing on flight hardware. The release `v1.0.0` is for Dev Kit v1 and is not this baseline.

| ID | Criterion | Threshold | Test |
|----|-----------|-----------|------|
| AC-01 | CAN message exchange between any two nodes | 0% frame loss over 1000 messages | IT-02 |
| AC-02 | Heartbeat monitoring and detection | Missing heartbeat detected within 3 × heartbeat period (1.5 s) | IT-05 |
| AC-03 | Time synchronization accuracy | All nodes within ±10 ms of SBC reference clock | IT-08 |
| AC-04 | Housekeeping collection completeness | SBC collects HK from all nodes with 0% data loss over 1 hour | IT-08 |
| AC-05 | Telecommand execution end-to-end | TC accepted and executed within 500 ms (ground sim → target node) | IT-09 |
| AC-06 | FDIR L0 recovery | Transient fault recovery without SBC intervention within 5 s | IT-07 |
| AC-07 | FDIR L1 recovery | Node software reset and re-registration within 10 s | IT-07 |
| AC-08 | Mode transition | All defined transitions execute without error | IT-06 |
| AC-09 | Long-duration stability | 24-hour soak test with no unrecoverable faults | IT-10 |
| AC-10 | Memory usage | MCU nodes use <80% of available RAM at peak | IT-10 |

### 10.5 Build and Deployment Toolchain (current)

| Segment | Build | Notes |
|---------|-------|-------|
| MCU / EPS firmware | Single Zephyr v3.7.1 application (`small-node/app`) built with West; libcsp pinned as a West module; custom board `eps_stm32f405` | One app, selected per node by Kconfig; the EPS overlay is `eps_node.conf` |
| SBC flight software | NASA F Prime, built for two targets: native (x86, CSP in stub mode) for verification, and `aarch64-linux` for the real CM5 (libcsp built from the West module plus a SocketCAN shim) | Native catches code errors fast; aarch64 produces the CM5 binary |
| CM5 platform | Yocto (`meta-bac`); CAN0 brought up via the RP1 DesignWare SPI driver (`CONFIG_SPI_DW_MMIO`) for the MCP251863; OTA via RAUC A/B over the Raspberry Pi firmware tryboot backend (no U-Boot) | RAUC slots A/B with per-slot cmdline |

> **Bench validation interfaces:** A Zephyr shell (with sensor shell) and a CSP-over-UART (KISS) interface on UART4 / J803 lets the EPS be exercised over serial without a CAN adapter.

---

## 11. Implementation Roadmap

This section defines the development milestones for the flight software. Each milestone has clear entry/exit criteria and is designed to be achievable with the currently available hardware.

### 11.1 Milestone 1 – First CAN Message (M1)

**Objective:** Demonstrate CAN bus communication between two nodes.

**Scope:**
- Zephyr workspace setup (west manifest, board definitions)
- CAN driver validation: bxCAN + ATA6571 on STM32F405; MCP251863 SPI CAN FD on CM5
- CAN loopback test on a single node
- Two-node CAN message exchange (TX → RX verified)

**Entry Criteria:** Protocol decision made (SpaceCAN, CSP, or Hybrid)
**Exit Criteria:** IT-01 and IT-02 pass on physical hardware or vCAN simulation
**Hardware Required:** Two STM32F405 MicroMod boards + CAN wiring (or vCAN on host)

### 11.2 Milestone 2 – Four-Node vCAN System (M2)

**Objective:** Demonstrate heartbeat, time sync, and housekeeping across all four nodes on a virtual CAN bus.

**Scope:**
- Implement heartbeat service (EPS bootstrap + SBC nominal handover)
- Implement time distribution (SBC → all nodes at 1 Hz)
- Implement housekeeping collection (SBC polls MCU-1, MCU-2, EPS sim)
- Node state machine (OFF → BOOT → IDLE → ACTIVE)
- System mode management (BOOT → SAFE → NOMINAL)

**Entry Criteria:** M1 exit criteria met
**Exit Criteria:** IT-03, IT-04, IT-05, IT-06, IT-08 pass on vCAN (S1 tier)
**Hardware Required:** None (host PC with vCAN)

### 11.3 Milestone 3 – End-to-End TC/TM with Ground Simulation (M3)

**Objective:** Demonstrate full telecommand and telemetry chain from a ground simulator through the SBC to target nodes and back.

**Scope:**
- Telecommand validation and dispatch (SBC)
- Telecommand execution and verification reports (MCU nodes)
- Telemetry aggregation and CBOR encoding (SBC)
- Telemetry downlink via simulated radio (LoRa or Notecard stub)
- FDIR Levels 0-2 (local retry, software reset, power cycle request)
- Ground simulator (Python script or similar) for TC/TM injection and validation

**Entry Criteria:** M2 exit criteria met
**Exit Criteria:** IT-07, IT-09, IT-10 pass on vCAN (S1 tier); AC-01 through AC-10 met
**Hardware Required:** None for S1; physical dev kits for S3 validation

---

## Appendix A – Housekeeping Parameter Catalog

Parameter IDs are allocated per node in blocks of 256.

| ID Range | Node | Parameters |
|----------|------|------------|
| 0x0000 - 0x00FF | SBC | CPU temp, RAM, disk, uptime, CAN errors, mode, IMU, INA260 |
| 0x0100 - 0x01FF | EPS | Battery V/I/T, solar V/I (x4), rail V/I, switches, deploy, RBF |
| 0x0200 - 0x02FF | MCU-1 | MCU temp, GNSS (fix/lat/lon/alt), LoRa stats, IMU, INA260, RTC, FRAM |
| 0x0300 - 0x03FF | MCU-2 | MCU temp, Notecard (GNSS/cellular/TX count), IMU, INA260, RTC, FRAM |

**Implemented MCU housekeeping packet (`bac_mcu_hk_pkt`, exactly 64 bytes):**

A node reports housekeeping as one fixed 64-byte packet on port 11 (the SBC decodes it into a per-node `NodeHk` telemetry channel). The size is asserted at compile time. Fields by group:

| Group | Fields |
|-------|--------|
| Timing (8 B) | `uptime_s` (u32), `rtc_epoch` (u32) |
| Power (6 B) | `vbus_mV` (u16), `ibus_mA` (i16, signed for charge/reverse current), `power_mW` (u16) |
| Temperature (4 B) | `mcu_temp_dC` (i16, 0.1 °C), `imu_temp_dC` (i16, 0.1 °C, reserved) |
| GNSS (12 B) | `gnss_lat_udeg` / `gnss_lon_udeg` / `gnss_alt_mm` (i32, microdegrees / mm) |
| IMU (8 B) | `imu_quat_w/x/y/z` (i16, BNO086 Q14 fixed point) |
| CAN stats (10 B) | `can_tx_count` (u32), `can_rx_count` (u32), `can_err_count` (u16) |
| Subsystem (8 B) | `error_count` (u16), `fram_usage` (u16), `node_state` (u8), `gnss_fix` (u8), `seq` (u16) |
| EPS rail, inhibit, status and sensor state (8 B) | `pwr_rail_state` (u8), `inhibit_state` (u8), `rf_inhibit_left_s` (u16), `hdrm_inhibit_left_s` (u16), `eps_status` (u8), `sensor_stale` (u8) |

No MCU node has a driver for GNSS, an IMU or FRAM yet. Their fields are 0, and `gnss_fix` 0 means no fix.

`pwr_rail_state` is a bitfield (`BAC_PWR_ST_*`): VREG1_EN/PGOOD, VREG2_EN/PGOOD, BKP_EN, CHG_EN, CHARGING (0 on non-EPS nodes).

`can_tx_count`, `can_rx_count` and `can_err_count` come from the active CSP CAN interface, CAN_1 or CAN_2 after a failover. `can_err_count` is its transmit plus receive errors, and a packet whose CAN send fails counts twice there (section 5.5).

`sensor_stale` is a bitfield (`BAC_HK_STALE_*`): a bit is set when that sensor gave no reading for this packet, because the read failed, the sensor did not start or the build leaves it out. Its field then repeats the last good reading (0 before the first one). TEMP covers `mcu_temp_dC`, VBUS covers `vbus_mV` and CHARGER covers `ibus_mA` and `power_mW`. 3V3 and 5V are the INA219 of those two rails, which have no field in the packet. While one of them has no reading, the EPS checks neither the limits of its rail nor for a PGOOD without output.

`inhibit_state` is a bitfield (`BAC_INHIBIT_ST_*`): RF_EN high, RF_EN forced low by command, HDRM_EN high, HDRM_EN forced low by command. `rf_inhibit_left_s` is the uptime left before RF_EN may rise, 0 once the 45 minutes are over, and `hdrm_inhibit_left_s` the same for HDRM_EN, whose delay is `CONFIG_ROCI_HDRM_INHIBIT_S` (30 minutes by default, the CubeSat Design Specification minimum for deployables). All three are 0 on non-EPS nodes.

`eps_status` is a bitfield (`BAC_EPS_ST_*`, 0 on non-EPS nodes): bit 0 the power mux runs from USB (VIN_STAT), bits 1 to 2 the RTC source (0 no clock, 1 LSE, 2 LSI, 3 HSE), bit 3 the RTC time survived the last reset, bits 4 to 5 the BOR level in the option bytes (0 off, 1 to 3).

The telecommands name rails by `enum bac_pwr_rail`, the housekeeping byte by regulator. The two map as follows, and `roci_pwr_rail_en_bit()` in `shared/include/bac/pwr_rails.h` derives the enable bit from the rail id so the firmware and a ground decoder share one mapping:

| Rail (`enum bac_pwr_rail`) | Hardware | Enable bit | PGOOD bit |
|---|---|---|---|
| `BAC_RAIL_5V_MAIN` (3) | VREG_1, regulator module | `BAC_PWR_ST_VREG1_EN` | `BAC_PWR_ST_VREG1_PGOOD` |
| `BAC_RAIL_3V3_MAIN` (0) | VREG_2, regulator module | `BAC_PWR_ST_VREG2_EN` | `BAC_PWR_ST_VREG2_PGOOD` |
| `BAC_RAIL_3V3_BKP` (1) | 3V3_BKP enable (PB0) | `BAC_PWR_ST_BKP_EN` | none |
| `BAC_RAIL_VBAT` (2) | load switch, gated by the inhibits; `SET_RAIL` refuses it | none | none |
| charger (`SET_CHARGER`) | BQ25306 charger module | `BAC_PWR_ST_CHG_EN` | `BAC_PWR_ST_CHARGING` (STAT low) |

**Parameter read (port 13):** read-only configuration constants (monitor and HK intervals, rail recovery retries, PGOOD timeout, and the power thresholds).

---

## Appendix B – Telecommand Catalog

Telecommand IDs are allocated per node in blocks of 256.

| ID Range | Target | Example Commands |
|----------|--------|------------------|
| 0x0000 - 0x00FF | System-wide | Set mode, set time, request HK, ping, reboot |
| 0x0100 - 0x01FF | EPS | Enable/disable power switch, set charge parameters, set thresholds |
| 0x0200 - 0x02FF | MCU-1 | Set LoRa parameters, trigger GNSS acquisition, set beacon mode |
| 0x0300 - 0x03FF | MCU-2 | Set Notecard parameters, trigger cellular connection, enter sleep |
| 0x0400 - 0x04FF | SBC | Capture image, start/stop video, erase storage, run diagnostics |

**Implemented EPS telecommands (`bac_cmd_id`, port 12):**

Sent as a `bac_cmd_msg` (cmd_id, target_node, seq, 16-byte payload) and answered with a 4-byte `bac_cmd_resp` (echoed id/seq, status: 0 OK or negative errno). The EPS rejects any command whose `target_node` is not its own address. Command authentication is intentionally deferred for the Dev Kit (see issue #39 and Appendix E).

| ID | Command | Payload |
|----|---------|---------|
| 0 | NOP | none (acked only) |
| 1 | SET_RAIL | `[0]` rail id, `[1]` on/off |
| 2 | SET_CHARGER | `[0]` enable |
| 3 | SET_LSW_DIAG | `[0]` enable |
| 4 | ENTER_SAFE | none |
| 5 | EXIT_SAFE | none |
| 6 | REBOOT | none (acked, then resets) |
| 7 | SET_RF_EN | `[0]` 0 forces RF_EN low, 1 lifts the force; lifting before 45 min of uptime is refused with `-EACCES`. The force only holds the release back: a node that has latched its enable after seeing RF_EN high keeps it |
| 8 | SET_HDRM_EN | `[0]` 0 forces HDRM_EN low, 1 lifts the force; lifting before `CONFIG_ROCI_HDRM_INHIBIT_S` of uptime is refused with `-EACCES`. As for RF_EN, the force only holds the release back. HDRM_EN high arms the release path and does not fire it, so its rise after the delay is no deployment |

---

## Appendix C – Reference Documents

1. CalPoly, "CubeSat Design Specification Rev. 14.1"
2. ECSS, "ECSS-E-ST-70-41C – Space engineering: Telemetry and telecommand packet utilization"
3. LibreCube, "SpaceCAN Standard" – https://librecube.gitlab.io/standards/spacecan/
4. libcsp, "CubeSat Space Protocol v2.1" – https://github.com/libcsp/libcsp
5. BAC Project, "bac-hardware" – https://codeberg.org/buildacubesat-project/bac-hardware
6. BAC Project, "bac-structure" – https://codeberg.org/buildacubesat-project/bac-structure
7. BAC Project, "bac-docs" – https://codeberg.org/buildacubesat-project/bac-docs
8. BAC Project, "bacBus Pinout v4r2" – bac-hardware/bacbus/
9. Zephyr Project – https://zephyrproject.org/
10. cubesat-resources.space, "Flight Software" – https://cubesat-resources.space/development/flight-software/
11. IETF, "RFC 8949 – Concise Binary Object Representation (CBOR)" – https://www.rfc-editor.org/rfc/rfc8949
12. NordicSemiconductor, "zcbor – CDDL-based CBOR library for Zephyr" – https://github.com/NordicSemiconductor/zcbor

---

## Appendix D – Revision History

| Version | Date | Author | Description |
|---------|------|--------|-------------|
| 0.1.0 | 2026-02-24 | G. Ito | Initial draft – node roles, modes, communication, FDIR |
| 0.2.0 | 2026-02-26 | G. Ito | Issue #6 response – assumptions, [PLANNED] tags, CBOR encoding, time fallback chain, responsibility matrix, roadmap, risks, acceptance criteria |
| 0.3.0 | 2026-02-27 | G. Ito | PR #7 review corrections – CM5 as Dev Kit v1 SBC (B1), 3V3_AUX power rail (B2), CAN hardware split bxCAN/MCP251863 (B3), bacBus v4r1 CAN_1/CAN_2 (B4), separate MCU carrier boards (B5) |
| 0.4.0 | 2026-06-24 | G. Ito | Design-to-implemented update. Active EPS controller now real (rail control, charger, NOMINAL/SAFE FSM, autonomous FDIR, dual-CAN failover, RTC and time, power alerts, telecommands, parameter read; boots on EPS v2r3). SBC F Prime framework documented (CspBridge with per-node NodeHk telemetry, C&DH/CCSDS backbone, HkCollector, CamCapture scaffold). Added the CSP application port allocation (including port 14 FUNC), the 64-byte HK packet layout, and the EPS telecommand set. New open questions in Appendix E. |
| 0.4.1 | 2026-08-28 | G. Ito | Corrections against the current hardware: bacBus updated to v4r2 (AD-8, § signal allocation, references) with the CAN H and L pin order corrected, the EPS ADC named as the ADS1115, and the v2r3.1 sample-board caveat recorded (the manual ADS1115 rework does not bind consistently). |
| 0.4.2 | 2026-11-12 | G. Ito | §9 Tier 1: the FDIR alerts of the EPS go through a queue and a sender thread of their own, so the health loop never waits on CSP (#234). |
| 0.4.3 | 2026-11-12 | G. Ito | SBC application components: HkCollector reads the BNO086 alone. The v2 carrier has no power monitor of its own, so the INA260 reads are gone. |
| 0.4.4 | 2026-11-12 | G. Ito | SBC application components: HkCollector reads the BNO086 over SPI1, the v2 carrier's bus for it, and its status says what is left: the reads on the carrier. |
| 0.4.5 | 2026-11-12 | G. Ito | R11: the SBC fails over the same way as the EPS, one way on a CAN 1 bus off. §5.5 and R11: an open CAN 1 raises no bus off, so neither node fails over on it; the heartbeat-driven switchover is for that case. |
| 0.4.6 | 2026-11-16 | G. Ito | §9 Tier 1: the power threshold alerts take the same queue and sender, so neither alert port holds the health loop and its watchdog pulses. |
| 0.4.7 | 2026-11-27 | Tiago Cabrita | §3 MCU-1: optional radio-app stream forwarding, provisional CSP port and queue/delivery semantics; selectable-node radio/GDS simulation in SUM-002. |
| 0.4.8 | 2026-12-07 | G. Ito | Appendix A housekeeping packet: the board temperature in 0.1 °C (`mcu_temp_dC` and `imu_temp_dC`, #297), and `sensor_stale` in its last reserved byte, set when a sensor read fails and its field repeats the last good reading (#303). |
| 0.4.9 | 2026-12-08 | G. Ito | Section 5.5: on a bus that acknowledges nothing each CAN frame of a CSP send waits at most `CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS` (#253), a frame given up on goes out once the bus acknowledges again, and a failed send counts twice in `can_err_count`. Section 9.4: that bound on the sender thread of the FDIR and power alerts. Appendix A: the interface the CAN counters come from. |
| 0.4.10 | 2026-12-16 | G. Ito | Section 3.2: HkCollector also reads the CM5's CPU temperature from thermal zone 0 into `cpuTemp`, in tenths of a degree (#334). |
| 0.4.11 | 2026-12-19 | M. Imboden | Section 2: Launch Target "No later than 2035" in place of "NET 2035" (#336). |
| 0.4.12 | 2026-12-24 | Haniyeh Budaqi | bacBus signal allocation: SAFE_MODE boots low and A_PAYLOAD_EN boots according to the CM5 role; both are EPS outputs (#335). |
| 0.4.13 | 2026-12-26 | G. Ito | Sections 3.5, 4.1, 7.3 and 9.4: SAFE keeps 3V3_MAIN on, and 5V_MAIN too while the CM5 is the OBC, unless 5V_MAIN is the rail that failed (#348). Section 7.3: the EPS firmware starts in NOMINAL. bacBus signal allocation and section 3.5: what EPS_OK says in SAFE. Section 9.4: `EXIT_SAFE` with a rail still bad starts its retries again. |

---

## Appendix E – Risks and Open Questions

| # | Risk / Open Question | Impact | Mitigation / Next Step |
|---|---------------------|--------|----------------------|
| R1 | MCP251863 Zephyr driver (`can_mcp251xfd`) has a silent init failure bug ([Zephyr #73586](https://github.com/zephyrproject-rtos/zephyr/issues/73586)) – affects CM5 only; MCU/EPS use bxCAN native | CAN bus may not initialize on CM5 | Monitor Zephyr issue; test with latest main; prepare workaround patch if needed |
| R2 | **Largely RESOLVED.** Active EPS controller (EPS Main Board v2r3 + Zephyr firmware) now implements rail control, autonomous SAFE mode, FDIR, and the local watchdog kick. Remaining gap: EPS power-cycling of other nodes is not wired. | Autonomous protection now exists; inter-node power switching still [PLANNED] | Bench-validate the EPS firmware (#96); design inter-node power switching for flight |
| R3 | MCU Carrier Boards (separate MCU-1 and MCU-2 boards) – redesign pending | Cannot test MCU CAN topology on flight hardware | Use dev kit boards (MicroMod ATP + CAN breakout) for initial testing |
| R4 | CAN bus never tested on CM5 Carrier Board | SBC CAN integration may have unknown issues | Prioritize CAN loopback test (IT-01) on CM5 board |
| R5 | SpaceCAN FreeRTOS reference implementation is archived, no Zephyr port exists | 3-6 month porting effort if SpaceCAN is selected | Evaluate CSP (existing Zephyr module) vs SpaceCAN porting cost before protocol decision |
| R6 | No link budget analysis for LoRa 868 MHz in LEO | RF link may not close at desired data rate | Perform link margin calculation before finalizing LoRa parameters |
| R7 | SBC (CM5) has no battery-backed RTC | Time is lost on every SBC power cycle | Rely on GNSS time via CAN from MCU-1; DS3231 RTC on MCU boards as fallback |
| R8 | Power budget not yet analyzed | All four nodes may not run simultaneously | Perform power budget analysis after EPS design; define power modes per subsystem |
| R9 | BNO086 IMU not functional on CM5 Carrier v1r1 (suspected clock issue) | No attitude data from SBC | Debug hardware issue; MCU-1/MCU-2 IMU can serve as backup |
| R10 | **RESOLVED.** Hybrid approach selected (CSP transport + SpaceCAN services) per BAC-FSW-TN-001 v0.2.1. | – | – |
| R11 | Dual-CAN failover is one-way and one-shot, on the EPS and on the SBC: no fail-back to the primary, and the redundant bus is not monitored after switching | A second fault on the redundant bus is undetected; no return to primary when it recovers; an open or cut CAN 1 takes a controller only to error passive and triggers no failover (§5.5) | Add redundant-bus monitoring and a fail-back policy (pending T6 on-bus validation) |
| R12 | **RESOLVED.** Every packed struct in `shared/include/bac/msg_defs.h` carries a `static_assert` on its wire size, and `scripts/check-wire-structs.py` fails pre-commit on one that does not. | – | – |
| R13 | **RESOLVED.** The rail enable bits are derived from `enum bac_pwr_rail` by `roci_pwr_rail_en_bit()` (`shared/include/bac/pwr_rails.h`), and Appendix A tables the full mapping. | – | – |
| R14 | The EPS CSP node (1) has no CAN hardware on the v1r1 SBC dev board, and the SH-2 IMU path depends on the real carrier | CAN and IMU paths only validate on the real BAC carrier, not the stock dev board | Validate CAN and IMU on the assembled carrier; track EPS bench bring-up in #96 |
