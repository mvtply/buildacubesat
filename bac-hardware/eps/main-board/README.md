# EPS Main Board v2

**Subsystem**: EPS<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/eps-v2r4](https://bac.page/eps-v2r4)

**Design Files**:
- **Version**: v2r4
- **KiCad**: [`kicad10/`](kicad10/)
- **STM32CubeMX**: [`stm32cubemx/`](stm32cubemx/)

**Manufacturing Files**:
- **Version**: v2r4
- **KiCad**: v10
- **Date**: 2026-11-06
- **Release**: [eps-main-board-v2r4](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-main-board-v2r4)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-main-board-v2r4/bac-eps-main-board-v2r4-render.webp)

## Table of Contents

1. [Overview](#1-overview)
2. [Block Diagram](#2-block-diagram)
3. [Specifications](#3-specifications)
4. [Key Components](#4-key-components)
5. [Connectors and Interfaces](#5-connectors-and-interfaces)
    - 5.1 [Side Panel Connectors](#51-side-panel-connectors)
6. [On-Board Functions](#6-on-board-functions)
7. [Inhibit Logic](#7-inhibit-logic)
    - 7.1 [Lines](#71-lines)
    - 7.2 [Pull-Up and Pull-Down Logic](#72-pull-up-and-pull-down-logic)
    - 7.3 [Power-Up Sequence](#73-power-up-sequence)
    - 7.4 [Timed Inhibits](#74-timed-inhibits)
8. [MCU Pinout](#8-mcu-pinout)
9. [MCU Watchdog Behavior](#9-mcu-watchdog-behavior)
    - 9.1 [Enabling the Watchdog (JP803)](#91-enabling-the-watchdog-jp803)
    - 9.2 [Timing](#92-timing)
    - 9.3 [Window Lower Boundary (JP802)](#93-window-lower-boundary-jp802)
10. [I2C Address Table](#10-i2c-address-table)
    - 10.1 [I2C Bus 1](#101-i2c-bus-1)
    - 10.2 [I2C Bus 2](#102-i2c-bus-2)
11. [Configurable Components](#11-configurable-components)
    - 11.1 [Load Switch (U201, TPS1HB08)](#111-load-switch-u201-tps1hb08)
    - 11.2 [ADC (U202, ADS1115)](#112-adc-u202-ads1115)
    - 11.3 [LDO Temperature Sensor (U302, TMP1075)](#113-ldo-temperature-sensor-u302-tmp1075)
    - 11.4 [UVLO (U303, TPS3842A010)](#114-uvlo-u303-tps3842a010)
    - 11.5 [Pack Configuration](#115-pack-configuration)
    - 11.6 [Charger Module INA219 (U401)](#116-charger-module-ina219-u401)
    - 11.7 [Regulator Module INA219 (U601, U602) and PGOOD](#117-regulator-module-ina219-u601-u602-and-pgood)
    - 11.8 [Watchdog (U802, TPS3813K33)](#118-watchdog-u802-tps3813k33)
    - 11.9 [RTC Backup Battery (BT801)](#119-rtc-backup-battery-bt801)
    - 11.10 [Crystals](#1110-crystals)
    - 11.11 [CAN Bus](#1111-can-bus)
    - 11.12 [I2C Pull-Ups](#1112-i2c-pull-ups)
    - 11.13 [USB-C PD (U1103, HUSB238)](#1113-usb-c-pd-u1103-husb238)
    - 11.14 [Power Mux (U1102, TPS2121)](#1114-power-mux-u1102-tps2121)
    - 11.15 [Battery Bypass (JP401)](#1115-battery-bypass-jp401)
    - 11.16 [User LED](#1116-user-led)
    - 11.17 [Debug and Mechanical](#1117-debug-and-mechanical)
12. [Test Points, Indicators & Buttons](#12-test-points-indicators--buttons)
    - 12.1 [Test Points](#121-test-points)
    - 12.2 [Indicators](#122-indicators)
    - 12.3 [Buttons and Switches](#123-buttons-and-switches)
    - 12.4 [Jumpers](#124-jumpers)
13. [Power Sources](#13-power-sources)
14. [Known Limitations & Design Decisions](#14-known-limitations--design-decisions)
15. [Open Verification](#15-open-verification)
16. [Revision History](#16-revision-history)
17. [Notes](#17-notes)
18. [License](#18-license)
19. [Contributing](#19-contributing)
20. [Supporting This Project](#20-supporting-this-project)

## 1. Overview

The EPS main board is the central component of the _Build a CubeSat_ electrical power system. Version 2 uses an STM32F405 MCU and the bacBus pinout v4r2.

The board has one position for a battery charger module (BQ25306, charging from 12 V USB-C PD or solar) and one for a buck regulator module (TPSM5D1806, 5 V and 3.3 V). Apart from CAN, the board does not feature component-level redundancy (see 14.). USB-C PD input is set to 12 V, 2.75 A by default and is adjustable (see 11.13).

The board connects to bacBus on the Ym side (bacBus A). BacBus B on the Yp side is a pass-through only. Side panel connectors are pads designed for pogo pins on the upcoming side panels (in development), with 14 pins per side – of which 2 per side are reserved for magnetorquers (in development). See 5.1 for the side panel pinout.

The battery pack connects through a pair of battery contact PCBs. The development kit uses a 2S2P pack of LG INR18650 MJ1 cells. The main board has provisions for 4S and 4P (1S) packs, but the current charger and buck modules only work with 2S (see 11.5 and 14.).

The RBF and deployment switch lines are also exposed via jumpers for manual pull-down during development. See 7. for the inhibit logic.

## 2. Block Diagram

```mermaid
flowchart TB
    PANELS["4x side panels\nPogo pin pads"] --> SOLAR["Solar (PV)"]
    SOLAR --> MUX["Power mux\nTPS2121"]
    USB["USB-C PD\n12 V, 2.75 A default"] --> MUX
    BAT["Battery pack\n2S2P, 7.2 V nom"] --> LSW["Load switch\nTPS1HB08 + ADS1115"]
    MUX --> CHGR["Charger module\nINA219 sensing"]
    CHGR --> VBAT(("VBAT"))
    LSW --> VBAT
    MUX -. "Battery bypass jumper\n(JP401, default open)" .-> VBAT
    VBAT --> LDO["LDO + UVLO\nLDO40L, 3V3_BKP"] & VREG["Regulator module\n2x INA219, 3V3_MAIN and 5V_MAIN"]
    MCU["STM32F405 MCU\nWatchdog, RTC backup"] <--> LSW & CAN["2x TCAN334\nCAN, redundant"] & SWD["SWD\nARM 2x5 header"] & UART["UART debug\n1x4 footprint"]
    MCU <== DC system signals ==> BUS["bacBus A (Ym)\nPower + signals"]
    CAN <--> BUS
    VREG == "3.3 V, 5 V" ==> BUS
    USB -- "USB 2.0" --> MCU
```

## 3. Specifications

- **Dimensions**: 91.5 mm × 91.5 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 4
- **Copper Weight**: 1 oz outer, 1 oz inner, 70% residual
- **Stackup**: [PCBWay standard 4L](../../resources/pcbway-stackups/PCBWay-4L-O1oz-I1oz-stackup.pdf)
    1. F.Cu-SIG
    2. In1.Cu-GND
    3. In2.Cu-PWR
    4. B.Cu-MIX
- **Impedance Targets**: Not controlled.
    - USB 2.0 FS differential pair: 0.25 mm trace / 0.2 mm gap
    - CAN differential pairs: 0.14 mm trace / 0.14 mm gap.
- **Panelization**: No
- **Mounting**: Top of EPS bay with standoffs and M3x30 bolts and nuts
- **Stacking**: bacBus connection on Ym using bacBus pinout v4r2
- **ECAD**: KiCad 10

## 4. Key Components

| Designator | Part | Function | Grade | Upgrade Path |
|---|---|---|---|---|
| U201 | TI TPS1HB08AQPWPRQ1 | Load switch (battery disconnect) | Automotive | – |
| U202 | TI ADS1115IRUGR | ADC, load switch sense and battery voltage | Industrial | ADS1115QNKSRQ1 (automotive, different footprint: UQFN) |
| U301 | ST LDO40LPU33RY | 3.3 V LDO (3V3_BKP bootstrap) | Automotive | – |
| U302 | TI TMP1075DSGR | Temperature sensor (LDO) | Industrial | TMP75BQDRQ1 (automotive, different footprint: SOIC) |
| U303 | TI TPS3842A010DRLR | Under-voltage lockout | Industrial | TPS3842A010DRLRQ1 (automotive, drop-in) |
| U401 | TI INA219BIDCNR | Current sensor, charger module | Industrial | INA220BQDGSRQ1 (automotive, different footprint: VSSOP) |
| U601 | TI INA219BIDCNR | Current sensor, regulator module (5 V rail) | Industrial | See U401 |
| U602 | TI INA219BIDCNR | Current sensor, regulator module (3.3 V rail) | Industrial | See U401 |
| U801 | ST STM32F405RGT7 | MCU | Industrial | – |
| U802 | TI TPS3813K33DBVR | External watchdog | Industrial | TPS3813K33MDBVREP (enhanced product, drop-in) |
| U901 | TI TCAN334GDCNR | CAN transceiver, CAN FD capable (CAN-1) | Industrial | TCAN3404DDFRQ1 (automotive, different footprint: SOT-23-THN DDF; STB has an internal pull-up, so undriven STB means standby) |
| U1001 | TI TCAN334GDCNR | CAN transceiver, CAN FD capable (CAN-2) | Industrial | See U901 |
| U1102 | TI TPS2121RUXR | Power mux (PV vs. USB-C) | Industrial | – |
| U1103 | Hynetek HUSB238-002DD | USB-C PD 3.0 sink controller | Industrial | – |

## 5. Connectors and Interfaces

- **bacBus A (Ym)**: 2x Amphenol MDT350M01001VT (M.2 connector), [bacBus pinout v4r2](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus). BacBus B (Yp) is a pass-through only. The minimal bacBus interconnect to the Zm side is the 40 mm variant (32.5 mm long), which limits component height on the first board below the EPS to ~5 mm. The 45 mm variant (37.5 mm long) is recommended if ~10 mm max. component height is needed. Contact rating 0.5 A per contact; regulator 3V3 (A_VREG_3V3) 6 + 6, 5V 4 (J9001) + 5 (J9002), VBAT 4 + 4 contacts. The EPS 3V3 (3V3_BKP) is on one contact per connector. These are contact-rating totals, not system current limits.
- **Battery Pack**: J201–J204, each with 2× Mill-Max 0337-0-67-80-15-27-10-0 receptacles for the battery contact PCBs.
- **Module Landing Pads**: J401 (charger module) and J601 (regulator module), each fitted with 4× Würth WR-PHD 1×8 sockets (61300811821). The modules carry the matching pin headers (61300811121) or can be soldered directly.
- **USB-C**: USB 2.0 receptacle with PD 3.0 sink controller (HUSB238). 12 V, 2.75 A default, adjustable (see 11.13).
- **SWD (J801)**: ARM Cortex debug connector, 2x5 pin, 1.27 mm pitch, fitted with a Samtec FTSH-105-01-F-D-RA-K right-angle header for in-stack access. The hybrid footprint also takes a Tag-Connect TC2050-IDC-NL cable.
- **UART Debug (J803)**: 1x4 pin header footprint, 2.54 mm pitch, vertical, not fitted. Pin 1: +3V3, Pin 2: GND, Pin 3: UART_RX (PC11), Pin 4: UART_TX (PC10), UART4. The silkscreen reads "+ | - | R | T"; RX and TX are the MCU's, so the adapter's TX goes to R. Pin 1 is a reference only – don't feed 3.3 V from the USB-UART adapter, it would power the whole 3V3 net including 3V3_BKP on the bacBus. Intended as a secondary debug console alongside USB CDC.
- **Communication**: Classical CAN on bacBus via 2x TCAN334 (redundant, see 11.11); the STM32F405's bxCAN does not support CAN FD. 2 I2C buses used locally on-board (see 10.).

### 5.1. Side Panel Connectors

Each side of the EPS main board has a 1x14 pad array – J1201 (Xm), J1202 (Yp), J1203 (Ym), J1204 (Xp) – with positions 12 and 13 left empty on v2r4, intended as pogo pin targets for the upcoming side panels and magnetorquers (both in development). The pinout is identical across all four sides, with net names suffixed by side (e.g. MTQ_Xp_B, VPV_Xp). Power, VPV, RBF and the deployment switch lines are connected on all four sides; the magnetorquer and I2C pins are not connected in this revision (see the table). Each pad has a THT test point that can be used for experimentation. Pad numbering is on the back silkscreen.

| Pin | Net | Function | Notes |
|---|---|---|---|
| 1 | MTQ_x_B | Magnetorquer B | Future use, currently NC |
| 2 | 3V3_x | 3.3 V supply to panel | The EPS 3V3 (3V3_BKP). To be added: switch and PANEL_x_EN signal |
| 3 | GND | System ground |  |
| 4 | VPV | Solar panel voltage input | Connected to power mux via ESD protection (ESD751) |
| 5 | PANEL_x_SDA | I2C data | Future use, currently NC. When connected, external pull-ups will be required on the side panel – the on-board I2C pull-ups (see 11.12) are for the local buses only. |
| 6 | PANEL_x_SCL | I2C clock | Future use, currently NC. See pin 5. |
| 7 | VPV | Solar panel voltage input | Second VPV pin for redundancy, merged with pin 4 |
| 8 | GND | System ground |  |
| 9 | RBF | Remove before flight | Directly connected to inhibit logic (see 7.) |
| 10 | DEPLOY_SW_1 | Deployment switch 1 | DSW_1 and DSW_2 are merged in this revision but may be separated for redundancy in future revisions |
| 11 | DEPLOY_SW_2 | Deployment switch 2 | See pin 10 |
| 12 | NC | – | Reserved, e.g. for PANEL_x_EN. No pad on v2r4 |
| 13 | NC | – | Reserved. No pad on v2r4 |
| 14 | MTQ_x_A | Magnetorquer A | Future use, currently NC |

## 6. On-Board Functions

- Main battery pack disconnect load switch with current and temperature sensing (TPS1HB08, read by the ADS1115)
- Battery voltage sensing on the cell side (ADS1115)
- Local 3V3 LDO for system bootstrapping, with under-voltage lockout and a UVLO bypass switch for bench use (SW101)
- RBF and deployment switch inhibits, implemented via the LDO and the load switch, with development jumpers (see 7.)
- Power routing between inputs (battery, solar or USB-C), charger module, voltage regulator module and bacBus A
- Power sequencing and measurement via the MCU and peripherals (load switch, ADS1115 ADC, INA219 sensors)
- Monitoring and control of system-wide signals:
  - A_EPS_OK
  - SYNC_PULSE
  - SAFE_MODE
  - A_3V3_BKP_EN
  - HDRM_EN
  - RF_EN
  - A_PAYLOAD_EN
- Inter-board communication via redundant CAN transceivers (TCAN334). A_CAN_1 and A_CAN_2 on bacBus A
- LDO temperature measurement via TMP1075
- MCU supervision via an external watchdog (TPS3813K33, see 9.) and an RTC backup battery holder for timekeeping continuity (6.8 mm cells, Seiko MS621T recommended)

## 7. Inhibit Logic

The EPS implements a two-stage inhibit system to prevent the satellite from powering up before deployment. The inhibit lines are exposed via jumpers for development use.

### 7.1. Lines

- **RBF** (Remove Before Flight): Controls the LDO enable path. When pulled low, the LDO is disabled, 3V3_BKP is not generated, and the system cannot bootstrap. During development, this line can be held low by a jumper on JP101 that is removed before launch.
- **DSW_1 / DSW_2** (Deployment Switches): Control the load switch enable path. When pulled low, the load switch disconnects the battery pack from VBAT. During development, these lines can be held low by a jumper on JP102. When the system is integrated in a deployer, these lines are held low by the deployment switches and released after separation. DSW_1 and DSW_2 currently merge at the load switch input, so JP103 is not on the board.

### 7.2. Pull-Up and Pull-Down Logic

- **LDO_EN**: R301 + R302 (2x 100k to VBAT). The RBF jumper (JP101) and the UVLO output (U303, open drain) pull it to GND.
- **LSW_EN**: R203 + R204 (2x 100k to the cell side, +BAT), bottom R211 + R212 (2x 100k to GND), so EN sits at half the pack voltage, between the TPS1HB08 VIH of 2.0 V and 5.5 V (DS rev. E, p. 6, p. 9). The DSW_1 jumper (JP102) and the deployment switches pull it to GND. The divider draws ~84 µA from the cells at 8.4 V with DSW released and ~168 µA (R203/R204 alone) while DSW is held low.

With no jumpers fitted and the deployment switches released, the lines float high and the system powers up. During development, the jumpers keep the system inhibited. Removing them simulates the flight power-up sequence.

### 7.3. Power-Up Sequence

1. **DSW_1 / DSW_2 released** – the load switch connects the battery pack to VBAT
2. **RBF released and VBAT above the UVLO turn-on threshold** (7.77 V for 2S, or SW101 ON) – the LDO enables. If VBAT crossing the threshold (or switching SW101 ON) comes last, the UVLO reset delay adds ~2.9 s (see 11.4); if releasing RBF comes last, the LDO enables at once.
3. **3V3_BKP available** – the MCU boots and the firmware takes over power sequencing

### 7.4. Timed Inhibits

Once the MCU boots, the EPS firmware holds RF_EN and HDRM_EN low. RF_EN rises after 45 minutes of EPS uptime, counted from deployment, since the deployment switches gate the EPS supply; an EPS reset restarts the count. HDRM_EN rises the same way after `CONFIG_ROCI_HDRM_INHIBIT_S`, 30 minutes by default, the CubeSat Design Specification minimum; the mission value is open on [bac-software#192](https://codeberg.org/buildacubesat-project/bac-software/issues/192). The pull-downs keep both lines low from reset until the firmware drives them. Caveat: the count is tied to deployment only on the battery path. With an input on VPV or USB-C, the charger can feed VBAT behind the load switch (its STB floats while the MCU is off), so the EPS can boot with the deployment switches still pressed and start the count early – in practice only with lit panels or USB inside the deployer. Moving the charger to the cell side (evaluated for v3r1, see 14.) would remove this path. The node each line enables is expected to latch it once it rises (see [bac-hardware#63](https://codeberg.org/buildacubesat-project/bac-hardware/issues/63)).

## 8. MCU Pinout

MCU: ST STM32F405RGT7 (LQFP-64)

RF_EN, SAFE_MODE, HDRM_EN, A_EPS_OK, A_PAYLOAD_EN and A_3V3_BKP_EN are driven only by the EPS (push-pull, 10k pull-downs R811–R816, off by default); other nodes only read them. An OBC requests payload or 3V3_BKP power over CSP, and the EPS decides and switches. SYNC_PULSE is driven by whichever node has the OBC role; on the EPS the role is set at build time.

| Pin | STM32 | Net | Dir | Peripheral | Function | Notes |
|---|---|---|---|---|---|---|
| 1 | VBAT | VBAT_RTC | – | – | RTC backup battery | BT801, fed from 3V3 via D802 + R805 (see 11.9) |
| 2 | PC13 | WDI_EXT | O | GPIO | External watchdog input | Pulled low (R806 100k) |
| 3 | PC14 | 32KHZ_IN | – | RCC | 32.768 kHz crystal in | |
| 4 | PC15 | 32KHZ_OUT | – | RCC | 32.768 kHz crystal out | |
| 5 | PH0 | 20MHZ_IN | – | RCC | 20 MHz crystal in | |
| 6 | PH1 | 20MHZ_OUT | – | RCC | 20 MHz crystal out | |
| 7 | NRST | RESET | – | SYS | MCU reset | Pulled up (R801 10k); watchdog reset via JP803 |
| 8 | PC0 | A_VREG_1_EN | O | GPIO | Regulator module output 1 (5 V) enable | Pulled low on the regulator module (100k) |
| 9 | PC1 | A_VREG_2_PGOOD | I | GPIO | Regulator module output 2 (3.3 V) power good | Open drain, pulled up (R819 100k) |
| 10 | PC2 | A_VREG_1_PGOOD | I | GPIO | Regulator module output 1 (5 V) power good | Open drain, pulled up (R818 100k) |
| 11 | PC3 | A_VREG_2_EN | O | GPIO | Regulator module output 2 (3.3 V) enable | Pulled low on the regulator module (100k) |
| 12 | VSSA | GND | – | – | Analog ground | |
| 13 | VDDA | +3V3 | – | – | Analog supply | |
| 14 | PA0 | A_CHG_STAT | I | GPIO | Charger module status | Open drain, pulled up on the charger module |
| 15 | PA1 | A_CHG_STB | O | GPIO | Charger module standby | High = standby; low or floating = charging enabled |
| 16 | PA2 | LSW_DIA | O | GPIO | Load switch diagnostics enable | Series R201 10k |
| 17 | PA3 | LSW_SEL | O | GPIO | Load switch sense select | Series R202 100R |
| 18 | VSS | GND | – | – | Ground | |
| 19 | VDD | +3V3 | – | – | Digital supply | |
| 20 | PA4 | – | – | – | Reserved for LDO_MUX_STAT in v3 | NC |
| 21 | PA5 | – | – | – | Unused | NC |
| 22 | PA6 | – | – | – | Unused | NC |
| 23 | PA7 | A_EPS_OK | O | GPIO | EPS OK signal | Pulled low (R814 10k) |
| 24 | PC4 | SYNC_PULSE | I | GPIO | Sync pulse | Series R817 10k. Output in OBC role, otherwise input with internal pull-down |
| 25 | PC5 | SAFE_MODE | O | GPIO | Safe mode signal | Pulled low (R815 10k) |
| 26 | PB0 | A_3V3_BKP_EN | O | GPIO | 3V3_BKP enable signal | Pulled low (R813 10k) |
| 27 | PB1 | HDRM_EN | O | GPIO | Hold-down and release mechanism enable | Driven low by the EPS for the HDRM inhibit time (30 min by default, see 7.4), pulled low (R816 10k) |
| 28 | PB2 | RF_EN | O | GPIO | RF enable | Driven low by the EPS for 45 min of uptime, pulled low (R811 10k) |
| 29 | PB10 | I2C_2_SCL | IO | I2C2 | I2C bus 2 clock | |
| 30 | PB11 | I2C_2_SDA | IO | I2C2 | I2C bus 2 data | |
| 31 | VCAP_1 | VCAP_1 | – | – | Internal regulator cap | C801 |
| 32 | VDD | +3V3 | – | – | Digital supply | |
| 33 | PB12 | A_CAN_2_RX | I | CAN2 | CAN bus 2 receive | |
| 34 | PB13 | A_CAN_2_TX | O | CAN2 | CAN bus 2 transmit | Pulled up (R1005 10k) |
| 35 | PB14 | A_CAN_2_STB | O | GPIO | CAN transceiver 2 standby | Internal pull-down in the TCAN334G (normal mode) |
| 36 | PB15 | A_CAN_2_SHDN | O | GPIO | CAN transceiver 2 shutdown | Internal pull-down in the TCAN334G (normal mode) |
| 37 | PC6 | – | – | – | Unused | NC |
| 38 | PC7 | – | – | – | Unused | NC |
| 39 | PC8 | – | – | – | Unused | NC |
| 40 | PC9 | – | – | – | Unused | NC |
| 41 | PA8 | – | – | – | Unused | NC |
| 42 | PA9 | – | – | – | USB VBUS sensing, not used | NC (R804/C817 not on the board, see 14.) |
| 43 | PA10 | VIN_STAT | I | GPIO | Power mux status (TPS2121 ST) | High = USB, low = VPV; pulled up (R1101 10k) |
| 44 | PA11 | USB_DN | IO | USB_OTG_FS | USB D– | |
| 45 | PA12 | USB_DP | IO | USB_OTG_FS | USB D+ | |
| 46 | PA13 | SWDIO | IO | SYS | SWD data | |
| 47 | VCAP_2 | VCAP_2 | – | – | Internal regulator cap | C802 |
| 48 | VDD | +3V3 | – | – | Digital supply | |
| 49 | PA14 | SWCLK | I | SYS | SWD clock | |
| 50 | PA15 | LED | O | GPIO | User LED | Active high |
| 51 | PC10 | UART_TX | O | UART4 | UART debug TX | |
| 52 | PC11 | UART_RX | I | UART4 | UART debug RX | |
| 53 | PC12 | – | – | – | Unused | NC |
| 54 | PD2 | A_PAYLOAD_EN | O | GPIO | Payload enable | Pulled low (R812 10k) |
| 55 | PB3 | SWO | O | SYS | SWD trace output | |
| 56 | PB4 | A_CAN_1_STB | O | GPIO | CAN transceiver 1 standby | Internal pull-down in the TCAN334G (normal mode) |
| 57 | PB5 | A_CAN_1_SHDN | O | GPIO | CAN transceiver 1 shutdown | Internal pull-down in the TCAN334G (normal mode) |
| 58 | PB6 | I2C_1_SCL | IO | I2C1 | I2C bus 1 clock | |
| 59 | PB7 | I2C_1_SDA | IO | I2C1 | I2C bus 1 data | |
| 60 | BOOT0 | BOOT | I | SYS | Boot mode select | Pulled low (R803 100k); JP801 to 3V3 |
| 61 | PB8 | A_CAN_1_RX | I | CAN1 | CAN bus 1 receive | |
| 62 | PB9 | A_CAN_1_TX | O | CAN1 | CAN bus 1 transmit | Pulled up (R905 10k) |
| 63 | VSS | GND | – | – | Ground | |
| 64 | VDD | +3V3 | – | – | Digital supply | |

## 9. MCU Watchdog Behavior

The external watchdog (TPS3813K33, U802) monitors the MCU and resets it if the firmware stops pulsing WDI. References: TPS3813 DS SLVS331J, Table 7-2 p. 11, Tables 7-3/7-4 p. 12.

### 9.1. Enabling the Watchdog (JP803)

The watchdog is disabled by default: solder jumper JP803 (WD-BYP) between the watchdog output and NRST is open. Close it to let the watchdog reset the MCU. The JP803 pads double as a test point for the watchdog reset output. While JP803 is open, U802 does not supervise 3V3 either, and only the STM32 brown-out reset (BOR) does. BOR level 3 is set in the option bytes at production with STM32CubeProgrammer; the firmware only checks it at boot and reports the level in housekeeping ([bac-software#180](https://codeberg.org/buildacubesat-project/bac-software/issues/180)).

### 9.2. Timing

- **Timeout**: set by C818 (22 nF C0G, ±5 %) on WDT: t_window = (C_ext / 15.55 pF + 1) × 6.25 ms = ~8.8 s typ, 6.3 s to 11.6 s worst case.
- **Power-up**: the reset output releases ~25 ms after 3V3 rises above ~2.97 V (2.93 V threshold plus 40 mV hysteresis). The first rising edge on WDI must follow within t_window (6.3 s worst case), otherwise the reset output is pulled low for ~25 ms and the MCU resets. The watchdog itself cannot be disabled.
- **WDI**: only rising edges count. WDI is driven push-pull by PC13 (WDI_EXT); the 100k pull-down (R806) holds it low while the MCU is in reset or booting. The firmware should pulse it from the main health loop – not from a timer or PWM, which would keep running through a hang. One pulse every ~2.5 s (rising edges 2.5 s apart) stays clear of both window limits.

### 9.3. Window Lower Boundary (JP802)

From the second edge onward, each edge must land between the lower boundary and t_window. The lower boundary is set by WDR via solder jumper JP802:

| JP802 | Window | Lower boundary | Worst case |
|---|---|---|---|
| Pads 1 + 2 bridged, WDR to VDD (default) | Long | t_window / 64.5 | 0.23 s |
| Pads 2 + 3 bridged, WDR to GND | Short | t_window / 25.8 | 0.49 s |

The silkscreen says "long" and "short". Both settings are window modes; the lower boundary cannot be switched off, and WDR must not float (DS p. 3, p. 8). The long window accepts pulses earlier after the previous one; the short window is the stricter setting. To change it, cut the bridge between pads 1 and 2 and bridge pads 2 and 3.

## 10. I2C Address Table

All devices are on the local I2C buses (I2C1 and I2C2). No I2C devices are currently addressed via bacBus or side panel connectors. On-board pull-up resistors are fitted for both buses (I2C-1: R807/R808, I2C-2: R809/R810, all 10k). No external pull-ups are required on the charger module, regulator module, or any bacBus peripheral connecting to these buses.

### 10.1. I2C Bus 1

| Device | Designator | Function | Binary | Hex | Dec |
|---|---|---|---|---|---|
| ADS1115 | U202 | ADC, load switch sense and battery voltage | 1001000 | 0x48 | 72 |
| TMP1075 | U302 | LDO temperature sensor | 1001001 | 0x49 | 73 |

### 10.2. I2C Bus 2

| Device | Designator | Function | Binary | Hex | Dec |
|---|---|---|---|---|---|
| INA219 | U401 | Current sensor, charger module | 1000010 | 0x42 | 66 |
| INA219 | U601 | Current sensor, regulator 5 V rail | 1000101 | 0x45 | 69 |
| INA219 | U602 | Current sensor, regulator 3.3 V rail | 1000000 | 0x40 | 64 |

## 11. Configurable Components

### 11.1. Load Switch (U201, TPS1HB08)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R205 | 16k | Current limit (ILIM) | ~10 A (5k: 32 A, 25k: 6.4 A). DS rev. E, pp. 21–22 |
| R206 | 1k | Sense resistor (SNS) | 0.2 V/A, 10 A = 2.0 V on ADS1115 AIN0. DS rev. E, pp. 40–41 |
| R210 | 10k | SNS series resistor | Limits the clamp current into the ADC in a SNS fault |
| R201 / R202 | 10k / 100R | DIA_EN / SEL1 series resistors | From PA2 / PA3 |
| R211 / R212 | 2x 100k | Bottom of the EN divider | Per pack configuration, see 11.5 |
| LATCH | GND | Fault behavior | Auto-retry after a fault. DS rev. E, pp. 27–28 |

### 11.2. ADC (U202, ADS1115)

Two single-ended channels with RC filters after the series resistors. AIN2/AIN3 and ALERT/RDY are unused and not connected (ADS1115 DS SBAS444E §9.1.4, p. 29).

| Ref | Default | Function | Notes |
|---|---|---|---|
| ADDR pin | GND (0x48) | I2C address | GND = 0x48, VDD = 0x49, SDA = 0x4A, SCL = 0x4B |
| AIN0 | LSW_VSNS | Load switch current / temperature sense | Via R210 10k, C203 0.1 µF |
| AIN1 | BAT_VSNS | Battery voltage, cell side (+BAT) | Via R207/R208 and R209 100R, C204 0.1 µF |
| R207 / R208 | 100k / 5k1 | Battery divider | × 0.0485: 2S 8.4 V → 0.41 V, 4S 16.8 V → 0.82 V; the ±1.024 V PGA range covers both. Draws ~80 µA from the cells at 8.4 V, also in storage; with the load switch EN divider (see 7.2) the cell-side draw is ~165 µA (DSW released) to ~250 µA (DSW held low). |

V_BAT = V_AIN1 × 105.1 / 5.1.

### 11.3. LDO Temperature Sensor (U302, TMP1075)

| Ref | Default | Function | Notes |
|---|---|---|---|
| A0 / A1 / A2 pins | VDD / GND / GND (0x49) | I2C address | Address table: DS rev. F, p. 14 |

### 11.4. UVLO (U303, TPS3842A010)

The TPS3842 RESET output (open drain) pulls the LDO EN low on undervoltage. 10 % hysteresis; CTS sets the undervoltage deglitch time and CTR the reset-release delay, both ~2.86 s.

| Ref | Default | Function | Notes |
|---|---|---|---|
| R303 | 100k | UVLO divider, top | Per pack configuration, see 11.5 |
| R304 + R305 | 10k + 1k | UVLO divider, bottom (11k) | Ratio 0.0991: turn-off 7.06 V (3.53 V/cell), turn-on 7.77 V (3.88 V/cell) for 2S |
| SW101 | OFF (Dev Kits ship with it ON) | UVLO bypass (1-position DIP switch, YE DSHP01TSGET) | ON ties SENSE to VBAT: the UVLO never trips and the LDO runs below 7.06 V, e.g. 5 V USB for flashing with JP401 closed and no pack. Also needed to start from 12 V USB-C with the charger module but no pack (see 13). Set it to OFF when cells are fitted: with SW101 ON the EPS keeps drawing from an empty pack. The LDO comes up ~2.9 s after switching ON. A failed-open contact leaves the UVLO active. May be omitted for flight (not fitted = UVLO active). |

### 11.5. Pack Configuration

Change these together with the battery contact PCBs. Only 2S works with the current charger and buck modules: the BQ25306 charges 1S/2S only (VBATREG ≤ 9.0 V, BQ25306 DS SLUSDC7A p. 1, p. 9), the TPSM5D1806 takes 4.5–15 V with 16 V abs max (DS SLUSDV8B p. 5), and a 4P (1S) pack is below both the buck's minimum and the LDO's ~3.5 V. The 4S and 4P values are provisions for future modules.

| Pack | R211 / R212 (load switch EN, bottom) | R303 (UVLO top) | UVLO off / on |
|---|---|---|---|
| 2S (default) | 2x 100k | 100k | 7.06 V / 7.77 V |
| 4S | 2x 33k | 210k | 14.06 V / 15.47 V |
| 4P (1S) | DNP | 44k2 | 3.51 V / 3.86 V |

R211/R212 keep the load switch EN between VIH 2.0 V and 5.5 V (TPS1HB08 DS rev. E, p. 6, p. 9). R303 is on the LDO sheet; the bottom of the UVLO divider stays R304 + R305 = 11k. On the board, R211 sits on the back next to R203 and R212 on the front next to R204, both marked "PACK"; R303 is on the front near the Xm edge.

### 11.6. Charger Module INA219 (U401)

| Ref | Default | Function | Notes |
|---|---|---|---|
| A0/A1 pins | SDA/GND (0x42) | I2C address | See INA219 address selection table in datasheet |
| R401 | 20 mΩ | Shunt, charger input | Four-terminal 0612 |

### 11.7. Regulator Module INA219 (U601, U602) and PGOOD

| Ref | Default | Function | Notes |
|---|---|---|---|
| U601 A0/A1 | VS+/VS+ (0x45, dec 69) | I2C address, 5 V rail | See INA219 address selection table in datasheet |
| U602 A0/A1 | GND/GND (0x40, dec 64) | I2C address, 3.3 V rail | See INA219 address selection table in datasheet |
| R601 / R602 | 20 mΩ | Shunts, 5 V / 3.3 V rail | Four-terminal 0612 |
| R818 / R819 | 100k | PGOOD1 / PGOOD2 pull-ups to 3V3 | The module PGOOD pins are bare open-drain outputs. High = output within ±10 % of target, low = fault or channel off. Only valid with the channel enabled and after soft start; reads high with no module fitted (TPSM5D1806 DS p. 19). |

Use buck module v2r3 or later with this board (see 14.).

### 11.8. Watchdog (U802, TPS3813K33)

| Ref | Default | Function | Notes |
|---|---|---|---|
| JP803 | Open | WD-BYP | Open = watchdog does not reset the MCU; close to enable (see 9.1) |
| JP802 | Long window (WDR to VDD) | Window lower boundary | Long = t_window / 64.5, short (WDR to GND) = t_window / 25.8 (see 9.3) |
| C818 | 22 nF C0G | Timeout | ~8.8 s typ (see 9.2) |

### 11.9. RTC Backup Battery (BT801)

Dev kits ship without a cell. VBAT is fed from 3V3 via D802 (BAS116) and R805.

| Ref | Default | Function | Notes |
|---|---|---|---|
| R805 | 10k | Charge resistor | Charges a rechargeable cell (Seiko MS621T recommended) at (3V3 − Vf − Vcell) / 10k, ~65 µA into an empty 2.0 V cell, or powers VBAT when no cell is fitted. Never fit 0R with a cell. Leave R805 DNP only with a non-rechargeable cell. |

The cell charges to roughly 2.7–3.0 V – at first below Seiko's 2.8 V minimum charge voltage, which reduces its capacity, and never above 3.3 V. SR60/SR66 silver-oxide cells fit the holder but are below the 1.65 V VBAT minimum.

### 11.10. Crystals

| Ref | Part | Load caps | Notes |
|---|---|---|---|
| Y802 | Epson X1A0001410006 (32.768 kHz, CL 6 pF, ESR 50 kΩ max, ±20 ppm) | C804/C808, 4.7 pF C0G | LSE. Gain margin ~6.7 on the STM32F405 (AN2867 asks ≥ 5). Geyer 12.87081 is a drop-in alternative. |
| Y801 | ECS-200-9-33B-CTP-TR (20 MHz, CL 9 pF) | C803/C807, 10 pF C0G | HSE |

### 11.11. CAN Bus

Bus bitrate 500 kbit/s. STB and SHDN of both TCAN334G are controlled by the MCU and default to normal mode via the transceivers' internal pull-downs.

| Ref | Default | Function | Notes |
|---|---|---|---|
| JP901 | Open | CAN-1 split termination | Close to enable 2x 60R4 (R903/R904) + 4.7 nF (C901) split termination |
| JP1001 | Open | CAN-2 split termination | Close to enable 2x 60R4 (R1003/R1004) + 4.7 nF (C1001) split termination |
| R905 / R1005 | 10k | TXD pull-ups | Fitted; TI advises not to rely on the internal pull-up (TCAN334G DS §6.3.6, p. 20) |
| R901, R902 / R1001, R1002 | 100R | TXD/RXD series resistors | |

### 11.12. I2C Pull-Ups

| Ref | Default | Function | Notes |
|---|---|---|---|
| R807/R808 | 10k | I2C-1 pull-ups (SCL/SDA) | Sized for standard mode (100 kHz). Reduce to 4.7k for fast mode (400 kHz). Lower values give sharper edges but increase static current draw. |
| R809/R810 | 10k | I2C-2 pull-ups (SCL/SDA) | See above. |

### 11.13. USB-C PD (U1103, HUSB238)

| Ref | Default | Function | Notes |
|---|---|---|---|
| R1127 | 10k | Voltage setting (VSET) | Sets the PD voltage request. 10k = 12 V. DS rev. 2, p. 8 |
| R1128 + R1129 | 2x 10k (20k) | Current setting (ISET) | Sets the PD current request. 20k = ~2.75 A. DS rev. 2, p. 9 |
| D1101 | Fitted | USB power LED | Can be removed (DNP) for power saving |
| R1107 | 16k | Power LED current limit | ~0.6 mA; was 10k up to v2r3 (too bright) |

### 11.14. Power Mux (U1102, TPS2121)

Automatic switchover with priority (VREF mode, CP2 to GND via JP1101; DS rev. F, §9.5, Table 9-3, p. 18): USB (IN1) has priority above ~4.39 V rising and is released below ~4.30 V falling; below that, the higher valid input powers VIN.

| Ref | Default | Function | Notes |
|---|---|---|---|
| R1111 / R1112 | 16k / 5k1 | PR1 divider (USB priority threshold) | ~4.39 V rising / ~4.30 V falling against VREF (DS rev. F, p. 8) |
| R1115 / R1116 | 66k5 / 5k1 | OV1 divider (USB) | OVP ~14.9 V. A 100k top resistor gives ~21.8 V |
| R1117 / R1118 | 66k5 / 5k1 | OV2 divider (VPV) | OVP ~14.9 V. A 100k top resistor gives ~21.8 V |
| R1102 + R1130 | 10k + 16k (26k) | Current limit (ILM) | ~3.9 A typ (~3.4–4.5 A), DS rev. F, §9.3.2, Eq. 2, p. 13. Above a full 3 A PD contract and within the 4.5 A recommended continuous input current (p. 6); fast trip at 2.4× (p. 14) |
| R1101 | 10k | ST pull-up | ST to PA10 (VIN_STAT): high = USB, low = VPV |
| JP1101 | Closed | USB priority override (USB-BYP) | Solder jumper, ties CP2 to GND. Closed = USB priority as above. See below for opening it |
| C1103 / C1108 | 0.1 µF / 10 µF | VPV input caps | |

**USB priority override (JP1101, USB-BYP).** Closed by default, so CP2 sits at GND and the TPS2121 ignores it (DS p. 18). Opening JP1101 frees CP2 (pad 1 of the jumper) for an external signal. At or above VREF (typ. 1.06 V, p. 8) the comparator is enabled and CP2 is compared with PR1 (p. 5, p. 18): with CP2 at 3.3 V and PR1 at or below it (VUSB up to ~13.6 V through R1111/R1112, so 5 V and 12 V USB), VPV (IN2) takes priority whenever it is valid, which lets you test solar input with USB plugged in. Do not leave CP2 floating: the datasheet gives no internal pull and no behavior for an open pin ("connect to GND if not required", p. 5). The EPS firmware does not drive CP2.

### 11.15. Battery Bypass (JP401)

| Ref | Default | Function | Notes |
|---|---|---|---|
| JP401 | Open | Battery bypass | Close to connect VIN (solar or USB-C) directly to VBAT, to run the board without the charger module fitted. At 12 V the UVLO is satisfied and SW101 has no effect; at 5 V SW101 must be ON. To run without a battery pack but with the charger module, leave JP401 open (see 13). Located next to the charger module socket. It stays a solder jumper because it carries the full system current. **Never close it with 12 V connected while a pack or the charger module is fitted**: 12 V goes straight onto the pack, and onto the BAT pin of the BQ25306 (9 V recommended, 11 V absolute maximum; SLUSDC7A p. 7). |

### 11.16. User LED

| Ref | Default | Function | Notes |
|---|---|---|---|
| D801 | Fitted | User LED on PA15 (active high) | Can be removed (DNP) for power saving |
| R802 | 10k | User LED current limit | |

### 11.17. Debug and Mechanical

| Ref | Default | Function | Notes |
|---|---|---|---|
| SW801 | Fitted | Reset button | Horizontal side-actuated, accessible on the Yp side when integrated. Can be DNP to reduce plastic parts on the board. |
| J801 | Fitted | SWD header | Samtec FTSH-105-01-F-D-RA-K (2x5, 1.27 mm, right angle). The footprint also takes a Tag-Connect TC2050-IDC-NL cable. |
| J803 | Not fitted | UART debug header | 1x4, 2.54 mm pitch footprint, vertical (see 5.) |
| JP801 | Open | BOOT0 | Close to pull BOOT0 high (system bootloader) |

## 12. Test Points, Indicators & Buttons

### 12.1. Test Points

Each side panel connector pad has a PTH integrated in the footprints for testing and experimentation (J1201–J1204, see 5.1).

| Ref | Side | Net | Function |
|---|---|---|---|
| TP101 | Back | VBAT | Battery voltage (load switch output) |
| TP102 | Back | VPV | Solar panel voltage |
| TP103 | Back | VIN | Power mux output (charger input) |
| TP104 | Back | +3V3 | 3.3 V rail (3V3_BKP) |
| TP105 | Front | VBUS | USB-C VBUS at the connector (before Q1104) |
| TP106 | Back | GND | System ground |
| TP107 | Back | SAFE_MODE | Safe mode signal |
| TP108 | Back | SYNC_PULSE | Sync pulse signal |
| TP109 | Back | HDRM_EN | Hold-down and release mechanism enable |
| TP110 | Back | RF_EN | RF enable |
| TP111 | Back | A_3V3_BKP_EN | 3V3_BKP enable signal |
| TP112 | Back | A_EPS_OK | EPS OK signal |
| TP113 | Back | A_PAYLOAD_EN | Payload enable |

The JP803 pads double as a test point for the watchdog reset output (see 9.1).

### 12.2. Indicators

- **D1101**: USB power LED (lit when USB power reaches the power mux)
- **D801**: User LED on PA15 (active high)

### 12.3. Buttons and Switches

- **SW801**: Reset button (CK KMS223GP LFG), front, silkscreen "RESET MCU". Horizontal side-actuated SMD part on the Yp edge, accessible even with the board integrated in the stack. Can be DNP – see 11.17.
- **SW101**: UVLO bypass (YE DSHP01TSGET, 1-position DIP switch), front, silkscreen "UVLO BYPASS", default OFF, ON in Dev Kits as shipped; set it to OFF when cells are fitted – see 11.4.

### 12.4. Jumpers

Silkscreen is the label printed next to the jumper. A "BYP" or "BYPASS" label names the function, not the state: closing JP401 activates its bypass, while opening JP803 or JP1101 does.

| Ref | Side | Silkscreen | Closed | Open | Default |
|---|---|---|---|---|---|
| JP101 | Front | RBF | Pulls RBF to GND: the LDO stays off and the EPS cannot start (inhibit active) | RBF released: the LDO enables once the UVLO allows (see 7.3) | Closed (jumper fitted) |
| JP102 | Front | DSW, DEPLOY | Pulls DSW_1 to GND: the load switch stays off, the pack is disconnected (inhibit active) | Same as released deployment switches: the load switch connects the pack | Closed (jumper fitted) |
| JP103 | – | – | – | – | Not on the board (DSW_1 and DSW_2 are merged) |
| JP401 | Front | BAT BYPASS | Connects VIN straight to VBAT, to run without the charger module; never with 12 V and a pack or the charger module fitted (see 11.15) | Normal path through the charger module | Open |
| JP801 | Front | BOOT | BOOT0 high: the STM32 starts the system bootloader after reset | BOOT0 low (R803): normal boot from flash | Open |
| JP802 | Back | WATCHDOG WINDOW, LONG / SHORT | Three pads. Pads 1 + 2 (LONG end) bridged put WDR on 3V3: long window (lower boundary t_window / 64.5). Cut that bridge and bridge pads 2 + 3 (SHORT end) for WDR on GND: short window (t_window / 25.8). See 9.3 | – | Pads 1 + 2 bridged (long window) |
| JP803 | Front | WD BYP | Watchdog output connected to NRST: a missed WDI pulse resets the MCU (see 9.1) | Watchdog bypassed: it cannot reset the MCU | Open |
| JP901 | Back | CAN1 TERM | Switches CAN-1 split termination in (2x 60R4 + 4.7 nF); bridge all three pads | No termination | Open |
| JP1001 | Back | CAN2 TERM | Same for CAN-2 | No termination | Open |
| JP1101 | Front | VUSB BYPASS | CP2 on GND: the power mux gives USB priority (see 11.14) | CP2 free for an external signal that can give VPV priority; never leave it floating | Closed |

The schematic values are the short forms of these labels (BAT-BYP, WD-WINDOW, WD-BYP, CAN-TERM, USB-BYP). Front is the component side with the MCU (Zp), back is the battery side (Zm).

## 13. Power Sources

- **Charging**: only from 12 V USB-C PD (or solar via VPV). Plain 5 V USB powers the MCU via the LDO (for flashing) only with JP401 closed and SW101 ON, with no pack fitted.
- **Operation**: the system runs fully from the 2S2P pack or 12 V PD.
- **Without a pack**: 12 V USB-C with the charger module fitted, JP401 open and SW101 ON; with SW101 OFF the board does not start. VBAT is not steady in this mode, and it is not yet verified with the buck module fitted (see 15).
- **JP102 without a pack**: leave JP102 fitted. With 12 V on VBAT and JP102 out, the enable pin of the load switch sits at about 5.0–5.7 V, which can exceed its recommended 5.5 V (TPS1HB08 DS rev. E, p. 6, p. 9; calculated, not measured).
- **Without the charger module**: 12 V USB-C with JP401 closed and no pack fitted (see 11.15).
- **5 V on VBAT** (flashing via JP401): the buck module is below its minimum input for the 5 V rail (6.5 V at 1 MHz) – leave it disabled.

## 14. Known Limitations & Design Decisions

- **Only 2S packs with the current modules**: see 11.5.
- **Buck module revision**: buck modules up to v2r2 have EN1/EN2 swapped (A_VREG_1_EN / PC0 switches 3.3 V, A_VREG_2_EN / PC3 switches 5 V) and a PGOOD divider that gives no valid logic low and puts 5 V via 90k on PC1/PC2. Use buck module v2r3 or later with this board.
- **Charging with the deployment switches pressed**: the charger feeds the load switch output side (VBAT). With the deployment switches pressed, charge current only flows through the TPS1HB08 body diode. Charge with the switches released. Moving the charger to the cell side is evaluated for v3r1 ([#60](https://codeberg.org/buildacubesat-project/bac-hardware/issues/60)); it would also close the early-boot path described in 7.4.
- **3V3 off does not mean VBAT off**: RBF and the UVLO only gate the EPS LDO. The load switch (deployment switches) stays on, so VBAT stays on the regulator module input and on bacBus VBAT.
- **3V3_BKP is the EPS's own 3V3**: a short or overload on bacBus 3V3_BKP or the panel 3V3 pins pulls down the EPS MCU rail too (LDO current limit and thermal shutdown). A switched panel 3V3 is on the v3r1 list ([#108](https://codeberg.org/buildacubesat-project/bac-hardware/issues/108)).
- **LDO thermal budget** (U301, LDO40L, DFN6, RthJA 42 °C/W, TJ max 125 °C; DS12711 Table 3, p. 5; Table 4, p. 6): I_max = (125 °C − Ta) / (42 °C/W × (VIN − 3.3 V)). 2S at 8.4 V: 303 mA at 60 °C, 187 mA at 85 °C. 12 V PD via JP401 (only without the charger module and pack, see 11.15): 274 mA at 25 °C, 178 mA at 60 °C. 4S at 16.8 V: 115 mA at 60 °C, 70 mA at 85 °C. The EPS itself draws ~45 mA typ, ~100 mA peak; the rest is the 3V3_BKP budget for bacBus and panels, and 4S leaves almost nothing. RthJA is a JEDEC still-air figure; in vacuum it is worse – confirm with a thermal test.
- **EPS reset drops the bacBus control lines** (SAFE_MODE, A_EPS_OK, A_PAYLOAD_EN, A_3V3_BKP_EN, RF_EN, HDRM_EN) until the firmware restores them. A released RF_EN or HDRM_EN is held by the latch on the enabled node (see 7.4).
- **USB VBUS sensing**: PA9 (USB_OTG_FS_VBUS) is not connected; R804/C817 are not on the board. USB VBUS sensing is disabled in firmware, and the device always presents as connected while powered. ADC-based VBUS sensing is planned for v3 ([#106](https://codeberg.org/buildacubesat-project/bac-hardware/issues/106)).
- **USB ESD protection**: D+/D– and CC are protected by ESD752 parts rated for 24 V working voltage; there is no protection rated for 3.3 V / 5 V lines. Low-voltage protection is on the v3r1 list ([#109](https://codeberg.org/buildacubesat-project/bac-hardware/issues/109)).
- **Single charger and regulator module**: Only one position each for charger and voltage regulator modules. No hot-redundancy for power conversion.
- **Limited side panel connectivity**: The magnetorquer (1, 14) and I2C (5, 6) pins are not connected on any side (see 5.1), but THT test points are supplied in the side panel pad footprints for experimentation (J1201–J1204).
- **No cell balancing**: The modular nature does not accommodate for cell balancing cleanly. In future versions which will be intended for qualification and flight, cell balancing will be implemented.
- **No component-level redundancy** (except CAN): The load switch, LDO, UVLO, and MCU are all single points of failure. The two CAN transceivers (TCAN334) are the only redundant on-board components.
- **bacBus B is pass-through only**: The Yp side carries power and signals through but is not actively managed by the EPS MCU. No CAN transceiver or sensing on this side.
- **DSW_1 and DSW_2 merge at the load switch**: Both deployment switch lines connect to the same load switch enable input. This may change in future revisions. See 7.1.
- **Only one VPV line**: Solar input is merged into one line (VPV). Four pins are reserved for power input at the charger module, with the idea of having a separate line for each side in the future for per-side MPPT.
- **PA4 reserved**: PA4 on the MCU is reserved for LDO_MUX_STAT in v3 ([#107](https://codeberg.org/buildacubesat-project/bac-hardware/issues/107)) and is currently unconnected. See 8.
- **INA219 shunts fixed at 20 mΩ**: The four-terminal shunts on the charger and regulator module pads (R401, R601, R602) are not meant for easy swapping. Changing them requires recalibrating the INA219 full-scale range in firmware.
- **USB-C limited to USB 2.0 FS**: No high-speed data lines are routed. The USB-C connector is used for power delivery and basic USB 2.0 FS communication only.
- **Battery bypass jumper (JP401)**: see 11.15. The UVLO threshold and load switch behavior may not be appropriate for all input voltages in this configuration. Use with caution.
- **Not flight-qualified**: This board is designed for development and suborbital test environments.

## 15. Open Verification

Not yet verified on v2r4 hardware. Checks that need the EPS firmware name the bac-software issue that tracks them. The list as a whole is tracked in [#110](https://codeberg.org/buildacubesat-project/bac-hardware/issues/110).

- Watchdog: JP803 closed, pulses stopped (`wdt_park`) → reset after 6.3–11.6 s; pulsing at 2.5 s → no resets over 10 min
- Watchdog with the EPS firmware, JP803 closed: a REBOOT telecommand → one clean reset, no second one; nothing acknowledging on CAN1 at boot (SBC not up yet, no other node) → no reset loop; the longest stall of the rail-health loop measured ([bac-software#179](https://codeberg.org/buildacubesat-project/bac-software/issues/179))
- RTC without cell: VBAT ≈ 2.7–3.0 V with 3V3 present, RTC runs and survives an MCU reset
- RTC with MS621T: charge from empty (charge current, settling voltage); hold-up with power removed; the time survives a power cycle, `eps_status` bit 3 set ([bac-software#205](https://codeberg.org/buildacubesat-project/bac-software/issues/205))
- LSE start-up (LSERDY), including cold: at room temperature `eps_status` bits 1–2 read 1; with Y802 shorted the EPS boots on the LSI with FDIR 0x12/0x0002, bits 1–2 read 2, and with JP803 closed without a reset loop ([bac-software#205](https://codeberg.org/buildacubesat-project/bac-software/issues/205))
- Charging with the deployment switches held: current into the cells
- TPS2121 switchover with USB 5 V and 12 V PD vs. VPV: ST/PA10 and the switchover point (~4.39 V / ~4.30 V); VIN_STAT follows the input in housekeeping, `eps_status` bit 0 ([bac-software#202](https://codeberg.org/buildacubesat-project/bac-software/issues/202))
- USB-C: the CDC console enumerates at 5 V and at 12 V PD with VBUS sensing off, PA9 not connected ([bac-software#202](https://codeberg.org/buildacubesat-project/bac-software/issues/202))
- LDO temperature at maximum VIN and full 3V3_BKP load (bench, then TVAC if available)
- UVLO bypass: 5 V USB, no pack, JP401 closed – the LDO starts with SW101 ON (after ~2.9 s) and stays off with OFF
- Without a pack, buck module fitted (charger module, 12 V USB-C, JP401 open, SW101 ON): 5 V and 3.3 V rails on the scope with the CM5 under load. Without the buck module VBAT averaged 8 V but dipped to 4.4 V at about 18 Hz, below the 6.5 V the buck module needs for the 5 V rail
- UVLO thresholds: ramp VBAT down and up – off at ~7.06 V, on at ~7.77 V
- Buck PGOOD with a v2r3 module: PC1/PC2 low with the channel disabled, high after enable, low on an output fault; module removed → FDIR 0x10/0x0004 ([bac-software#204](https://codeberg.org/buildacubesat-project/bac-software/issues/204))
- Buck v2r3 EN mapping: PC0 switches 5 V, PC3 switches 3.3 V
- BAT_VSNS: ADS1115 reading against a DMM at several pack voltages ([bac-software#203](https://codeberg.org/buildacubesat-project/bac-software/issues/203))
- LSW_VSNS: load-switch current against a meter ([bac-software#203](https://codeberg.org/buildacubesat-project/bac-software/issues/203))
- BOR: level 3 set with STM32CubeProgrammer → boot log `BOR level 3`, `eps_status` bits 4–5 read 3 ([bac-software#180](https://codeberg.org/buildacubesat-project/bac-software/issues/180))
- HDRM_EN (PB1): rises after `CONFIG_ROCI_HDRM_INHIBIT_S`, `hdrm_inhibit_left_s` counts down, `SET_HDRM_EN` 0 forces it low ([bac-software#192](https://codeberg.org/buildacubesat-project/bac-software/issues/192))
- CAN: the boot log shows no "broadcast filter failed" on either bus ([bac-software#220](https://codeberg.org/buildacubesat-project/bac-software/issues/220))
- RF_EN (timed inhibit): rises after 45 minutes of EPS uptime, see 7.4
- SW101: the YE DSHP01TSGET fits the Copal CHS-01B footprint
- J201–J204: the Mill-Max 0337 solder receptacles fit the holes tuned for the 0630 press-fit part
- SWD and the DFU boot pins are reachable with the board in the stack

## 16. Revision History

| Version | Date | Summary |
|---|---|---|
| v2r4 | 2026-11-06 | ADS1115 (U202) with two single-ended channels and RC filters after the series resistors, BAT divider 100k / 5k1 for 2S and 4S (#41). TPS2121 in VREF priority mode (R1111 16k, CP2 to GND via solder jumper JP1101 USB-BYP, which can be opened to override the priority; ST pull-up R1101) and UVLO divider 100k / 10k + 1k with UVLO bypass DIP switch SW101 (#48). Watchdog timeout 8.8 s (C818 22n C0G), WD-BYP jumper JP803, JP802 center pad = WDR, long window by default (#49). BAS116 RTC diode, R805 10k (#50). LSE crystal Epson X1A0001410006 with 4p7 load caps. PGOOD pull-ups for the regulator module (R818/R819). TPS2121 current limit 26k (R1102 + R1130, ~3.9 A). CAN split termination 2x 60R4 + 4n7, TXD pull-ups fitted. PA9 VBUS sensing removed. TP105 on VBUS. R1107 16k (USB LED). J1204 magnetorquer pins aligned with the other sides. Mill-Max 0337 battery receptacles. Reset button SW801 rewired (#53). B.Cu fiducials added, BT801 rotated 180°. SWD header fitted, UART footprint 1x4 2.54 mm (not fitted). Charger module pads 25/26 reserved (not connected). Thin schematic with the BOM from the parts catalogs. |
| v2r3.1 | 2026-07-15 | Bench rework of v2r3 sample boards: U202 ADS1113 → ADS1115 (#41), power mux to VREF priority mode (R1111 16.5kΩ, R1113 DNP) and UVLO bypassed (R304 DNP) for 5V USB operation (#48), U802 removed (#49), D802 jumpered and R805 removed (#50), BT801 removed (#53). Reworked boards are development-only. |
| v2r3 | 2026-05-20 | Replaced AP33771C USB-C PD sink controller (U1101) with Hynetek HUSB238 (U1103) due to AP33771C sourcing issues. VBUS power path changed from back-to-back NMOS (Q1101, Q1102) to single PMOS (Q1104, AONR21307). Default PD current request changed from 2.5 A to 2.75 A. TPS2121 output current limit raised from 3.2 A to ~4.2 A (R1130 24k3, DS rev. F Eq. 2; the v2r3 release notes said 3.7 A). Battery contact receptacle footprints updated to accept both press-fit (Mill-Max 0630) and solderable (Mill-Max 8874, 1.5 mm hole) variants. |
| v2r2 | 2026-05-04 | New edge cuts and minor fixes versus the never-released v2r1 |
| v2r1 | Unreleased | Complete redesign. Added STM32F405 MCU, USB-C PD, CAN FD, power muxing, load switch current and temp sensing, UVLO, external watchdog, and I2C current and temp sensing for LDO, charger and regulator. Reduced to one charger and one regulator module position for Dev Kit 1 release. Side panel connectors changed to pogo pin pads (14 pins). bacBus pinout v4. CERN OHL-S 2.0 license. |
| v1r1 minimal | 2025-04-03 | Simplified variant of v1r1. Reduced to two charger and two regulator module positions with no telemetry. Easier to assemble. No MCU. CC BY-SA 4.0 license. |
| v1r1 | 2024-10-06 | Initial EPS main board. No MCU. Passive power routing with two charger and two regulator module positions. Redundant side panel and bacBus connections. All telemetry routed to bacBus. |

## 17. Notes

Designed for development and suborbital test environments. Not flight-qualified.

The changes collected for v3r1 are tracked in [#134](https://codeberg.org/buildacubesat-project/bac-hardware/issues/134).

## 18. License

[CERN OHL-S 2.0](../../LICENSE)

## 19. Contributing

Contributions are welcome – see [CONTRIBUTING.md](../../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## 20. Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
