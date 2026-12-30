# MCU MicroMod Carrier Board Single v1

**Subsystem**: MCU carrier (small and medium nodes)<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/micromod-single-v1r1](https://bac.page/micromod-single-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-11-06
- **Release**: [mcu-micromod-carrier-board-single-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-carrier-board-single-v1r1)
- **Artifacts**:
    - **Schematics**: Included (PDF)
    - **Gerbers, Drill and Centroid**: Included (ZIP)
    - **BOM**: Included (CSV, HTML)
    - **Instructions**:
        - **Ordering**: Included (PCBWay: MD)
        - **Sourcing**: Not Included
        - **Assembly**: Included (PCBWay: MD)
    - **3D Model**: Included (STEP)
    - **3D Render**: Included (WebP)

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-carrier-board-single-v1r1/bac-mcu-micromod-carrier-board-single-v1r1-render.webp)

## Table of Contents

1. [Overview](#1-overview)
2. [Block Diagram](#2-block-diagram)
3. [Specifications](#3-specifications)
4. [Key Components](#4-key-components)
5. [Connectors and Interfaces](#5-connectors-and-interfaces)
6. [On-Board Functions](#6-on-board-functions)
    - 6.1 [Power](#61-power)
    - 6.2 [CAN](#62-can)
    - 6.3 [I2C Peripherals](#63-i2c-peripherals)
    - 6.4 [SPI Peripherals](#64-spi-peripherals)
    - 6.5 [UART Multiplexer](#65-uart-multiplexer)
    - 6.6 [USB](#66-usb)
7. [MicroMod Processor Pinout](#7-micromod-processor-pinout)
    - 7.1 [Pin Allocation](#71-pin-allocation)
    - 7.2 [Processor Board Support](#72-processor-board-support)
8. [I2C Address Table](#8-i2c-address-table)
    - 8.1 [I2C Bus 1](#81-i2c-bus-1)
    - 8.2 [I2C Bus 2](#82-i2c-bus-2)
9. [Configurable Components](#9-configurable-components)
10. [Test Points, Indicators & Buttons](#10-test-points-indicators--buttons)
    - 10.1 [Test Points](#101-test-points)
    - 10.2 [Indicators](#102-indicators)
    - 10.3 [Buttons](#103-buttons)
    - 10.4 [Jumpers](#104-jumpers)
11. [Known Limitations & Design Decisions](#11-known-limitations--design-decisions)
12. [Revision History](#12-revision-history)
13. [Notes](#13-notes)
14. [License](#14-license)
15. [Contributing](#15-contributing)
16. [Supporting This Project](#16-supporting-this-project)

## 1. Overview

The MCU MicroMod Carrier Board Single hosts one SparkFun MicroMod processor board and one MicroMod function board as a small or medium node on the bacBus. It has no MCU of its own; the processor board supplies the compute, the carrier supplies everything a node needs around it: two CAN buses, protected 3V3 and 5V power from either USB or the bacBus, an RTC with backup cell, a magnetometer, a power monitor, an I/O expander for the bacBus control lines and an optional SPI FRAM.

It uses bacBus pinout v4r2 and connects on the Ym side (connectors A1 on Zp and A2 on Zm).

The pin allocation was chosen so that the SparkFun MicroMod STM32 (STM32F405), the Teensy MicroMod (i.MX RT1062) and the SparkFun MicroMod nRF52840 all work without hardware changes. ESP32 processor boards are not a target. A Build a CubeSat STM32F405 processor board respin will close the remaining gaps (see 11.).

## 2. Block Diagram

```mermaid
flowchart TB
    subgraph bus [bacBus A1 / A2, Ym side]
        BUS5[A_VREG_5V]
        BUS3[A_VREG_3V3]
        CANA[CAN 1]
        CANB[CAN 2]
        CTRL[Control lines, SYNC_PULSE]
    end
    USB[USB-C J501] --> VBUS[5V_USB]
    VBUS --> LDO[TLV75533 3V3 LDO]
    VBUS --> MUX5[TPS2121 5V source select]
    BUS5 --> MUX5
    LDO --> MUX3[TPS2121 3V3 source select]
    BUS3 --> MUX3
    MUX5 --> EF5[TPS259814 eFuse] --> SH5[INA3221 CH2] --> R5V[+5V]
    MUX3 --> EF3[TPS259814 eFuse] --> SH3[INA3221 CH1] --> R3V3[+3V3]
    R3V3 --> PROC[MicroMod processor J101]
    R3V3 --> FUNC[MicroMod function J201]
    R5V --> FUNC
    USB --> PROC
    CANA --> TRXA[TCAN334G A]
    CANB --> TRXB[TCAN334G B]
    TRXA --> CMUX[SN74LVC157A CAN mux]
    TRXB --> CMUX
    CMUX --> PROC
    CMUX --> MCP[MCP2518FD + SiT5000 40 MHz]
    MCP -- SPI_1 --> PROC
    FRAM[CY15B102Q FRAM] -- SPI_1 --> PROC
    FUNC -- SPI_1, I2C_1, USB host --> PROC
    FUNC -- UART_1, DFU UART --> UMUX[TMUX1309A UART mux]
    J701[J701 UART breakout] --> UMUX
    UMUX -- UART_1 --> PROC
    PER[RV-3032-C7 RTC, LIS2MDL, INA3221, TCAL9538] -- I2C_2 --> PROC
    CTRL --> PER
    SWD[SWD J102] --> PROC
```

## 3. Specifications

- **Dimensions**: 85 mm × 85 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 6
- **Copper Weight**: 1 oz outer, 1 oz inner
- **Stackup**: [PCBWay standard 6-layer](../../resources/pcbway-stackups/PCBWay-6L-O1oz-I1oz-stackup.pdf).
    1. F.Cu – Signal, power
    2. In1.Cu – GND
    3. In2.Cu – Power (+3V3 plane, power routing)
    4. In3.Cu – Signal, GND fill
    5. In4.Cu – GND
    6. B.Cu – Signal, power
- **Impedance Targets**: Set by net class: 90 Ω differential for USB, 120 Ω differential for CAN, 50 Ω single-ended for SPI, I2C and UART.
- **Mounting**: In the stack with PCB holders for development, or PCB clamps for qualification and flight
- **Stacking**: bacBus connection on Ym side using bacBus pinout v4r2
- **ECAD**: Schematic and layout created in KiCad 10.0.

## 4. Key Components

| Designator | Part | Function | Grade | Upgrade Path |
|---|---|---|---|---|
| J101 | Amphenol MDT420E01001 | MicroMod processor socket, M.2 Key E | Industrial | – |
| J201 | Amphenol MDT420E01001 | MicroMod function socket, M.2 Key E | Industrial | – |
| J9001, J9002 | Amphenol MDT350M01001VT | bacBus connectors, M.2 Key M | Industrial | – |
| U901, U1001 | TI TCAN334G | CAN transceivers A and B, 5 Mbit/s | Industrial | TCAN3404DDFRQ1 (automotive, DDF package: check the land pattern; STB pull-up instead of pull-down), see 11. for pin-compatible variants |
| U801 | TI SN74LVC157ABQBR | CAN controller multiplexer | Industrial | SN74LVC157AWBQBRQ1 (automotive) |
| U803 | Microchip MCP2518FDT-E/QBB | Second CAN FD controller, SPI | Automotive | – |
| U802 | SiTime SiT5000AI-2E-33N0-40.000000X | 40 MHz TCXO for the MCP2518FD | Industrial | SiT8924B (automotive XO), see 11. |
| U402, U404 | TI TPS2121RUX | 5V and 3V3 source selection, USB preferred | Industrial | – |
| U401, U403 | TI TPS259814ARPWR | 5V and 3V3 eFuses, auto-retry | Industrial | – |
| U406 | TI TLV75533PDBV | 3V3 LDO from USB VBUS | Industrial | TLV73333PQDBVRQ1 (automotive, 300 mA max) |
| U405 | TI INA3221 | Three-channel power monitor | Industrial | INA3221AQRGVRQ1 (automotive) |
| R426, R430, R427 | Littelfuse L4CC0306QLR050FNR | 50 mΩ Kelvin shunts | Commercial | – (accepted for flight, no AEC-Q200 L4CC 0306) |
| U301 | Micro Crystal RV-3032-C7 | RTC with backup switchover and trickle charger | Automotive | – |
| BT301 | Keystone 2998 with Seiko MS621T | RTC backup cell holder and cell | Industrial | – |
| U302 | Infineon CY15B102Q-SXET | 2 Mbit SPI FRAM, DNP by default | Automotive | CYEL15B102Q-SXM (NewSpace, radiation tested) |
| U303 | ST LIS2MDL | Three-axis magnetometer | Consumer | IIS2MDCTR (industrial, 10-year longevity) |
| U601 | TI TCAL9538RSVR | I/O expander for the bacBus control lines | Industrial | – |
| U701 | TI TMUX1309ABQBR | UART multiplexer, dual 4:1 (function board DFU and breakout) | Industrial | TMUX1309A-Q1 (automotive) |
| D501, D502, D901, D1001 | TI ESD751, ESD752 | USB and CAN ESD protection | Industrial | ESD751DYARQ1, ESD2CAN24DBZRQ1 (automotive) |

Upgrade paths fit the existing footprint unless noted. Details, datasheet references and further alternatives are in the [IC catalog](../../resources/catalog/ics/).

## 5. Connectors and Interfaces

- **bacBus A (Ym)**: J9001 (A1, Zp) and J9002 (A2, Zm), Amphenol MDT350M01001VT, pinout v4r2. The two connectors are mirrored (J9002 rotated by 180°). B1 and B2 (Yp side) are not fitted.
- **J101 MicroMod processor socket**: Amphenol MDT420E01001, M.2 Key E, with M2.5 solder spacer MP101.
- **J201 MicroMod function socket**: Amphenol MDT420E01001, M.2 Key E, with M2.5 solder spacers MP201 and MP202. The function board's CAN-TX/CAN-RX (41/43), EEPROM_WP (40) and USB_VIN (70) are not connected.
- **J501 USB-C**: JAE DX07S016JA1R1500, USB 2.0 device port of the processor board and 5V input. CC pull-downs R501/R502 5k1 (UFP).
- **J102 SWD**: Cortex 10-pin, Samtec FTSH-105-01-F-D-RA-K (right-angle, through-hole) on a hybrid footprint that also takes a Tag-Connect cable. SWDIO, SWCLK, RESET; SWO is not routed.
- **J701 UART breakout**: 1×4 2.54 mm pin header (DNP, solder one in when needed). TX1, RX1, ~SEL, GND. A 2.54 mm jumper on pins 3–4 routes UART_1 here, see 6.5.
- **J9101 bacBus GPIO breakout**: 2×8 1.27 mm socket (DNP), A_GPIO_1 to A_GPIO_16. Non-sequential pin order due to routing; the mapping is in the table below and on the front silkscreen.
- **Communication**:
    - CAN A and CAN B (bacBus), either from the processor's CAN controller or from the MCP2518FD, selected by the mux
    - I2C_1 (MicroMod I2C, pins 12/14): function board
    - I2C_2 (MicroMod I2C1, pins 51/53): RTC, magnetometer, power monitor, expander
    - SPI_1 (MicroMod SPI, pins 57/59/61): function board, MCP2518FD, FRAM, separate chip selects
    - UART_1 (MicroMod UART1, pins 17/19): function board or J701 via the UART multiplexer
    - USB device (pins 3/5) to J501, USB host (pins 35/37) to the function board

**J9101 pinout**:

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | A_GPIO_1 | 9 | A_GPIO_5 |
| 2 | A_GPIO_16 | 10 | A_GPIO_12 |
| 3 | A_GPIO_2 | 11 | A_GPIO_6 |
| 4 | A_GPIO_15 | 12 | A_GPIO_9 |
| 5 | A_GPIO_3 | 13 | A_GPIO_7 |
| 6 | A_GPIO_14 | 14 | A_GPIO_10 |
| 7 | A_GPIO_4 | 15 | A_GPIO_8 |
| 8 | A_GPIO_13 | 16 | A_GPIO_11 |

## 6. On-Board Functions

### 6.1. Power

| Rail | Sources | Selection | Protection | Monitoring |
|---|---|---|---|---|
| +5V | USB VBUS, bacBus A_VREG_5V | U402 TPS2121, USB preferred, falls back to the bus below about 4.4 V | U401 TPS259814A, 1.40 A, auto-retry | INA3221 CH2, R430 50 mΩ |
| +3V3 | U406 TLV75533 from USB VBUS, bacBus A_VREG_3V3 | U404 TPS2121, USB preferred, falls back to the bus below about 2.9 V | U403 TPS259814A, 1.40 A, auto-retry | INA3221 CH1, R426 50 mΩ |

- The TPS2121 current limit (R401/R414 62k, about 1.87 A) is above the eFuse limit so the eFuse trips first.
- The TPS2121 overvoltage lockout is about 6.0 V on the 5V input and about 4.05 V on the 3V3 input.
- The eFuses auto-retry (ITIMER R402/R415 22k, C403/C411 4n7).
- +3V3 feeds the processor board. A trip on this rail resets the node.
- Both eFuses ship always-on: JP401 and JP402 are open and R408/R417 hold EN1/EN2 high.
- **5V external control (JP401, three-pad)**: pad 1 is EN1, pad 2 is bacBus A_PAYLOAD_EN (expander P5), pad 3 is R409 10k to GND. Close 1–2 to let A_PAYLOAD_EN switch the 5V eFuse. Close 2–3 to bias A_PAYLOAD_EN low by default. Close both for external control that defaults to off.
- With only 1–2 closed, R408 (100k to +3V3_MUX) pulls A_PAYLOAD_EN high whenever nothing drives it, so the 5V rail comes up on and the pull-up also reaches the bus line. Close 2–3 as well unless another node biases A_PAYLOAD_EN.
- **3V3 external control (JP402)**: close to let the processor's 3.3V_EN pin switch the 3V3 eFuse. This is a latch-off: the processor can only switch its own supply off, and the rail stays off until the carrier is power cycled. Full off/on cycling is being evaluated for v2.
- Pin-compatible variants of the TPS259814A: latching (TPS25981L) and with an external FET driver (TPS259813x), see datasheet rev. C, p. 3.
- INA3221 channel 3 (R427) is free for the user at TP401 (IN+) and TP402 (IN-). WARNING and CRITICAL of all channels are wire-ORed on PWR_ALERT to expander P6 (R429 10k pull-up).
- bacBus 3V3_BKP is not connected on this board.
- bacBus VBAT is only brought to TP106.

### 6.2. CAN

CAN A (U901) is bacBus CAN 1 (A_CAN_1_P/N), CAN B (U1001) is bacBus CAN 2 (A_CAN_2_P/N). Both transceivers are TI TCAN334G. SHDN (pin 5) is tied to GND. STB (pin 8) is driven by the processor (G6 for CAN A, pin 49 for CAN B) and has an internal pull-down, so an undriven STB means normal mode.

**Controller multiplexer** (U801 SN74LVC157A, select CAN_MUX on G5, R803 pulls it low):

| CAN_MUX | CAN A (bus CAN 1) | CAN B (bus CAN 2) |
|---|---|---|
| low (default) | MCP2518FD | processor CAN |
| high | processor CAN | MCP2518FD |

Truth table: SN74LVC157A datasheet SCAS292S, Section 6.3 (p. 9). Set the mux before enabling the transceivers and only switch while both controllers are stopped.

- **STM32 and Teensy**: set CAN_MUX high (native CAN on A, MCP2518FD on B).
- **nRF52840**: no CAN controller of its own, so one bus at a time through the MCP2518FD: CAN_MUX low for CAN A, high for CAN B. Keep the other transceiver in standby.

**Undriven processor TX**: the mux inputs have no pull-ups on v1r1 (R801/R802 are not on the PCB, see 9.4), and the SN74LVC157A inputs must not float (SCAS292S, p. 5). The TCAN334G's internal TXD pull-up only sees the mux output, which is always driven. While the processor's CAN TX (pin 43) is high impedance (reset, boot, before the CAN driver runs, or permanently on the nRF52840), the transceiver it is muxed to sees an undefined TXD; with the default mux that is CAN B. Drive that transceiver's STB high as early as possible in firmware and release it only once the controller is configured: in standby the driver is off and TXD is ignored (TCAN334G datasheet SLLSEQ7F, Section 6.4.4, p. 23). Until firmware runs, STB's internal pull-down keeps the transceiver in normal mode, and only the TXD dominant timeout (1.2 ms to 3.8 ms, p. 9) limits a stuck dominant.

**Second controller**: U803 MCP2518FD on SPI_1 with SPI_1_~CS1 (G12) and SPI_1_~INT1 (G13), clocked by U802 SiT5000 40 MHz TCXO (OSC1 input, no crystal). INT0/INT1 and CLKO are not connected; see 11. for CLKO.

**Termination**: JP901 (CAN A) and JP1001 (CAN B) are three-pad solder jumpers for split termination (2 × 60.4 Ω, 4n7 to GND). Open by default. Close both gaps (A–C and B–C) on the two end nodes of each bus only.

**ESD**: D901/D1001 ESD752 on the bus lines, 100 Ω series resistors on the TXD/RXD lines.

**Bit rate**: run both buses as classical CAN while any STM32F405 node (bxCAN) is on them. bxCAN is not CAN FD tolerant.

### 6.3. I2C Peripherals

All on I2C_2 (MicroMod I2C1, pull-ups R108/R109 2k2):

- **U301 Micro Crystal RV-3032-C7 RTC**: backup from BT301 (Seiko MS621T, charged through the RTC's trickle charger, R301 1k series). EVI input on SYNC_PULSE (1 Hz from the bacBus, R110 1k series) for timestamping or synchronization. CLKOUT is not routed. JP101 can feed the backup cell to the processor's RTC_3V pin (72), see 10.4.
- **U303 ST LIS2MDL** magnetometer, I2C mode (CS tied high), DRDY not connected.
- **U405 TI INA3221** power monitor, see 6.1.
- **U601 TI TCAL9538** I/O expander on the bacBus control lines:

| Port | Net | Direction | Notes |
|---|---|---|---|
| P0 | A_EPS_OK | in | |
| P1 | SAFE_MODE | in | |
| P2 | A_3V3_BKP_EN | in | driven by the EPS; out only as a bench stand-in without an EPS |
| P3 | HDRM_EN | in | driven by the EPS; out only as a bench stand-in without an EPS |
| P4 | RF_EN | in | driven by the EPS; out only as a bench stand-in without an EPS |
| P5 | A_PAYLOAD_EN | in | driven by the EPS; out only as a bench stand-in without an EPS. R409 10k pull-down via JP401 2–3; switches the 5V eFuse via JP401 1–2 |
| P6 | PWR_ALERT | in | active low, INA3221 WARNING and CRITICAL, R429 10k pull-up |
| P7 | USER_LED | out | D103 via R103, R610 10k pull-down |

Bias resistors R603 to R610 are three-pad resistor jumpers (pull-up or pull-down). Only R610 is fitted, as a 10k pull-down on USER_LED (pads 1–2), so the LED stays off and P7 doesn't float while the expander is in reset or unconfigured. R603 to R609 are DNP so the carrier doesn't bias bacBus lines shared with other nodes: the EPS drives A_3V3_BKP_EN, HDRM_EN, RF_EN and A_PAYLOAD_EN and holds them low with its own pull-downs. A node that needs one of these lines switched asks the EPS over CAN (CSP); see the [EPS main board README](../../eps/main-board/README.md), section 8. P0 to P5 float until something on the bus or firmware drives them. Without an EPS in the stack, fit R607 as a 10k pull-down on RF_EN (pads 1–2). For bench tests without an EPS, also fit R603 and R604 as pull-ups on A_EPS_OK and SAFE_MODE: the expander's internal pull-ups can't be enabled on Zephyr 3.7.1 (`gpio_pca953x.c:203` returns `-ENOTSUP`, see [bac-software#193](https://codeberg.org/buildacubesat-project/bac-software/issues/193)). The expander's RESET is on MicroMod A1 (pin 38) with R602 10k pull-up.

**Shared interrupt line**: the RTC INT, the expander INT and the function board I2C_INT are wire-ORed on MicroMod I2C_INT (pin 16) with R201 10k as the only pull-up (R302 and R601 are redundant with R201; they are in the schematic only, not on the PCB). All three sources are open-drain. Firmware must check every source on both I2C buses when the line goes low and keep servicing until it releases.

### 6.4. SPI Peripherals

SPI_1 (MicroMod SPI, pins 57 SCK, 59 PICO, 61 POCI) is shared by three devices with separate chip selects, all with 10k pull-ups:

| Chip select | MicroMod pin | Device | Pull-up |
|---|---|---|---|
| SPI_1_~CS1 | 50 (G12) | U803 MCP2518FD | R805 |
| SPI_1_~CS2 | 55 (SPI_CS) | function board F1/CS | R202 |
| SPI_1_~CS3 | 63 (G10) | U302 FRAM | R304 |

The FRAM's SO has a 22 Ω series resistor (R303). A function board SPI device must tri-state its data output when not selected. U302 is DNP by default; fit it when the node needs non-volatile storage.

### 6.5. UART Multiplexer

UART_1 (MicroMod UART1) is routed through U701, a TI TMUX1309A dual 4:1 analog multiplexer, so that MicroMod function boards with the DFU UART routing work. Channel A switches the processor's TX1 (DA), channel B its RX1 (DB). ~EN is tied to GND, so the mux is always enabled.

| F1_DFU_~EN (A1) | ~SEL (A0) | Active path |
|---|---|---|
| low | low | S0, no path (S0A/S0B open) |
| low | high | S1, function board DFU UART |
| high | low | S2, J701 breakout UART |
| high | high | S3, function board UART (default) |

Both select lines are pulled high by R701/R702 100k. F1_DFU_~EN is driven by the function board (DFU_ACTIVE), ~SEL is on J701 pin 3, so pulling it to GND on the breakout header routes UART_1 to J701. Truth table: TMUX1309A datasheet SCDS477A, Table 8-2 (p.29). On-resistance is 120 Ω typical, 330 Ω max at 3.3 V (p.10). C701 (100 nF) decouples VDD.

**Using J701**: pin 3 only ever needs to be pulled low; left open, R702 keeps the normal routing. To talk to the processor's UART_1 from outside:

1. Solder a 1×4 2.54 mm pin header into J701 (DNP) and put a 2.54 mm jumper on pins 3 (~SEL) and 4 (GND).
2. Connect a 3.3 V USB-UART adapter with female jumper wires: adapter RX to pin 1 (processor TX1), adapter TX to pin 2 (processor RX1), GND to pin 4.
3. Power the carrier from USB or the bacBus. J701 has no supply pin.

While J701 is selected, the function board has no UART. Remove the jumper before flashing a function board over DFU: with both selects low the mux connects nothing.

| J701 pin | Signal | Direction (processor) |
|---|---|---|
| 1 | TX1 | out |
| 2 | RX1 | in |
| 3 | ~SEL | pull to GND to select J701 |
| 4 | GND | – |

### 6.6. USB

J501 is a USB 2.0 device port. D+/D- go to the processor's USB pins (3/5) through D502 ESD752, VBUS to the processor's USB_VIN (pin 9), to the 5V source selection and to the 3V3 LDO. D501 ESD751 on VBUS. The processor's USB host pins (35/37) are passed to the function board.

## 7. MicroMod Processor Pinout

### 7.1. Pin Allocation

Dir is seen from the processor board. Function board nets are numbered by function board slot (1-indexed) to leave room for a dual-function variant: D1, PWM1 and ADC1 on pins 10, 32 and 34 are slot 1's signals, not MicroMod D1 (18) or PWM1 (47).

| Pin | MicroMod | Net | Dir | Function | Notes |
|---|---|---|---|---|---|
| 3, 5 | USB_D+, USB_D- | MCU_USB_DEVICE_DP/DN | IO | USB-C J501 | |
| 4 | 3.3V_EN | MCU_3V3_EN | O | 3V3 eFuse enable | only with JP402 closed |
| 6 | RESET | ~RESET | IO | SW101, J102, function board DFU_RST | |
| 8 | G11 | – | – | not connected | TP111 not on the PCB |
| 9 | USB_VIN | +5V_USB | – | USB VBUS to the processor | |
| 10 | D0 | D1 | I | function board F0/INT | |
| 11 | BOOT | ~BOOT | I | SW102, function board DFU_BOOT | |
| 12, 14 | I2C_SDA, I2C_SCL | I2C_1 | IO | function board | R104/R106 2k2 |
| 13, 15 | RTS1, CTS1 | UART_1_RTS/CTS | IO | function board flow control | |
| 16 | I2C_INT | I2C_1_~INT | I | shared interrupt: RTC, expander, function board | R201 10k, open-drain sources |
| 17, 19 | TX1, RX1 | UART_1 | IO | UART multiplexer | |
| 18 | D1 | F1_EN | O | function board PWR_EN | R105 2k2 pull-down, default off |
| 20, 22 | RX2, TX2 | – | – | TP123, TP124 | |
| 21, 23 | SWDCK, SWDIO | – | IO | J102 | |
| 32 | PWM0 | PWM1 | O | function board F2/PWM | |
| 34 | A0 | ADC1 | I | function board A0 | |
| 35, 37 | USBHOST_D+/D- | USB_HOST | IO | function board | |
| 38 | A1 | I2C_2_~RESET | O | TCAL9538 RESET | R602 10k pull-up |
| 40, 42, 44, 46, 48 | G0 to G4 | GPIO0 to GPIO4 | IO | function board F3 to F7 | |
| 41, 43 | CAN-RX, CAN-TX | MCU_CAN_1 | IO | CAN multiplexer | |
| 47 | PWM1 | SYNC_PULSE | I | 1 Hz from the bacBus, shared with RTC EVI | R110 1k series |
| 49 | BATT_VIN/3 | A_CAN_2_STB | O | TCAN334 B standby | GPIO output, no divider on this board |
| 50 | G12 (AUD_BCLK) | SPI_1_~CS1 | O | MCP2518FD CS | R805 10k |
| 51, 53 | I2C_SDA1, I2C_SCL1 | I2C_2 | IO | RTC, LIS2MDL, INA3221, TCAL9538 | R108/R109 2k2 |
| 52 | G13 (AUD_LRCLK) | SPI_1_~INT1 | I | MCP2518FD INT | R804 10k |
| 54 | G14 (AUD_IN) | – | – | TP114 | |
| 55 | SPI_CS | SPI_1_~CS2 | O | function board F1/CS | R202 10k |
| 56, 58 | G15, G16 | – | – | TP115, TP116 | |
| 57, 59, 61 | SPI_SCK, SPI_SDO, SPI_SDI | SPI_1 | IO | function board, MCP2518FD, FRAM | |
| 60, 62, 64 | SPI_SCK1, SDO1, SDI1 | – | – | not connected | TP121, TP119, TP120 not on the PCB |
| 70 | SPI_CS1 | – | – | TP122 | |
| 63 | G10 | SPI_1_~CS3 | O | FRAM CS | R304 10k |
| 65, 67, 69 | G9, G8, G7 | – | – | TP109, TP108, TP107 | |
| 66, 68 | SDIO_DATA1, SDIO_DATA2 | – | – | TP117, TP118 (alternative PWR_EN pads) | |
| 71 | G6 | A_CAN_1_STB | O | TCAN334 A standby | |
| 72 | RTC_3V | – | I | JP101 | open by default |
| 73 | G5 | CAN_MUX | O | SN74LVC157A select | R803 10k to GND |

### 7.2. Processor Board Support

Processor-side pins for the signals the carrier uses. "–" means the processor board leaves the MicroMod pin unconnected.

| Pin | Carrier function | SparkFun STM32F405 | Teensy MicroMod (pin / pad) | SparkFun nRF52840 |
|---|---|---|---|---|
| 4 | 3.3V_EN (JP402) | – | 28 / EMC_32 | P1.15 |
| 10 | function board INT | PC0 | 4 / EMC_06 | P0.27 |
| 13, 15 | UART_1 RTS/CTS | – | – | P1.02 / P1.09 |
| 16 | shared I2C INT | PB1 | 29 / EMC_31 | P0.15 |
| 18 | F1_EN | PC1 | 5 / EMC_08 | P1.08 |
| 21, 23 | SWD | PA14 / PA13 | – | SWDCLK / SWDIO |
| 35, 37 | USB host | PB15 / PB14 | USB2 | – |
| 38 | expander RESET | PB0 | 15 / AD_B1_03 | P0.05 |
| 40 to 48 | GPIO0 to GPIO4 | PD2, PA8, PA0, PC8, PC9 | 40 to 44 / B0_04 to B0_08 | P0.29, P0.03, P1.13, P1.12, P1.11 |
| 41, 43 | processor CAN | PB8 / PB9 (CAN1) | 30 / 31 (FlexCAN3) | – |
| 47 | SYNC_PULSE | PC7 | 2 / EMC_04 | P0.16 |
| 49 | CAN B STB | PA1 | 22 / AD_B1_08 | P0.30 |
| 50 | MCP2518FD CS | PB3 (JTDO) | 21 / AD_B1_11 | P0.25 |
| 52 | MCP2518FD INT | PA4 (SPI1_NSS) | 20 / AD_B1_10 | P0.26 |
| 55 | function board CS | PC4 | 10 / B0_00 | P0.20 |
| 63 | FRAM CS | PB13 (OTG_HS VBUS) | 33 / EMC_07 | P0.10 (NFC2) |
| 71 | CAN A STB | PC2 | 6 / B0_10 | P1.06 |
| 72 | RTC_3V (JP101) | – | V_BATT | 3.3 V rail, never close JP101 |
| 73 | CAN_MUX | PC13 | 45 / B0_09 | P0.17 |

Board-specific notes:

- **SparkFun STM32F405**: no second SPI, UART2, flow control, 3.3V_EN, RTC_3V or G7 to G9. PB3 (pin 50) is JTDO after reset; configure it as GPIO and do not let JTAG claim it (R805 holds the CS high until then). PC13 (pin 73) is a weak-drive RTC-domain pin, fine for the static mux select. PA4 (pin 52) is SPI1_NSS; use software NSS. PB13 (pin 63) is the USB OTG HS VBUS sense; disable hardware VBUS sensing if USB host is used. Brown-out reset is off by default; set BOR level 3 in the option bytes.
- **Teensy MicroMod**: the carrier's RESET line is the Teensy's ON/OFF pin; holding SW101 for 5 s powers the Teensy off. BOOT is the PROGRAM pin. No SWD; debug over USB or UART. RTC_3V (pin 72) is V_BATT, so JP101 may be closed.
- **SparkFun nRF52840**: no CAN controller; the MCP2518FD is its only one, so one bus at a time (CAN_MUX low: CAN A, high: CAN B, see 6.2). Pin 43 is unconnected on this board, so keep the transceiver muxed to the processor in standby. P0.10 (pin 63) is an NFC pin; set UICR.NFCPINS for GPIO. Pin 72 is that board's 3.3 V rail; never close JP101.

## 8. I2C Address Table

I2C_1 (MicroMod I2C, pins 12/14) only goes to the function board. I2C_2 (MicroMod I2C1, pins 51/53) carries the carrier's peripherals. Both buses have 2k2 pull-ups to +3V3 on the carrier (R104/R106 and R108/R109).

### 8.1. I2C Bus 1

No fixed devices. Function board devices only.

### 8.2. I2C Bus 2

| Device | Designator | Function | Binary | Hex | Dec |
|---|---|---|---|---|---|
| LIS2MDL | U303 | Magnetometer | 0011110 | 0x1E | 30 |
| INA3221 | U405 | Power monitor, A0 = GND | 1000000 | 0x40 | 64 |
| RV-3032-C7 | U301 | RTC | 1010001 | 0x51 | 81 |
| TCAL9538 | U601 | I/O expander, A0 = A1 = GND | 1110000 | 0x70 | 112 |

## 9. Configurable Components

### 9.1. Source Selection (U402, U404, TPS2121)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R401, R414 | 62k | Current limit | about 1.87 A; 47k gives about 2.37 A. Keep above the eFuse limit. |
| R404/R405, R418/R419 | 47k/62k | Priority threshold on the USB input | switchover to the bus at about 4.4 V (5V) and 2.9 V (3V3) |
| R406/R407, R420/R421 | 47k/47k | CP2 threshold on the bus input | |
| R410/R411, R422/R423 | 47k/10k, 62k/22k | Overvoltage lockout, USB input | about 6.0 V (5V), 4.05 V (3V3) |
| R412/R413, R424/R425 | 47k/10k, 62k/22k | Overvoltage lockout, bus input | |

### 9.2. eFuses (U401, U403, TPS259814A)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R403, R416 | 4k7 | Current limit | 1.40 A |
| R402/C403, R415/C411 | 22k / 4n7 | ITIMER, auto-retry timing | |
| R408, R417 | 100k | EN1/EN2 pull-up to +3V3_MUX | rails on by default |
| JP401 | open | Three-pad: 1 EN1, 2 A_PAYLOAD_EN, 3 R409 | 1–2: EN1 follows A_PAYLOAD_EN; 2–3: R409 pull-down on A_PAYLOAD_EN |
| R409 | 10k | A_PAYLOAD_EN pull-down | only with JP401 2–3 closed |
| JP402 | open | EN2 follows the processor's 3.3V_EN (pin 4) | latch-off, see 6.1 |

### 9.3. Power Monitor (U405, INA3221)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R426, R430, R427 | 50 mΩ | Shunts CH1 (+3V3), CH2 (+5V), CH3 (user) | 1 LSB = 40 µV / 50 mΩ = 0.8 mA |
| R428 | 10k, DNP | PV pull-up | PV unused |
| R429 | 10k | PWR_ALERT pull-up | |

### 9.4. CAN (U801, U901, U1001, U803)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R803 | 10k, pads 1–2 (GND) | CAN_MUX default | resistor jumper; move to pads 1–3 (+3V3) for the swapped mapping without firmware |
| JP901, JP1001 | open | Split termination CAN A, CAN B | close A–C and B–C on end nodes |
| R801, R802 | – | TX pull-ups on the mux inputs (MCP2518FD, processor) | in the schematic only, excluded from the v1r1 board. r2 removes R801 and fits R802 (processor TX). See 6.2 for the undriven processor TX |
| R804, R805 | 10k | MCP2518FD INT and CS pull-ups | |

### 9.5. I/O Expander (U601, TCAL9538)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R610 | 10k, pads 1–2 (GND) | USER_LED (P7) bias | LED off until firmware drives P7 |
| R603 to R609 | DNP | Port bias resistors | P0 to P5 are bacBus lines, leave unbiased with an EPS in the stack; P6 has R429. Without an EPS: R607 10k on pads 1–2 (RF_EN pull-down), R603/R604 as pull-ups on bench carriers (see 6.3) |
| R602 | 10k | RESET pull-up | |
| R201 | 10k | Shared interrupt pull-up (pin 16) | R302 (RTC) and R601 (expander) are in the schematic only, not on the PCB |

### 9.6. RTC (U301, RV-3032-C7)

| Ref | Default | Function | Notes |
|---|---|---|---|
| JP101 | open | Backup cell to the processor's RTC_3V (pin 72) | see 10.4 |
| R301 | 1k | Series resistor to the backup cell | trickle charge path |
| R110 | 1k | SYNC_PULSE series resistor | protects the EVI input and pin 47 |

### 9.7. UART Multiplexer (U701, TMUX1309A)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R701 | 100k | F1_DFU_~EN pull-up (A1) | |
| R702 | 100k | ~SEL pull-up (A0) | pull low on J701 pin 3 for the breakout UART |

### 9.8. Function Board (J201)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R105 | 2k2 | F1_EN pull-down | function board off until the processor drives pin 18 high |
| R202 | 10k | SPI_1_~CS2 pull-up | |
| TP117, TP118 | – | SDIO_DATA1/2 pads | alternative PWR_EN routing for processor boards without D1 |

## 10. Test Points, Indicators & Buttons

### 10.1. Test Points

| Ref | Net | Function |
|---|---|---|
| TP101 | +3V3 | 3V3 rail after the eFuse |
| TP102 | +5V | 5V rail after the eFuse |
| TP103 | +5V_USB | USB VBUS |
| TP104 | A_VREG_3V3 | bacBus 3V3 |
| TP105 | A_VREG_5V | bacBus 5V |
| TP106 | VBAT | bacBus battery |
| TP107 | G7 | MicroMod 69 |
| TP108 | G8 | MicroMod 67 |
| TP109 | G9 | MicroMod 65 |
| TP114 | G14 | MicroMod 54 |
| TP115 | G15 | MicroMod 56 |
| TP116 | G16 | MicroMod 58 |
| TP117 | SDIO_DATA1 | MicroMod 66, alternative F1 PWR_EN |
| TP118 | SDIO_DATA2 | MicroMod 68, alternative F2 PWR_EN |
| TP122 | SPI_CS1 | MicroMod 70 |
| TP123 | RX2 | MicroMod 20 |
| TP124 | TX2 | MicroMod 22 |
| TP125, TP126 | GND | |
| TP401 | INA3221 IN+3 | user channel |
| TP402 | INA3221 IN-3 | user channel |

### 10.2. Indicators

- **D101** (white, silkscreen `3V3`): +3V3 present after the eFuse. Off: 3V3 rail off, eFuse tripped or JP102 open.
- **D102** (white, silkscreen `5V`): +5V present after the eFuse. Off: 5V rail off, eFuse tripped or JP103 open.
- **D103** (green, silkscreen `USR`): user LED on expander P7, for firmware status (BAC LED semantics: green = nominal). Off: firmware has not set P7, expander in reset or JP104 open.

### 10.3. Buttons

- **SW101**: processor RESET, C&K KMS223GP LFG. On the Teensy this is the ON/OFF pin (5 s hold powers off).
- **SW102**: processor BOOT, C&K KMS223GP LFG. On the Teensy this is the PROGRAM pin.

### 10.4. Jumpers

| Ref | Function | Default |
|---|---|---|
| JP101 | RTC-3V3-EN: backup cell also feeds the processor's RTC_3V pin (72). Only for processor boards with a dedicated backup input (Teensy, the BAC STM32F405 respin). Never close on the SparkFun nRF52840, pin 72 is its 3.3 V rail. Shortens backup life. | Open |
| JP102 | LED-3V3 | Closed |
| JP103 | LED-5V | Closed |
| JP104 | LED-USER | Closed |
| JP401 | 5V-BYP-EN, three-pad. 1–2: 5V eFuse enable follows A_PAYLOAD_EN. 2–3: R409 pulls A_PAYLOAD_EN low. Close both for external control with a default-off state. | Open (5V always on) |
| JP402 | 3V3-BYP-EN: 3V3 eFuse enable follows the processor's 3.3V_EN. Latch-off: off until power cycled, see 6.1. | Open (3V3 always on) |
| JP901 | CAN-TERM: CAN A split termination | Open |
| JP1001 | CAN-TERM: CAN B split termination | Open |
| R803 | CAN_MUX default, resistor jumper | GND pad (MCP2518FD on CAN A) |

## 11. Known Limitations & Design Decisions

- **Processor board compatibility**: the core connections were revised so that the STM32F405, Teensy and nRF52840 boards all work (ESP32 dropped as a target). Signals that the SparkFun STM32 leaves unconnected (G7 to G9, SDIO_DATA1/2, the second SPI's CS) are only on test points; G11 and the second SPI's SCK, SDO and SDI are not connected. The FRAM and the MCP2518FD share the function board's primary SPI bus with separate chip selects. Function board PWR_EN, CAN B standby, the expander reset and the shared interrupt sit on D1, BATT_VIN/3, A1 and I2C_INT, which all three boards connect. These pins must be configured as GPIO regardless of their MicroMod names.
- **Pin 49 (BATT_VIN/3)** carries the CAN B standby output. The carrier has no battery divider. Processor boards must not load this pin.
- **Shared interrupt line**: one line for the RTC, the expander and the function board. The sources are open-drain and level-active; firmware must service all sources until the line releases. The RTC and expander interrupts therefore live on I2C_2 but signal on the I2C_1 INT pin.
- **nRF52840**: no CAN controller of its own, so only one CAN bus at a time, through the MCP2518FD (CAN_MUX selects which, see 6.2).
- **CAN mux inputs without pull-ups**: R801/R802 are not on the v1r1 PCB, so the processor's CAN TX floats into the mux until the CAN driver runs. Firmware holds the affected transceiver in standby until then, see 6.2. r2 fits R802 on the processor TX and removes R801 from the schematic ([#99](https://codeberg.org/buildacubesat-project/bac-hardware/issues/99)).
- **TCAN334 variants**: since SHDN (pin 5) is unused, several TCAN33x parts fit the footprint:

| Part | Pin 8 | Pin 5 | Effect on this board |
|---|---|---|---|
| TCAN334G (fitted) | STB | SHDN | standby and wake as designed, 5 Mbit/s |
| TCAN334 | STB | SHDN | as above, 1 Mbit/s |
| TCAN330(G) | S (silent) | SHDN | STB high gives receive-only instead of standby |
| TCAN332(G) | NC | NC | always normal mode, no standby or silent |
| TCAN337(G) | S (silent) | FAULT, open-drain | silent mode as TCAN330; the FAULT output is tied to GND and unusable |

  All are pin-compatible, but only the TCAN334 variants preserve the standby and wake behavior. The G variants support 5 Mbit/s instead of 1 Mbit/s.
- **USB protection** is 24 V class (ESD751 on VBUS, ESD752 on D+/D-). The TLV75533 LDO on VBUS is rated for 5.5 V input, so use a well-behaved 5 V source. A 5 V TVS on VBUS is planned for the next revision ([#100](https://codeberg.org/buildacubesat-project/bac-hardware/issues/100)).
- **MCP2518FD CLKO** is unconnected and toggles at SYSCLK/10 (4 MHz) by default. It cannot be switched off: OSC.CLKODIV only sets the divider to 1, 2, 4 or 10 (MCP2518FD datasheet DS20006027B, Register 3-1, p. 17), and IOCON.SOF replaces the clock with a start-of-frame pulse (Register 3-2, p. 19). Firmware sets SOF mode (Zephyr: `sof-on-clko`), so the pin only pulses at each frame start. **RV-3032 CLKOUT** is not routed; firmware disables it.
- **SiT5000 TCXO** draws about 32 mA, the largest 3V3 load on the carrier. If the frequency stability is not needed, a ±50 ppm XO in the same footprint draws about 4 mA: SiT8918B (pin 1 NC option) or the AEC-Q100 SiT8924B. Revision A of the SiT8918 (SiT8918AE) is NRND. ±50 ppm is well within CAN bit-timing tolerance.
- **UART multiplexer**: U701 was an ST STG3856QTR, which ST lists as obsolete. The TMUX1309A keeps the select lines, pull-ups and truth table. The processor's RX1 floats whenever no source drives the selected path: both selects low, no function board fitted, or the function board not yet powered (F1_EN). Enable the processor's internal pull-up on RX1 in firmware.
- **No external watchdog** on the carrier. Processor boards with an on-board watchdog (the BAC STM32F405 respin) cover this.
- **Notes for the BAC STM32F405 processor board respin**: connect RTC_3V (72) to the STM32 VBAT pin so JP101 can be closed; 3.3V_EN (4) so JP402 works; UART2 (20, 22) and RTS1/CTS1 (13, 15); the second SPI (60, 62, 64, 70) and SDIO_DATA1/2 (66, 68) as spares; G7 to G9 (69, 67, 65) and G16 (58) as spares; G11 (8) as SWO. Add an external watchdog and set BOR level 3 in the option bytes at production. Keep PB3 (pin 50) free of JTAG and PA4 (pin 52) free of hardware NSS.

## 12. Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-11-06 | Initial design; ships with Dev Kit v1r1. |

## 13. Notes

- Not flight-qualified. Development hardware.
- Zephyr firmware notes for this carrier: `docs/zephyr-notes.md`.
- The changes collected for v1r2 are tracked in [#133](https://codeberg.org/buildacubesat-project/bac-hardware/issues/133).

## 14. License

[CERN OHL-S 2.0](../../LICENSE)

## 15. Contributing

Contributions are welcome – see [CONTRIBUTING.md](../../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## 16. Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)