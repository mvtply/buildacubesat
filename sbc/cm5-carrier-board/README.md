# SBC CM5 Carrier Board v2

**Subsystem**: SBC carrier (large node)<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/cm5-carrier-v2](https://bac.page/cm5-carrier-v2)

**Design Files**:
- **Version**: v2r2
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v2r2
- **KiCad**: v10
- **Date**: 2026-12-01
- **Release**: [sbc-cm5-carrier-board-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/sbc-cm5-carrier-board-v2r2)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/sbc-cm5-carrier-board-v2r2/bac-sbc-cm5-carrier-board-v2r2-render.webp)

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
    - 6.5 [PCIe M.2](#65-pcie-m2)
    - 6.6 [USB](#66-usb)
    - 6.7 [Cameras](#67-cameras)
    - 6.8 [Ethernet](#68-ethernet)
    - 6.9 [RTC Backup](#69-rtc-backup)
7. [CM5 Pinout](#7-cm5-pinout)
    - 7.1 [GPIO Allocation](#71-gpio-allocation)
    - 7.2 [Other CM5 Pins](#72-other-cm5-pins)
    - 7.3 [Software Requirements](#73-software-requirements)
8. [CM5 Watchdog Behavior](#8-cm5-watchdog-behavior)
    - 8.1 [Default Configuration](#81-default-configuration)
    - 8.2 [Optional Configuration](#82-optional-configuration)
9. [I2C Address Table](#9-i2c-address-table)
    - 9.1 [I2C Bus 1](#91-i2c-bus-1)
    - 9.2 [I2C Bus 2](#92-i2c-bus-2)
    - 9.3 [I2C Bus 3](#93-i2c-bus-3)
10. [Configurable Components](#10-configurable-components)
11. [Test Points, Indicators & Buttons](#11-test-points-indicators--buttons)
    - 11.1 [Test Points](#111-test-points)
    - 11.2 [Indicators](#112-indicators)
    - 11.3 [Buttons](#113-buttons)
    - 11.4 [Jumpers](#114-jumpers)
12. [Known Limitations & Design Decisions](#12-known-limitations--design-decisions)
13. [Revision History](#13-revision-history)
14. [Notes](#14-notes)
    - 14.1 [v2r2 Bench Checks](#141-v2r2-bench-checks)
15. [Acknowledgments](#15-acknowledgments)
16. [License](#16-license)
17. [Contributing](#17-contributing)
18. [Supporting This Project](#18-supporting-this-project)

## 1. Overview

The SBC CM5 Carrier Board hosts a Raspberry Pi Compute Module 5 as the large node on the bacBus. It has no processor of its own; the CM5 supplies the compute, the carrier supplies what a flight computer needs around it: two CAN FD controllers for the redundant bacBus CAN lines, a 9-axis IMU with sensor fusion, an SPI FRAM, an I/O expander for the bacBus control lines, an external window watchdog and protected 5V power from either USB or the bacBus. A PCIe M.2 slot, two 4-lane MIPI camera connectors, 10/100 Ethernet and a USB host port cover payload and development use.

It uses bacBus pinout v4r2 and connects on the Ym side (connectors A1 on Zp and A2 on Zm).

v1 started as a respin of Pierluigi Colangeli's [CM5 MINIMA Rev2](https://github.com/piecol/CM5_MINIMA_REV2) for the _Build a CubeSat_ structure (see 15.).

The 5V rail that powers the CM5 can be switched by the EPS through the bacBus line A_PAYLOAD_EN, so the CM5 can run as a payload that is off by default. Dev builds bias this control on (R726 fitted), so the carrier on its own boots from USB alone. In a stack with the EPS, the EPS has to drive A_PAYLOAD_EN high (see 6.1).

**v2r1 boards**: this README describes v2r2, which ships with Dev Kit v1r1. The v2r1 sample-run boards of the [previous release](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/sbc-cm5-carrier-board-v2r1) predate the v2r2 changes listed in 13. In practice: the 5V eFuse enable is not driven directly by A_PAYLOAD_EN and has no bias resistor, the watchdog has no always-on supply, no open-drain PMIC_Enable driver and solder jumpers (J101, J202) instead of the BOOTLDR and WDT ARM switches, the M.2 slot has no 3V3 load switch, the USB host 5V is not switched or current-limited, SYNC_PULSE has no series resistor, A_3V3_BKP_EN, HDRM_EN and RF_EN have no pull-down footprints, and the RTC cell has no series resistor (see [6.9](#69-rtc-backup)).

## 2. Block Diagram

```mermaid
flowchart TB
    subgraph bus [bacBus A1 / A2, Ym side]
        BUS5[A_VREG_5V]
        BUS3[A_VREG_3V3]
        CAN1[A_CAN_1]
        CAN2[A_CAN_2]
        PEN[A_PAYLOAD_EN]
        CTRL[Control lines]
        SYNC[SYNC_PULSE]
    end
    USBC[USB-C J801] --> VBUS[+5V_USB]
    VBUS --> MUX5[U702 TPS2121 5V source select]
    BUS5 --> MUX5
    MUX5 --> EF5[U701 TPS259814L eFuse] --> R5V[+5V]
    PEN --> EF5
    R5V --> CM5[Raspberry Pi CM5, J201 and J203]
    CM5 --> R3V3[+3V3 from CM5, 600 mA]
    VBUS --> POL[U703 FS1603 3V3 PoL]
    POL --> MUX3[U704 TPS2121 3V3 source select]
    BUS3 --> MUX3
    MUX3 --> LSW[U502 TPS22965 load switch] --> M2[M.2 Key M J501]
    CM5 -- PCIe x1, UART2 --> M2
    CM5 -- SPI0 --> CC1[U1002 MCP251863, 40 MHz TCXO] --> CAN1
    CM5 -- SPI0 --> CC2[U1003 MCP251863, 20 MHz crystal] --> CAN2
    CM5 -- SPI1 --> IMU[U601 BNO086 IMU]
    CM5 -- SPI1 --> FRAM[U603 CY15B102Q FRAM]
    CM5 -- I2C_1 --> EXP[U901 TCAL9538] --> CTRL
    CM5 -- I2C_1 --> POL
    CM5 -- GPIO14 --> SYNC
    CM5 -- USB 2.0 device --> USBC
    CM5 -- USB 2.0 host --> USBH[USB host J802]
    R5V --> HSW[U801 TPS2553 host power switch, VBUS_EN] --> USBH
    CM5 -- Ethernet 10/100 --> ETH[Ethernet J401]
    CM5 -- MIPI0, I2C_2 --> CAM0[CAM0 J301]
    CM5 -- MIPI1, I2C_3 --> CAM1[CAM1 J302]
    CM5 -- FAN_PWM --> WD[U203 TPS3813 watchdog]
    WD -- PMIC_Enable via U205, WDT ARM and BOOTLDR --> CM5
```

## 3. Specifications

- **Dimensions**: 85 mm × 85 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 6
- **Copper Weight**: 1 oz outer, 1 oz inner
- **Stackup**: [PCBWay standard 6-layer](../../resources/pcbway-stackups/PCBWay-6L-O1oz-I1oz-stackup.pdf).
    1. F.Cu-Signal, power
    2. In1.Cu-GND
    3. In2.Cu-Power (+3V3 plane, power routing)
    4. In3.Cu-Signal, GND fill
    5. In4.Cu-GND
    6. B.Cu-Signal, power
- **Impedance Targets**: Set by net class, following the CM5 datasheet (pp. 7–9): 90 Ω differential for USB and PCIe, 100 Ω differential for Ethernet and MIPI, 120 Ω differential for CAN, 50 Ω single-ended for SPI, I2C and UART.
- **Mounting**: In the stack with PCB holders for development, or PCB clamps for qualification and flight
- **Stacking**: bacBus connection on Ym side using bacBus pinout v4r2
- **ECAD**: Schematic and layout created in KiCad 10.0.

## 4. Key Components

| Designator | Part | Function | Grade | Upgrade Path |
|---|---|---|---|---|
| J201, J203 | Amphenol 10164227-1001A1RLF | CM5 connectors (GPIO and high-speed), 100 positions each | Industrial | – |
| J9001, J9002 | Amphenol MDT350M01001VT | bacBus connectors, M.2 Key M | Industrial | – |
| J501 | Amphenol MDT420M01002 | M.2 Key M socket, PCIe x1 | Industrial | – |
| U1002, U1003 | Microchip MCP251863T-E/9PX | CAN FD controllers with integrated transceivers, SPI | Automotive | – |
| U1001 | SiTime SiT5000AI-2E-33N0-40.000000X | 40 MHz TCXO for CAN 1 | Industrial | SiT8924B (automotive XO), see 12. |
| U702, U704 | TI TPS2121RUXR | 5V and M.2 3V3 source selection, USB preferred | Industrial | – |
| U701 | TI TPS259814LRPWR | 5V eFuse, latch-off | Industrial | – |
| U703 | TDK FS1603A-3300-AL | 3V3 µPOL for the M.2 slot, from USB VBUS | Industrial | – |
| U502 | TI TPS22965DSGR | M.2 3V3 load switch on PCIE_PWR_EN | Industrial | – |
| U601 | CEVA BNO086 | 9-axis IMU with sensor fusion, SPI | Consumer | – |
| U603 | Infineon CY15B102Q-SXET | 2 Mbit SPI FRAM | Automotive | CYEL15B102Q-SXM (NewSpace, radiation tested) |
| U901 | TI TCAL9538RSVR | I/O expander for the bacBus control lines | Industrial | – |
| U203 | TI TPS3813K33DBVR | Window watchdog | Industrial | TPS3813K33MDBVREP (enhanced product, drop-in) |
| U204 | TI TLV75533PDBVR | Always-on 3V3 for the watchdog | Industrial | TLV73333PQDBVRQ1 (automotive, 300 mA max) |
| U205 | TI SN74LVC1G07DBVR | Open-drain PMIC_Enable driver for the watchdog | Industrial | SN74LVC1G07QDBVRQ1 (automotive) |
| SW101, SW102 | Panasonic EVQPUC02K | Power and reset buttons, side actuated | Commercial (−20 to +70 °C) | – (a −40 to +85 °C part on the same footprint is open, see 12.) |
| SW103 | Nidec CAS-220TB | BOOTLDR slide switch, RUN/FLASH (DPDT, gold contacts), dev builds | Industrial | – |
| SW201 | YE DSHP01TSGET | WDT ARM DIP switch (gold contacts), dev builds | – | – |
| U201 | TI SN74AHCT1G14DBVR | Power LED inverter | Industrial | – |
| U801 | TI TPS2553DBVR-1 | USB host power switch, current-limited, latch-off | Industrial | – |
| BT201 | Keystone 2998 with Seiko MS621T | RTC backup cell holder and cell | Industrial | – |
| D401, D402, D801, D803, D804, D1001, D1002 | TI ESD752 | Ethernet, USB and CAN ESD protection | Industrial | ESD2CAN24DBZRQ1 (automotive) |
| D802, D805 | TI ESD751 | USB VBUS ESD protection | Industrial | ESD751DYARQ1 (automotive) |

The CM5 itself is not part of the BOM. Upgrade paths fit the existing footprint unless noted. Details, datasheet references and further alternatives are in the [IC catalog](../../resources/catalog/ics/).

## 5. Connectors and Interfaces

- **bacBus A (Ym)**: J9001 (A1, Zp) and J9002 (A2, Zm), Amphenol MDT350M01001VT, pinout v4r2. J9002 sits mirrored on the bottom side. Pin 75 is GND on J9001 and A_VREG_5V on J9002, a consequence of the connector arrangement. B1 and B2 (Yp side) are not fitted.
- **J201, J203 CM5 connectors**: Amphenol 10164227-1001A1RLF, GPIO and high-speed connectors.
- **J501 M.2 Key M**: Amphenol MDT420M01002 on the bottom side, PCIe x1, for 2230, 2242 and 2260 cards (M2.5 solder nuts M501 to M503). All three nuts are fitted, so every card length can be mounted. If a longer card touches a nut it doesn't use (parts on the card's underside), desolder that nut – the pads have thermal relief for this.
- **J801 USB-C**: JAE DX07S016JA1R1500, USB 2.0 device port of the CM5 and 5V input. CC1/CC2 go to the CM5 for power negotiation.
- **J802 USB host**: Molex PicoBlade 533984004, 4-pin. 1 GND, 2 D+, 3 D-, 4 5V (switched).
- **J401 Ethernet**: Molex PicoBlade 533984004, 4-pin, 10/100 without magnetics. The link relies on the magnetics of the port at the far end of a plain PicoBlade-to-RJ45 cable (Botblox sells such cables). Tested on v2r1 with an unmanaged desktop switch; other switches and PC ports are expected to work but are untested. 1 TRD1_N, 2 TRD1_P, 3 TRD0_N, 4 TRD0_P.
- **J301, J302 CAM0, CAM1**: Hirose FH12A-22S-0.5SH(55), 22-pin 0.5 mm FPC, Raspberry Pi 4-lane pinout, top contact.
    - **Handling**: the latch is the flip-lock lever along the back of the connector, and it breaks easily. Open it by lifting the lever with a thumb or fingertip, not a fingernail, and stop as soon as it comes free – lifting it further pulls it off its shaft. Slide the cable in straight and all the way, parallel to the board, with the exposed contacts facing up. Close the lever by pressing it down with even pressure on both ends, without moving the cable; if the cable slips, open the lever and start again. Don't press the lever down with no cable in, and don't pull the cable out while the lever is closed (Hirose FH12 catalog, 2010.9, p. 19).
- **BT201 RTC backup**: Keystone 2998 for 6.8 mm cells.
- **J9101 bacBus GPIO breakout**: 2×8 1.27 mm socket (DNP), A_GPIO_1 to A_GPIO_16. Not connected to the CM5. Non-sequential pin order due to routing.
- **Communication**:
    - CAN 1 and CAN 2 (bacBus A_CAN_1, A_CAN_2) through two MCP251863 on SPI0
    - SPI0 (GPIO9 to GPIO11, chip selects GPIO8 and GPIO7): CAN controllers
    - SPI1 (GPIO19 to GPIO21, chip selects GPIO18 and GPIO17): IMU, FRAM
    - I2C_1 (GPIO2/3): I/O expander, PoL telemetry
    - I2C_2 (SCL0/SDA0, pins 80/82): CAM0
    - I2C_3 (ID_SC/ID_SD, GPIO1/0): CAM1
    - UART2 (GPIO4/5): M.2
    - PCIe x1 to J501, USB 2.0 device to J801, USB 2.0 host to J802, Ethernet 10/100 to J401
    - SYNC_PULSE (GPIO14) from the bacBus

## 6. On-Board Functions

### 6.1. Power

| Rail | Sources | Selection | Protection | Consumers |
|---|---|---|---|---|
| +5V | USB VBUS (+5V_USB), bacBus A_VREG_5V | U702 TPS2121, USB preferred, falls back to the bus below about 4.4 V | U702 current limit about 2.4 A, U701 TPS259814L eFuse (latch-off) | CM5, CAN transceivers, LEDs, watchdog supply, USB host |
| +3V3 | CM5 (pins 84/86) | – | – | Carrier logic, IMU, FRAM, CSI connectors; 600 mA total |
| +3V3_M.2 | U703 FS1603 from USB VBUS (3V3_POL), bacBus A_VREG_3V3 | U704 TPS2121, PoL preferred, falls back to the bus below about 2.9 V; U502 TPS22965 switches its output (3V3_PMUX) on PCIE_PWR_EN | U704 current limit about 3.4 A | M.2 card, SUSCLK oscillator |
| 3V3_WD | U204 TLV75533 from +5V | – | – | Watchdog U203, U205 |
| 5V_USB_HOST | +5V through U801 TPS2553-1 on VBUS_EN | – | U801 current limit about 0.55 A, latch-off | J802 |

- **5V enable**: U701's EN/UVLO is on bacBus A_PAYLOAD_EN, R704 (100k) pulls it low. In dev builds, R726 (100k from EN to +5V_MUX) sets EN to about 2.5 V, so the 5V rail comes up whenever a source is present.
- With R726 fitted, the EPS can still switch the rail off by actively driving A_PAYLOAD_EN low. The 2.5 V bias also reaches the bus line. Flight builds leave R726 out, so the CM5 stays off until the EPS drives A_PAYLOAD_EN high.
- **In a stack with the EPS**, R726 doesn't hold the rail on. The EPS's own pull-down on A_PAYLOAD_EN (R812, 10k, EPS main board README v2r4, 8.) parallels R704, and the undriven line sits at about 0.42 V – below even the 0.45 V that clears a latched eFuse fault. The CM5 runs only while the EPS drives A_PAYLOAD_EN high, and every EPS reset power-cycles it, since the EPS's bacBus lines drop until its firmware restores them (EPS main board README v2r4, 14.).
- **eFuse U701**: latch-off. Current limit about 6.6 A (R703 1k, TPS25981 datasheet SLVSGG6D, Eq. 5, p. 22) as a short-circuit backstop well above the TPS2121 limit, slew rate about 0.7 V/ms (C703 4n7, Eq. 4, p. 22), overcurrent blanking about 3.5 ms (C702 4n7, Eq. 6, p. 22). R702 (33k) sits between ITIMER and C702 for noise immunity, as TI recommends for low-voltage use (30k, p. 23; 33k is the nearest catalog value). EN/OVLO is tied to GND, OVLO is not used. A latched fault clears when EN/UVLO goes below 0.45 V or the input is removed (p. 27). PG and ~FLT are on TP702 and TP701 only, without pull-ups; on the bench, bias them with 100k to +5V_MUX.
- Pin-compatible variants of the TPS259814L: auto-retry (TPS259814A) and with an external FET driver (TPS259813x), see datasheet rev. C, p. 3.
- **Source selection** (U702, U704) uses the TPS2121 comparator mode with fast switchover (5 µs typical, TPS2121 datasheet p. 7). The overvoltage lockout is about 6.0 V on both 5V inputs and about 4.05 V on both 3V3 inputs. Each bus input has 22 µF at the pins (C716, C717). The selected source is reported on PMUX1_ST and PMUX2_ST (expander P5 and P6): high for the USB/PoL input, low for the bus input (p. 18). The pull-ups are on +3V3, so the status reads only while the CM5 runs.
- **3V3 PoL** (U703, TDK FS1603A-3300): fixed 3.3 V output, only runs while USB VBUS is present. Single-supply configuration (FS1603 datasheet pp. 2, 15): PVIN from USB VBUS, VIN through an RC filter (R715 2R7, C709 2u2; FS1603 datasheet rev. 1.1 p. 22), VCC (pin 10) only on its own capacitor C710 (2u2), so VCC stays off USB VBUS. Enabled by the CM5's PCIE_PWR_EN (R713 100k pull-down), power good on M.2_PWR_OK (expander P7), telemetry on I2C_1 at 0x08.
- **M.2 3V3**: U502 (TI TPS22965) switches U704's output (3V3_PMUX) to the slot on PCIE_PWR_EN, so the card is off whenever the CM5 does not request it, also when the bus supplies the rail. C503 (1n) on CT sets a rise time of about 1.3 ms (TPS22965 datasheet SLVSBJ0F, p. 18). NVMe boot needs PCIE_PWR_EN high.
- **+3V3** comes from the CM5 and is limited to 600 mA in total, 300 mA per pin (CM5 datasheet p. 19). It also feeds both CSI connectors; budget camera modules accordingly.
- bacBus 3V3_BKP, VBAT, RBF, DEPLOY_SW_1/2 and A_RESERVED_1 to 3 are passed between J9001 and J9002 only.
- bacBus 5V is rated 0.5 A per pin: 4 pins on J9001 and 5 on J9002.
- **USB supply**: use a USB-C supply that holds at least 5.0 V at 3 A at the connector, with a short cable – a 5.1 V supply such as the Raspberry Pi 27 W USB-C power supply, or a bench supply set to 5.1 V. On v2r1, plain 5 V supplies sagged below the CM5's 4.75 V minimum under load (4.715 V at TP707; `vcgencmd get_throttled` reported under-voltage) and the CM5 hung. The carrier's own path drops only about 64 mV at 1.1 A.

### 6.2. CAN

Two Microchip MCP251863 (MCP2518FD controller and ATA6563 transceiver in one package) on SPI0, one per bacBus CAN line:

| Line | Device | Chip select | Interrupt | Standby | Clock |
|---|---|---|---|---|---|
| CAN 1 (A_CAN_1) | U1002 | GPIO8 (CE0) | GPIO25 | GPIO27 | U1001 SiT5000, 40 MHz TCXO on OSC1 |
| CAN 2 (A_CAN_2) | U1003 | GPIO7 (CE1) | GPIO26 | GPIO13 | Y1001, 20 MHz crystal (C1008/C1009 10p) |

- The two clock sources are intentional, to compare CAN 1 on the TCXO with CAN 2 on the crystal. The device tree needs 40 MHz and 20 MHz respectively.
- **Standby**: STBY high selects standby, the transceiver has an internal pull-up to VIO (ATA6563 datasheet DS20005790E, p. 5; MCP251863 datasheet DS20006624A, Table 9-8, p. 90). R1005 and R1010 (10k to +3V3) make both transceivers start in standby, so a CM5 that doesn't drive the pins stays quiet on the bus. Firmware takes them to normal mode through GPIO27 and GPIO13. The controller and the transceiver's logic side (VDD, VIO) run from +3V3, the bus side (VCC) from +5V. With the CM5 shut down but 5 V still present, +3V3 is off while VCC stays powered.
- TXCAN and TXD as well as RXD and RXCAN are separate pins on the MCP251863 and are joined on the board.
- ~INT has a 100k pull-up (R1004, R1009). INT0/INT1 and CLKO are not connected.
- **Termination**: JP1001 (CAN 1) and JP1002 (CAN 2) are three-pad solder jumpers for split termination (2 × 60.4 Ω, 4n7 to GND). Open by default. Close both gaps (A–C and B–C) on the two end nodes of each bus only.
- **ESD**: D1001/D1002 ESD752 on the bus lines.
- **Bit rate**: run both buses as classical CAN while any STM32F405 node (bxCAN) is on them. bxCAN is not CAN FD tolerant.

### 6.3. I2C Peripherals

All on I2C_1 (GPIO2/3, 1.8k pull-ups on the CM5, CM5 datasheet p. 18):

- **U703 TDK FS1603** PoL telemetry, see 6.1.
- **U901 TI TCAL9538** I/O expander for the bacBus control lines:

| Port | Net | Direction | Notes |
|---|---|---|---|
| P0 | A_EPS_OK | in | from the EPS, R903 10k pull-down DNP |
| P1 | SAFE_MODE | in | R904 10k pull-down, fitted |
| P2 | A_3V3_BKP_EN | in | from the EPS, R905 DNP |
| P3 | HDRM_EN | in | from the EPS, R906 DNP |
| P4 | RF_EN | in | from the EPS, R907 DNP |
| P5 | PMUX1_ST | in | 5V source, high = USB, low = bus; R908 10k pull-up |
| P6 | PMUX2_ST | in | M.2 3V3 source, high = PoL, low = bus; R909 10k pull-up |
| P7 | M.2_PWR_OK | in | PoL power good, R714 100k to 3V3_POL |

After power-on, all ports are inputs with the internal pulls disabled (TCAL9538 datasheet, pp. 25–26). A_EPS_OK, A_3V3_BKP_EN, HDRM_EN and RF_EN are driven only by the EPS, and the carrier reads them ([EPS main board README](../../eps/main-board/README.md), section 8); an OBC requests 3V3_BKP power over CSP. SAFE_MODE is driven by the EPS as well; an OBC that isn't the EPS requests it from the EPS. The carrier only reads it, as OBC and as payload node, and R904 holds the line low while no EPS drives it. R903 stays DNP, since a pull-up would report "EPS OK" without an EPS. Only in a stack without an EPS does the firmware configure P2–P4 as outputs, with R905–R907 fitted to keep the lines low until it does and while the CM5 is off. The expander's ~RESET is on GPIO6 (R902 10k pull-up), its open-drain ~INT on GPIO15 (R901 10k pull-up).

### 6.4. SPI Peripherals

SPI1 (GPIO21 SCK, GPIO20 PICO, GPIO19 POCI) is shared by two devices. Both chip selects sit on RP1's native SPI1 chip select pins, so the stock `spi1-2cs` overlay works:

| Chip select | GPIO | Device | Pull-up |
|---|---|---|---|
| SPI_1_IMU_~CS | 18 (CE0) | U601 BNO086 | R216 10k |
| SPI_1_FRAM_~CS | 17 (CE1) | U603 CY15B102Q FRAM | R217 10k |

- 22 Ω series resistors on PICO, SCK and the chip selects near the CM5, and one per device on POCI (R601, R608). POCI has a 100k pull-up (R215). SPI0 to the CAN controllers is built the same way (`spi0-2cs`).
- **U601 BNO086** in SPI mode (PS1 high, PS0/WAKE high through reset, BNO08X datasheet pp. 10 and 19), SHTP with CPOL = 1, CPHA = 1 (p. 20). External 32.768 kHz clock from U602 (CLKSEL0 and CLKSEL1 tied high, p. 12). H_INTN on GPIO12 (R606 100k pull-up), NRST on GPIO16 (R607 5k1 pull-down: the IMU stays in reset until firmware drives GPIO16 high), PS0/WAKE on GPIO24 (R605 5k1 pull-up), BOOTN high through R604 10k (p. 14). The unused ENV_SCL/ENV_SDA are pulled up by R602/R603 100k, as the datasheet requires (p. 15).
- **U603 CY15B102Q** 2 Mbit FRAM. ~WP and ~HOLD are tied high, so the whole array is writable.

### 6.5. PCIe M.2

- J501 carries PCIe lane 0 to the CM5 (PCIe 2.0 x1 by default). Lanes 1 to 3 are not connected.
- **Lane polarity**: both pairs are P/N swapped on J501 (as on v2r1) and rely on the lane polarity inversion of the PCIe link. On v2r1 a Samsung PM9A1 linked at 5 GT/s x1 and read 339 MB/s sustained. The routing fix is planned for v3r1 ([#78](https://codeberg.org/buildacubesat-project/bac-hardware/issues/78)).
- PCIe TX AC coupling is on the CM5 (CM5 datasheet p. 8); the RX coupling capacitors are on the M.2 card.
- PERST#, CLKREQ# and PEWAKE# go to the CM5, which pulls CLKREQ# and PEWAKE# up internally (p. 20).
- SUSCLK (pin 68) gets 32.768 kHz from U501.
- The M.2 UART (pins 20/22) goes to the CM5's UART2 on GPIO4/5, with 100k pull-ups (R501, R502) on the switched rail.
- LED1# (pin 10) drives D106, which is fed from +3V3_M.2, so nothing reaches the card through the LED while the slot is off.
- Power: see 6.1. The CM5 drives PCIE_PWR_EN low to signal that the card can be powered down (p. 20).

### 6.6. USB

- **J801 USB-C** is the CM5's USB 2.0 port (pins 103/105), used as a device port for RPIBOOT and USB gadget modes, and the board's USB 5V input. USB_OTG_ID (pin 101) is not connected; the CM5 pulls it up, so the port stays a device port (CM5 datasheet p. 20). D803 ESD752 on D+/D-, D801 ESD752 on CC, D802 ESD751 on VBUS.
- **J802 USB host** uses the USB 2.0 pair of the CM5's first USB 3.0 port (pins 134/136). Its 5V comes from +5V through U801 (TI TPS2553-1), enabled by VBUS_EN (CM5 pin 111, active high, p. 20). R801 (47k) sets the current limit to about 0.55 A (TPS2553 datasheet SLVS841G, Fig. 8-1); the -1 variant latches off on an overcurrent fault, so a short on J802 no longer pulls down the CM5's supply. D804 ESD752 on D+/D-, D805 ESD751 on 5V. See 12. for the protection level.
- The USB 3.0 SuperSpeed lanes are not routed.

### 6.7. Cameras

| Connector | MIPI | I2C | Camera GPIOs |
|---|---|---|---|
| J301 CAM0 | MIPI0 (pins 115 to 141) | I2C_2, SCL0/SDA0, 1.8k pull-ups on the CM5 (p. 19) | CAM_GPIO0/1 (pins 97/100) |
| J302 CAM1 | MIPI1 (pins 175 to 196) | I2C_3, GPIO1/0, R211/R210 10k pull-ups | GPIO22/23 |

Both connectors use the Raspberry Pi 22-pin 4-lane pinout and take 3.3 V from +3V3 (C301/C302 10 µF).

The names follow Raspberry Pi's: J301 (CAM0) is `cam0`, J302 (CAM1) is `cam1`. `camera_auto_detect` finds no sensor on the carrier, so set the overlays by hand in `config.txt`. Tested on v2r1 with a Camera Module 3 (IMX708) on both connectors, under Raspberry Pi OS:

```
camera_auto_detect=0
dtoverlay=imx708,cam0    # J301
dtoverlay=imx708         # J302
gpio=22=op,dh            # J302 power enable
```

The stock `cam1` overlay doesn't drive J302's power enable (GPIO22), hence the `gpio` line; the BAC image does it with its own overlay. Other Raspberry Pi sensors use their overlay in the same form (`imx219` for Camera Module 2, `imx477` for the HQ Camera, `imx296` for the Global Shutter Camera); only the IMX708 has been tested on the carrier.

### 6.8. Ethernet

J401 carries pairs 0 and 1 of the CM5's Ethernet PHY for 10/100 operation. There are no magnetics on the board; the port at the other end of the cable carries them. This was tested with an unmanaged desktop switch (see 5.). Pairs 2 and 3 are not connected, so Gigabit is not available. D401/D402 ESD752 protect the pairs. D105 shows the PHY activity (Ethernet_nLED3).

### 6.9. RTC Backup

BT201 holds a Seiko MS621T for the CM5's RTC (VBAT, pin 76, 2.5 V to 3.5 V, CM5 datasheet p. 19). Silver-oxide cells (SR60, SR66) fit the holder but are below the input range.

The CM5 PMIC charges the cell: the BAC image sets `dtparam=rtc_bbat_vchg=3000000`, and the PMIC charges with about 2 mA up to 3.0 V (measured on v2r1). R201 (1k) sits in series between pin 76 and BT201 and limits the current as the cell nears full: (3.0 V − V_cell) / 1k gives 1 mA at 2.0 V and 0.2 mA at 2.8 V. Seiko allows 0.5 mA at 3.1 V and 10 mA at 0 V (MS621T specification STDE-B-MS0621T-8ATFL11E-0016-1, p. 4) and asks for at least 330 Ω in series. Before fitting a non-rechargeable cell, set `dtparam=rtc_bbat_vchg=0`.

**v2r1 boards** have no series resistor, so near full the cell takes more current than Seiko allows. Turn the PMIC charging off, or take the cell out. With the BAC image, the setting goes in `/data/boot/config-user.txt`, which survives RAUC updates (BAC-SBC-SUM-001, runtime configuration):

```bash
mkdir -p /data/boot
echo 'dtparam=rtc_bbat_vchg=0' > /data/boot/config-user.txt
bac-config-user && reboot
```

On an image without `config-user.txt`, set `dtparam=rtc_bbat_vchg=0` in `config.txt`; a RAUC update into that slot replaces the file.

## 7. CM5 Pinout

### 7.1. GPIO Allocation

Dir is seen from the CM5. GPIO_VREF (pin 78) is +3V3, all GPIOs are 3.3 V.

| Pin | CM5 | Net | Dir | Function | Notes |
|---|---|---|---|---|---|
| 36 | GPIO0 (ID_SD) | I2C_3_SDA | IO | CAM1 camera I2C | R210 10k |
| 35 | GPIO1 (ID_SC) | I2C_3_SCL | IO | CAM1 camera I2C | R211 10k |
| 58 | GPIO2 | I2C_1_SDA | IO | I2C_1 | 1.8k on the CM5 |
| 56 | GPIO3 | I2C_1_SCL | IO | I2C_1 | 1.8k on the CM5 |
| 54 | GPIO4 | M.2_UART_TX | O | UART2 TX to M.2 | R502 100k |
| 34 | GPIO5 | M.2_UART_RX | I | UART2 RX from M.2 | R501 100k |
| 30 | GPIO6 | I2C_1_~RESET | O | TCAL9538 RESET | R902 10k pull-up |
| 37 | GPIO7 | SPI_0_CAN_2_~CS | O | SPI0 CE1, CAN 2 | R214 10k |
| 39 | GPIO8 | SPI_0_CAN_1_~CS | O | SPI0 CE0, CAN 1 | R213 10k |
| 40 | GPIO9 | SPI_0_CAN_POCI | I | SPI0 MISO | R212 100k |
| 44 | GPIO10 | SPI_0_CAN_PICO | O | SPI0 MOSI | |
| 38 | GPIO11 | SPI_0_CAN_SCL | O | SPI0 SCLK | |
| 31 | GPIO12 | IMU_~INT | I | BNO086 H_INTN | R606 100k |
| 28 | GPIO13 | CAN_2_STBY | O | CAN 2 standby | R1010 10k pull-up |
| 55 | GPIO14 | SYNC_PULSE | IO | bacBus sync pulse, generator or consumer | R220 1k in series |
| 51 | GPIO15 | I2C_1_~INT | I | TCAL9538 INT | R901 10k |
| 29 | GPIO16 | IMU_~RESET | O | BNO086 NRST | R607 5k1 pull-down |
| 50 | GPIO17 | SPI_1_FRAM_~CS | O | SPI1 CE1, FRAM | R217 10k |
| 49 | GPIO18 | SPI_1_IMU_~CS | O | SPI1 CE0, IMU | R216 10k |
| 26 | GPIO19 | SPI_1_PER_POCI | I | SPI1 MISO | R215 100k |
| 27 | GPIO20 | SPI_1_PER_PICO | O | SPI1 MOSI | |
| 25 | GPIO21 | SPI_1_PER_SCL | O | SPI1 SCLK | |
| 46 | GPIO22 | CAM1_GPIO1 | O | CAM1 pin 17 | |
| 47 | GPIO23 | CAM1_GPIO2 | O | CAM1 pin 18 | |
| 45 | GPIO24 | IMU_WAKE | O | BNO086 PS0/WAKE | R605 5k1 pull-up |
| 41 | GPIO25 | CAN_1_~INT | I | CAN 1 interrupt | R1004 100k |
| 24 | GPIO26 | CAN_2_~INT | I | CAN 2 interrupt | R1009 100k |
| 48 | GPIO27 | CAN_1_STBY | O | CAN 1 standby | R1005 10k pull-up |

All 28 GPIOs are in use.

### 7.2. Other CM5 Pins

| Pin | CM5 | Use |
|---|---|---|
| 15 | Ethernet_nLED3 | D105, Ethernet activity |
| 16, 17, 18 | Fan_Tacho, Ethernet_nLED2, Ethernet_SYNC_OUT | not connected |
| 19 | Fan_PWM (GPIO45) | watchdog WDI, R218 5k1 pull-up, TP201, see 8. |
| 20 | EEPROM_nWP | JP109 |
| 21 | LED_nACT | D104 through JP104, CM5 activity |
| 57 to 75 | SD interface | not connected |
| 76 | VBAT | BT201 through R201 |
| 80, 82 | SCL0, SDA0 | I2C_2 to CAM0 |
| 84, 86 | CM5_3.3V | +3V3 |
| 88, 90 | CM5_1.8V | not connected |
| 89, 91 | WL_nDisable, BT_nDisable | JP107, JP108 |
| 92 | PWR_Button | SW101 |
| 93 | nRPIBOOT | SW103 BOOTLDR |
| 94, 96 | CC1, CC2 | J801 |
| 95 | LED_nPWR | U201, D103 |
| 97, 100 | CAM_GPIO0/1 | CAM0 |
| 99 | PMIC_Enable | SW102, watchdog through SW201 WDT ARM and SW103 BOOTLDR |
| 101 | USB_OTG_ID | not connected, pulled up on the CM5 |
| 102, 104, 106, 109, 110, 112, 116, 118, 122, 124 | PCIe | J501, PCIE_PWR_EN to the PoL and the M.2 load switch U502 |
| 103, 105 | USB | J801 |
| 111 | VBUS_EN | U801 USB host power switch |
| 134, 136 | USB3-0 DP/DM | J802 |
| 115 to 141, 175 to 196 | MIPI0, MIPI1 | J301, J302 |
| 3 to 6, 9 to 12 | Ethernet pairs | pairs 0 and 1 to J401, pairs 2 and 3 not connected |
| – | HDMI0, HDMI1, USB 3.0 SuperSpeed | not connected |

### 7.3. Software Requirements

- **SPI**: both buses use the stock `spi0-2cs` and `spi1-2cs` overlays.
- **CAN**: `mcp251xfd` with 40 MHz (CAN 1) and 20 MHz (CAN 2) clocks, interrupts on GPIO25/26. Drive GPIO27 and GPIO13 low for normal mode. CLKO stays enabled at SYSCLK/10 (4 MHz on CAN 1, 2 MHz on CAN 2): the driver always sets this divider and has no option to turn it off. The pin is not connected.
- **UART**: UART2 on GPIO4/5 for the M.2 slot. GPIO14/15 must not be used as UART0 (console): GPIO14 is SYNC_PULSE, GPIO15 the expander interrupt.
- **Fan_PWM**: must not be claimed by the fan driver or any PWM function. The watchdog is pulsed in software only, see 8.
- **IMU**: drive GPIO24 (WAKE) high before releasing GPIO16 (NRST).
- **M.2**: PCIE_PWR_EN must be high for the slot to have power (U502), also for NVMe boot.
- **USB host**: J802 has 5V only while VBUS_EN (CM5 pin 111) is high.
- **Updates** (BAC image): don't cut power between `rauc install` and the reboot. A power cut clears the tryboot state, and the board starts the old slot again.

## 8. CM5 Watchdog Behavior

U203 is a TI TPS3813K33 window watchdog. It runs from 3V3_WD, an always-on 3.3 V LDO (U204, TLV75533) fed from +5V, so it keeps running while the CM5 is off. Its ~RESET output (R219 10k pull-up to 3V3_WD) drives the CM5's PMIC_Enable (100k pull-up to 5 V on the CM5, CM5 datasheet p. 20) through U205, an SN74LVC1G07 open-drain buffer, then SW201 (WDT ARM) and the second pole of SW103 (BOOTLDR). Pulling PMIC_Enable low turns the CM5 off; it restarts when PMIC_Enable is released. C213 (1u, DNP) can stretch the ~25 ms reset pulse, should the PMIC need a longer one.

WDI is driven by Fan_PWM (GPIO45), the only free CM5 output. It is open-drain (p. 17), hence the 5k1 pull-up (R218) to +3V3. Logic is inverted: GPIO45 high pulls WDI low, and the rising edge comes when GPIO45 goes low again. Only rising edges count (TPS3813 datasheet SLVS331J, p. 11; confirmed on v2r1, falling edges are ignored). TP201 is on WDI, TP202 on ~RESET.

The timeout is set by 2 × 0.1 µF in series on WDT (50 nF, C208/C209): t_window = (C_ext / 15.55 pF + 1) × 6.25 ms, about 20 s typical, 11.3 s to 31.4 s worst case (measured on v2r1: about 20 s). From the second edge onward, each rising edge must land between the lower boundary and t_window. The lower boundary is set by WDR (JP201, Table 7-4, p. 12):

- **WDR to VDD (default, JP201 1–2)**: t_window / 64.5, 0.61 s worst case (measured on v2r1: about 0.3 s)
- **WDR to GND (JP201 2–3)**: t_window / 25.8, 1.4 s worst case

The feeder rule with the default: rising edges at least 0.61 s and at most 11.3 s apart. One pulse every 2 s stays clear of both limits. Note that a level that toggles every 5 s gives a rising edge only every 10 s, close to the 11.3 s limit. Pulse from software, never through hardware PWM, which would keep toggling through a hang.

### 8.1. Default Configuration

SW201 (WDT ARM) ships off: the watchdog runs but cannot reset the CM5. Firmware can be developed without it.

### 8.2. Optional Configuration

Switch WDT ARM on, with BOOTLDR in RUN, to let the watchdog reset the CM5.

- **Only with the BAC image.** Nothing else feeds WDI the way U203 expects: stock images either run the fan PWM on Fan_PWM (edges faster than the lower boundary) or leave it static (timeout). With WDT ARM on, they end in a reset loop.
- BOOTLDR in FLASH pulls nRPIBOOT low and opens the watchdog's reset path, so rpiboot and EEPROM recovery work whatever WDT ARM is set to.
- At power-up, ~RESET holds PMIC_Enable low for about 25 ms after 3V3_WD crosses 2.93 V, then the CM5 starts.
- The first rising edge on WDI must follow within t_window, 11.3 s worst case. The boot to the service that pulses WDI must fit in that time (on v2r1 the first rising edge came about 4 s after the CM5's 3.3 V).
- A missed window pulls PMIC_Enable low for about 25 ms and the CM5 restarts.
- After an OS shutdown the watchdog times out and pulses PMIC_Enable. On v2r1, such a pulse did not wake a CM5 from soft-off, so a shutdown stays off; to be confirmed on v2r2.
- The watchdog itself cannot be disabled; WDT ARM and BOOTLDR are the only ways to take it out of the reset path.

## 9. I2C Address Table

The CM5 has three I2C buses on this carrier. I2C_1 and I2C_2 have 1.8k pull-ups on the CM5 (CM5 datasheet pp. 18–19), I2C_3 has 10k pull-ups on the carrier (R210/R211).

### 9.1. I2C Bus 1

GPIO2/3:

| Device | Designator | Function | Binary | Hex | Dec |
|---|---|---|---|---|---|
| FS1603 | U703 | PoL telemetry, ADDR = GND | 0001000 | 0x08 | 8 |
| TCAL9538 | U901 | I/O expander, A0 = A1 = GND | 1110000 | 0x70 | 112 |

### 9.2. I2C Bus 2

SCL0/SDA0 (pins 80/82): no fixed devices. Camera module on J301 only.

### 9.3. I2C Bus 3

GPIO0/1 (ID_SD/ID_SC): no fixed devices. Camera module on J302 only.

## 10. Configurable Components

### 10.1. Source Selection (U702, U704, TPS2121)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R701 | 47k | 5V current limit | about 2.4 A |
| R716, R717 | 62k, 62k | M.2 3V3 current limit | in parallel (31k), about 3.4 A |
| R705/R706, R718/R719 | 47k/62k | Priority threshold on the USB/PoL input | switchover to the bus at about 4.4 V (5V) and 2.9 V (3V3) |
| R707/R708, R720/R721 | 47k/47k | CP2 threshold on the bus input | |
| R709/R710, R722/R723 | 47k/10k, 62k/22k | Overvoltage lockout, USB/PoL input | about 6.0 V (5V), 4.05 V (3V3) |
| R711/R712, R724/R725 | 47k/10k, 62k/22k | Overvoltage lockout, bus input | |
| C701, C713 | 0.1u | Soft start and input settling | about 0.78 V/ms (TPS2121 datasheet p. 24) |
| C716, C717 | 22u | Bus input capacitors, at the IN2 pins | |

### 10.2. eFuse (U701, TPS259814L)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R703 | 1k | Current limit | about 6.6 A |
| C703 | 4n7 | dV/dt | about 0.7 V/ms |
| R702/C702 | 33k / 4n7 | ITIMER, overcurrent blanking | about 3.5 ms (C702); R702 for noise immunity, TI recommends 30k for low-voltage use (p. 23) |
| R704 | 100k | EN pull-down | rail off when A_PAYLOAD_EN is not driven and R726 is not fitted |
| R726 | 100k, dev builds | EN bias to +5V_MUX | EN about 2.5 V, 5V on from USB alone with the carrier on its own; in a stack the EPS pull-down overrides it (see 6.1); not fitted in flight builds |

### 10.3. 3V3 PoL (U703, FS1603)

| Ref | Default | Function | Notes |
|---|---|---|---|
| ADDR | GND | I2C address | 0x08 (FS1603 datasheet p. 17) |
| R713 | 100k | EN pull-down | PoL off until PCIE_PWR_EN is high |
| R714 | 100k | PG pull-up to 3V3_POL | |
| R715, C709 | 2R7, 2u2 | VIN filter from USB VBUS | single-supply configuration |
| C710 | 2u2 | VCC (internal regulator) | not connected to VIN |

### 10.4. CAN (U1002, U1003, MCP251863)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R1005 | 10k to +3V3 | CAN 1 STBY default | standby |
| R1010 | 10k to +3V3 | CAN 2 STBY default | standby |
| JP1001, JP1002 | open | Split termination CAN 1, CAN 2 | close A–C and B–C on end nodes |
| C1002, C1010 | 4n7 | Split termination capacitors | C0G, 0603 |
| R1004, R1009 | 100k | ~INT pull-ups | |

### 10.5. I/O Expander (U901, TCAL9538)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R903 | 10k, DNP | A_EPS_OK pull-down | |
| R904 | 10k | SAFE_MODE pull-down | holds the line low while no EPS drives it |
| R905, R906, R907 | 10k, DNP | A_3V3_BKP_EN, HDRM_EN, RF_EN pull-downs | fit only in a stack without an EPS; with an EPS, its own pull-downs hold these lines |
| R908, R909 | 10k | PMUX1_ST, PMUX2_ST pull-ups to +3V3 | TPS2121 asks for 6k to 20k (p. 6) |
| R901, R902 | 10k | ~INT and ~RESET pull-ups | |

### 10.6. IMU (U601, BNO086)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R604 | 10k | BOOTN pull-up | normal boot |
| R605 | 5k1 | PS0/WAKE pull-up | SPI mode |
| R607 | 5k1 | NRST pull-down | IMU in reset until GPIO16 is driven high |
| R606 | 100k | H_INTN pull-up | |
| R602, R603 | 100k | ENV_SDA, ENV_SCL pull-ups | |

### 10.7. Watchdog (U203, TPS3813)

| Ref | Default | Function | Notes |
|---|---|---|---|
| C208, C209 | 0.1u, 0.1u | WDT timing, in series | 50 nF, about 20 s |
| JP201 | 1–2 (VDD) | WDR window ratio | 2–3 for GND |
| SW201 | off | WDT ARM: watchdog to PMIC_Enable | dev builds |
| SW103 | RUN | BOOTLDR, RUN/FLASH: FLASH pulls nRPIBOOT low and opens the watchdog reset path | dev builds |
| R218 | 5k1 | WDI pull-up | Fan_PWM is open-drain |
| R219 | 10k | ~RESET pull-up to 3V3_WD | |
| C213 | 1u, DNP | Reset pulse stretch | only if the PMIC needs a longer pulse |

### 10.8. RTC Backup

| Ref | Default | Function | Notes |
|---|---|---|---|
| R201 | 1k | RTC cell series resistor | limits the CM5 PMIC charging current, see 6.9 |

## 11. Test Points, Indicators & Buttons

### 11.1. Test Points

TP104, TP704 and TP707 to TP709 are 1.2 mm through-hole pads for probes or wires, the others 1 mm SMD pads. 3V3_PMUX (U704 output, U502 input) has no test point; probe it at C714/C715. The source status lines have no test points either: probe PMUX1_ST at R908 pin 2 and PMUX2_ST at R909 pin 2, or read them through the expander (P5, P6). TP105 and TP106 stay in the schematic but are not on the board.

| Ref | Net | Function |
|---|---|---|
| TP101 | +3V3 | CM5 3.3 V output |
| TP102 | +3V3_M.2 | M.2 3V3 after U502, 0 V while PCIE_PWR_EN is low |
| TP103 | +5V | 5V rail after the eFuse |
| TP104 | GND | |
| TP107 | SPI_0_CAN_PICO | SPI0 MOSI |
| TP108 | SPI_0_CAN_POCI | SPI0 MISO |
| TP109 | SPI_0_CAN_SCL | SPI0 SCLK |
| TP110 | SPI_0_CAN_1_~CS | CAN 1 chip select |
| TP111 | SPI_0_CAN_2_~CS | CAN 2 chip select |
| TP112 | SPI_1_PER_PICO | SPI1 MOSI |
| TP113 | SPI_1_PER_POCI | SPI1 MISO |
| TP114 | SPI_1_PER_SCL | SPI1 SCLK |
| TP115 | SPI_1_IMU_~CS | IMU chip select |
| TP116 | SPI_1_FRAM_~CS | FRAM chip select |
| TP117 | M.2_UART_TX | UART2 TX |
| TP118 | M.2_UART_RX | UART2 RX |
| TP201 | WDI | Watchdog input (Fan_PWM, GPIO45) |
| TP202 | WD_~RESET | Watchdog ~RESET, U205 input |
| TP601 | IMU_~INT | BNO086 H_INTN |
| TP602 | IMU_WAKE | BNO086 PS0/WAKE |
| TP603 | IMU_~RESET | BNO086 NRST |
| TP701 | U701 ~FLT | eFuse fault |
| TP702 | U701 PG | eFuse power good |
| TP703 | M.2_PWR_OK | PoL power good |
| TP704 | 3V3_POL | PoL output |
| TP705 | U703 VSW | PoL switch node |
| TP707 | +5V_USB | USB VBUS |
| TP708 | A_VREG_5V | bacBus 5V |
| TP709 | GND | |
| TP901 | I2C_1_SCL | I2C_1 clock |
| TP902 | I2C_1_SDA | I2C_1 data |
| TP903 | GND | |

The power test points sit in one row, labelled `5VBUS|G|5VUSB` on the silkscreen: TP708 (bacBus 5V), TP104 (GND), TP707 (USB 5V). TP709 (GND, marked `G`) sits next to them, by TP704.

### 11.2. Indicators

- **D101** (white): +3V3 present, i.e. the CM5 is powered up. Off: CM5 shut down or off, or JP101 open.
- **D102** (white): +5V present after the eFuse. Off: no source, eFuse off or tripped, or JP102 open.
- **D103** (white): CM5 running. LED_nPWR is active while the CM5 is powered but shut down (CM5 datasheet p. 13); U201 inverts it. Off: CM5 shut down, or JP103 open.
- **D104** (green): CM5 activity, driven directly by LED_nACT (active low, CM5 datasheet p. 18). Off: idle, or JP104 open.
- **D105** (green): Ethernet activity (Ethernet_nLED3). Off: no traffic, or JP105 open.
- **D106** (green): M.2 activity (LED1#). Off: no card, idle, or JP106 open.

### 11.3. Buttons

- **SW101**: PWR_BUT, Panasonic EVQPUC02K. Press briefly to power on or off; hold for more than 5 s to force the CM5 to shut down (CM5 datasheet p. 14).
- **SW102**: RESET, Panasonic EVQPUC02K. Pulls PMIC_Enable low; the CM5 turns off while held and restarts on release. Resets the CM5 without power cycling the board. The CM5 datasheet recommends this only after an OS shutdown (p. 14).
- **SW103**: BOOTLDR, Nidec CAS-220TB slide switch (dev builds), positions RUN and FLASH. FLASH pulls nRPIBOOT low for RPIBOOT (USB device boot, firmware install) and opens the watchdog reset path. RUN for normal operation.
- **SW201**: WDT ARM, YE DSHP01TSGET DIP switch (dev builds). On connects the watchdog to PMIC_Enable, see 8. Ships off.

### 11.4. Jumpers

| Ref | Function | Default |
|---|---|---|
| JP107 | WL-~EN: disable Wi-Fi (if required for regulatory compliance) | Open |
| JP108 | BT-~EN: disable Bluetooth (if required for regulatory compliance) | Open |
| JP109 | EEPROM_~WP: CM5 EEPROM hardware write protection | Open |
| JP101 | LED-3V3 (D101) | Closed |
| JP102 | LED-5V (D102) | Closed |
| JP103 | LED-PWR (D103) | Closed |
| JP104 | LED-ACT (D104) | Closed |
| JP105 | LED-ETH (D105) | Closed |
| JP106 | LED-M.2 (D106) | Closed |
| JP201 | WDR: watchdog window ratio, 1–2 VDD, 2–3 GND | 1–2 (VDD) |
| JP1001 | CAN-TERM: CAN 1 split termination | Open |
| JP1002 | CAN-TERM: CAN 2 split termination | Open |

## 12. Known Limitations & Design Decisions

- **No current sensing**: the INA260s of v1 were removed and not replaced, for board space reasons.
- **CM5 only**: v1 also accepted the CM4. v2 uses CM5-specific pins (USB 3.0, PCIE_PWR_EN, PWR_Button, PMIC_Enable, CC1/CC2), so the CM4 is not supported.
- **CM5 variant**: the SD interface is not routed. Use a CM5 with eMMC, or a CM5 Lite booting from an NVMe card in J501.
- **5V budget**: the TPS2121 limits the 5V rail to about 2.4 A for the CM5, the CAN transceivers and the USB host port together. Supplies that offer more cannot be used beyond that, and the bacBus 5V is rated 2 A per connector on J9001.
- **3.3 V budget**: all carrier logic and both cameras run from the CM5's 600 mA 3.3 V output. The SiT5000 TCXO alone draws about 32 mA. If its frequency stability is not needed, a ±50 ppm XO in the same footprint draws about 4 mA: SiT8918B (pin 1 NC option) or the AEC-Q100 SiT8924B.
- **IMU on SPI**: the RP1's I2C controller does not handle clock stretching reliably, so the BNO086 runs on SPI rather than I2C.
- **Watchdog on Fan_PWM**: all 28 GPIOs are in use, so the watchdog input runs from the open-drain Fan_PWM pin with inverted logic. It must be pulsed in software.
- **No fan output and cooling**: Fan_PWM is the watchdog input, so a fan can't be driven. On v2r1, a bare CM5 under 4-core load reached 85–87 °C without throttling seen. Cooling without convection is up to the application; fit at least the official CM5 heat sink.
- **CM5 mounting**: screw the CM5 down, for example with the screws and standoffs of the official CM5 heat sink. Unscrewed, hard taps reset the BNO086 (contact loss on NRST) and a strong flex unseated the CM5 on v2r1.
- **No UART header**: the CM5's debug UART is available on the module's test points TP35/TP36.
- **USB protection** is 24 V class (ESD751 on VBUS and the USB host 5V, ESD752 on D+/D- and CC). It suits the supply side, but on D+/D- it clamps far above what the CM5's 3.3 V USB transceiver tolerates. A 5–6 V low-capacitance TVS on D+/D- is a candidate for the next revision, together with the MCU carrier.
- **No VBUS overvoltage protection**: D802 clamps around 36 V (ESD751 datasheet, section 6.6), and U703's PVIN is rated 18 V absolute maximum (FS1603 datasheet p. 5). Use 5 V USB supplies only. Overvoltage protection is planned for v3r1 ([#94](https://codeberg.org/buildacubesat-project/bac-hardware/issues/94)).
- **PCIe lane polarity**: see 6.5.
- **eFuse status**: U701's PG and ~FLT only reach test points. A readout is planned for v3r1 ([#95](https://codeberg.org/buildacubesat-project/bac-hardware/issues/95)).
- **Ethernet**: 10/100 only. No magnetics on the board – the link relies on the magnetics of the switch or PC port at the other end of the cable, so the carrier side has no galvanic isolation.
- **Payload power**: without R726 (flight builds), and in any stack with the EPS, the CM5 is off until the EPS drives A_PAYLOAD_EN high. An EPS reset power-cycles the CM5 (see 6.1). A latched eFuse fault is cleared by driving A_PAYLOAD_EN low (below 0.45 V) or removing power.
- **Button temperature range**: SW101 and SW102 (Panasonic EVQPUC02K) are rated −20 to +70 °C (EVQPU datasheet p. 1), narrower than the rest of the board. v2r1 used the C&K KMS223GP LFG, which PCBWay can't source. A side-actuated switch rated −40 to +85 °C on the same footprint is still to be found.
- **SYNC_PULSE** reaches GPIO14 through a series resistor, which limits the current into the RP1 while the CM5 is off and other nodes drive the line.

## 13. Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2025-04-03 | Respin of CM5 MINIMA Rev2 for the _Build a CubeSat_ structure: single bacBus on the Xp side, M.2 Key M for 2230/2242, two CSI connectors, 10/100 Ethernet via PicoBlade, USB-C, MCP251863 CAN, two INA260 current sensors, BNO086 IMU. |
| v2r1 | 2026-11-06 | Second-generation design, sample run. CM5 only; bacBus pinout v4r2 on the Ym side; one MCP251863 per bacBus CAN line; 5V eFuse with A_PAYLOAD_EN control; 3V3 PoL for the M.2 slot from USB (v1 needed the EPS for the PCIe 3.3 V); M.2 up to 2260; BNO086 on SPI with an external 32.768 kHz clock; SPI FRAM; TCAL9538 I/O expander for the bacBus control lines; external window watchdog; RTC backup cell; USB host port; INA260 current sensors removed. |
| v2r2 | 2026-12-01 | Dev Kit v1r1 release. 5V eFuse enable driven directly by A_PAYLOAD_EN, with a bias resistor in dev builds (JP701 and JP702 removed); watchdog on an always-on supply with an open-drain PMIC_Enable driver, BOOTLDR and WDT ARM switches instead of J101/J202, window ratio default WDR high; both CAN transceivers start in standby (10k); activity LED driven directly, power LED inverter with TTL input; pull-down footprints on A_3V3_BKP_EN, HDRM_EN and RF_EN (DNP, for a stack without an EPS), A_EPS_OK (DNP) and SAFE_MODE (fitted); TPS2121 status pull-ups fitted, 22 µF on both bus inputs and 100 nF soft-start capacitors; M.2 3V3 load switch (TPS22965); SYNC_PULSE series resistor; current-limited USB host power (TPS2553-1) on VBUS_EN; CAN split-termination capacitors 4n7 C0G in 0603; ITIMER resistor 33k; PoL in single-supply configuration, VCC off USB VBUS, VIN filter 2R7; M.2 activity LED fed from the switched M.2 rail; 1k series resistor for the RTC cell, carrier charging diode removed; IMU CLKSEL1 tied high (JP601 removed); USB_OTG_ID jumper removed; duplicate FRAM chip select pull-up removed; I2C_1 and watchdog test points; jumpers renamed JP107–JP109; PWR_BUT and RESET buttons now Panasonic EVQPUC02K (−20 to +70 °C). PCIe lane polarity unchanged (fix in v3r1). |

## 14. Notes

- Not flight-qualified. Intended for development and test environments, including high-altitude ballooning.
- The Linux BSP, device tree overlays and flight software are maintained in the `bac-software` repository.
- **v2r1 bring-up results** that carry over to v2r2 ([#90](https://codeberg.org/buildacubesat-project/bac-hardware/issues/90)): rpiboot flashing, both CAN buses (40 MHz TCXO and 20 MHz crystal), BNO086 on SPI, FRAM on SPI1, watchdog window about 20 s and lower boundary about 0.3 s, NVMe at 5 GT/s x1 through polarity inversion, both camera connectors, RTC charging from the CM5 PMIC. FS1603 telemetry: PVIN, VOUT, temperature and status are usable; IOUT (register 0x0E) reads 0 at M.2 loads.

### 14.1. v2r2 Bench Checks

Checks for the first v2r2 boards, collected from the v2r1 bring-up and the v2r2 changes. Results go on [#137](https://codeberg.org/buildacubesat-project/bac-hardware/issues/137).

**Power**

- **USB → bus switchover** ([#80](https://codeberg.org/buildacubesat-project/bac-hardware/issues/80)): USB and bacBus 5V present, CM5 running, unplug USB. The CM5 must stay up. Scope +5V_MUX (at C704) and TP103. On v2r1, U702 restarted on the bus input with an outage of about 500 ms; v2r2 has 100 nF soft-start capacitors (C701, C713) and 22 µF on both bus inputs (C716, C717). If the outage persists, ask TI.
- **Power-up ramp**: TP103 reaches 5 V within a few ms (C701 100 nF, about 0.78 V/ms, TPS2121 datasheet p. 24), not with the ~95 ms ramp of v2r1.
- **M.2 slot switch** ([#81](https://codeberg.org/buildacubesat-project/bac-hardware/issues/81)): CM5 off, 3.3 V on A_VREG_3V3 only – TP102 stays at 0 V. With PCIE_PWR_EN high, TP102 rises in about 1.3 ms. An NVMe card links through the lane polarity inversion and boots.
- **PoL**: VSW (TP705) under NVMe load – the negative spike reached −2.0 V on v2r1; check it with the v2r2 layout. Scope I2C_1 at TP901/TP902 for FS1603 clock stretching.
- **eFuse status**: PG and ~FLT at TP702/TP701, biased with 100k to +5V_MUX by hand (no pull-ups on v2r2).

**USB host J802** ([bac-software#281](https://codeberg.org/buildacubesat-project/bac-software/issues/281))

- Expected from the image: VBUS_EN (CM5 pin 111, RP1 GPIO42) is driven by RP1's first USB controller – low before Linux, high about 3 s into the kernel, and high for as long as Linux runs. Nothing in meta-bac touches it.
- Check: J802 pin 4 is 0 V before Linux and comes up a few seconds into the kernel. Note when it comes up relative to power-on, and that a USB device on J802 enumerates.
- Switching J802 off when it's unused is not needed.
- Once confirmed: #281 closes with a SUM line – J802's 5V follows VBUS_EN, which RP1's first USB controller drives high once Linux brings it up.

**Watchdog** (WDT ARM on, BOOTLDR in RUN, BAC image)

- After `poweroff`, the CM5 stays off.
- After a kernel panic (`echo c > /proc/sysrq-trigger`), U203's ~25 ms pulse restarts the CM5. If it doesn't, fit C213 (pulse stretch). Note the EEPROM settings `POWER_OFF_ON_HALT` and `WAKE_ON_GPIO`.
- Cold boot: the first rising WDI edge (TP201) comes within 11.3 s of +5V – U203 now starts with +5V, not with the CM5's 3.3 V. Also measure the reboot gap.
- BOOTLDR in FLASH: rpiboot works with WDT ARM on.

**Other**

- **RTC**: the CM5 PMIC charges the cell through R201; near full the current stays below Seiko's 0.5 mA, and `charging_voltage` reads 3000000.
- **CAN**: both transceivers sit in standby until the driver takes them out. Measure the CAN 2 crystal frequency (20 MHz, load capacitors C1008/C1009).
- **LEDs**: brightness of D101 (1k, from 3.3 V) against D102/D103 (5k1).
- **FRAM**: U603 (CY15B102Q) answers RDID as 2 Mbit ([#86](https://codeberg.org/buildacubesat-project/bac-hardware/issues/86)).
- **M.2 nuts**: M501–M503 fitted and on GND. Check the Dev Kit SSD against the nuts it doesn't use.
- **Slow USB droop** ([#80](https://codeberg.org/buildacubesat-project/bac-hardware/issues/80)): bacBus 5V at 5.00 V, USB from a bench supply, CM5 running. Lower the USB voltage slowly from 5.1 V to 4.2 V and back. Scope TP707 and TP103 and read PMUX1_ST (P5): note the switchover voltage (about 4.4 V by design), whether the mux chatters, and how low TP103 gets against the CM5's 4.75 V minimum. Repeat on the M.2 rail at TP102 under NVMe writes (switchover at about 2.9 V).
- **Deferred from v2r1**: UART2 loopback on a test card, CAN 2 failover with bac-sbc running ([bac-software#246](https://codeberg.org/buildacubesat-project/bac-software/issues/246)), the EPS lines with an EPS in the stack, SYNC_PULSE through R220 with another node driving it, the TCXO's share of the +3V3 current; optional: CLKO spurs on a spectrum analyser.

## 15. Acknowledgments

v1 of this board started as a respin of [CM5 MINIMA Rev2 by Pierluigi Colangeli](https://github.com/piecol/CM5_MINIMA_REV2). Little of the original schematic and none of its layout remain in v2, but many thanks to Pier for sharing his work and for his guidance on the respin. Please consider starring [CM5 MINIMA](https://github.com/piecol/CM5_MINIMA_REV2) and [supporting Pierluigi](https://www.buymeacoffee.com/pierluigicj).

## 16. License

[CERN OHL-S 2.0](../../LICENSE)

## 17. Contributing

Contributions are welcome – see [CONTRIBUTING.md](../../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## 18. Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
