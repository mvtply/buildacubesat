# Build a CubeSat MicroMod Processor STM32F405 v1

**Subsystem**: MCU (small nodes)<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/micromod-f405-v1r1](https://bac.page/micromod-f405-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-12-03
- **Release**: [mcu-micromod-processor-stm32f405-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-processor-stm32f405-v1r1)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-processor-stm32f405-v1r1/bac-mcu-micromod-processor-stm32f405-v1r1-render.webp)

## Table of Contents

1. [Overview](#1-overview)
2. [Block Diagram](#2-block-diagram)
3. [Specifications](#3-specifications)
4. [Key Components](#4-key-components)
5. [Connectors and Interfaces](#5-connectors-and-interfaces)
6. [On-Board Functions](#6-on-board-functions)
7. [MCU Pinout](#7-mcu-pinout)
8. [MCU Watchdog Behavior](#8-mcu-watchdog-behavior)
    - 8.1 [Default Configuration](#81-default-configuration)
    - 8.2 [Optional Configuration](#82-optional-configuration)
9. [Configurable Components](#9-configurable-components)
10. [Indicators & Jumpers](#10-indicators--jumpers)
    - 10.1 [Indicators](#101-indicators)
    - 10.2 [Jumpers](#102-jumpers)
11. [Known Limitations & Design Decisions](#11-known-limitations--design-decisions)
12. [Revision History](#12-revision-history)
13. [Notes](#13-notes)
14. [License](#14-license)
15. [Contributing](#15-contributing)
16. [Supporting This Project](#16-supporting-this-project)

## 1. Overview

The MicroMod Processor STM32F405 is the small-node processor board for the [MCU MicroMod Carrier Board Single](../micromod-carrier-board-single/). It is an M.2 2222 Key E card with an STM32F405 and runs the BAC small-node firmware (Zephyr) from [bac-software](https://codeberg.org/buildacubesat-project/bac-software).

The board is a BAC design: the STM32F405 circuit comes from the EPS main board v2, the parts from the BAC component catalogs. Its pins sit where SparkFun's MicroMod STM32 processor board has them, but it connects only the signals the BAC MCU MicroMod Carrier uses – it is designed for that carrier, not for MicroMod carriers in general. Compared with SparkFun's board, it adds an external window watchdog, feeds VBAT from the carrier's RTC backup supply and runs the HSE at 20 MHz like the EPS. It has no external flash.

The MicroMod interface (card outline and pin assignment) is SparkFun's MicroMod standard; thanks to SparkFun Electronics for publishing it. This board is not made or endorsed by SparkFun.

## 2. Block Diagram

```mermaid
flowchart LR
    EDGE[M.2 Key E card edge] -- 3V3 --> MCU[STM32F405RGT7]
    EDGE -- USB, USB host, SWD --> MCU
    EDGE -- I2C x2, SPI, UART, CAN, GPIO --> MCU
    EDGE -- RESET# --> MCU
    EDGE -- BOOT# --> Q1[Q1 BOOT0 inverter] --> MCU
    EDGE -- RTC_3V --> OR[D1/D2 VBAT OR] --> MCU
    HSE[20 MHz crystal] --> MCU
    LSE[32.768 kHz crystal] --> MCU
    MCU -- WDI --> WDT[TPS3813K33 watchdog]
    WDT -- RESET, JP1 --> MCU
    MCU --> LED[Status LED]
```

## 3. Specifications

- **Dimensions**: 22 mm × 22 mm (M.2 2222 card)
- **Thickness**: 0.8 mm
- **Layer Count**: 4
- **Copper Weight**: 1 oz outer, 1 oz inner
- **Stackup**: PCBWay standard 4-layer at 0.8 mm (layer structure as [PCBWay-4L-O1oz-I1oz](../../resources/pcbway-stackups/PCBWay-4L-O1oz-I1oz-stackup.pdf), thickness to be confirmed with PCBWay).
    1. F.Cu – Signal, GND fill
    2. In1.Cu – GND, signal
    3. In2.Cu – +3V3 plane, signal
    4. B.Cu – Signal, GND fill
- **Impedance Targets**: Not controlled (USB full speed only)
- **Card Edge**: M.2 Key E, 67 contacts at 0.5 mm, gold fingers with a 20° bevel
- **Components**: both sides – MCU, crystals, USB resistors and LED on top; decoupling, watchdog, boot and VBAT circuits on the bottom
- **Mounting**: In the MicroMod processor socket (J101) of the MCU MicroMod Carrier Board Single
- **ECAD**: Schematic and layout created in KiCad 10.0.

## 4. Key Components

| Designator | Part | Function | Grade | Upgrade Path |
|---|---|---|---|---|
| U1 | STM32F405RGT7 | MCU, Cortex-M4, 168 MHz, 1 MB flash, 192 KB RAM, LQFP64 | Industrial (−40 to 105 °C) | – |
| U2 | TPS3813K33DBVR | Window watchdog supervisor, 3.3 V | Industrial | TPS3813K33QDBVRQ1 (automotive), TPS3813K33MDBVREP (enhanced product) |
| Y1 | ECS-200-9-33B-CTP-TR | 20 MHz crystal, 9 pF | Industrial | – |
| Y2 | Epson X1A0001410006 | 32.768 kHz crystal, 6 pF | Commercial | – |
| Q1 | AO3401A | P-FET, BOOT0 inverter | Commercial | – |
| D1, D2 | BAS116LT1G | VBAT OR diodes | Industrial | – |
| D3 | Würth 150060VS55040 | Status LED, green | Commercial | Vishay TLMG1100-GS15 (AEC-Q102) |

## 5. Connectors and Interfaces

- **J1 card edge**: M.2 2222 Key E, MicroMod processor pinout. Only the pads the BAC MCU MicroMod Carrier uses are connected (section 7).
- **Communication**: two I2C buses (I2C2 on MicroMod I2C, I2C1 on MicroMod I2C1), SPI1, USART1, CAN1, USB OTG_FS (device) and OTG_HS with its internal full-speed PHY (host, to the function board)
- **Debug**: SWD on the card edge (pads 21/23), on the carrier's J102

## 6. On-Board Functions

- **Clocks**: HSE 20 MHz (Y1, C5/C6 10 pF), LSE 32.768 kHz (Y2, C7/C8 4.7 pF) – the same as the EPS main board v2
- **Boot**: MicroMod BOOT# low turns on Q1 and pulls BOOT0 high, so the STM32 starts its system bootloader (USB DFU on the carrier's USB-C, or USART1). R3 100k pulls BOOT# high, R4 100k pulls BOOT0 low.
- **VBAT**: 3V3 and the carrier's RTC_3V (pad 72) ORed through D1/D2 – the MCU's backup domain runs from the carrier's backup cell when the carrier's JP101 is closed
- **Watchdog**: TPS3813K33 window watchdog on PB2 (section 8)
- **USB**: OTG_FS on PA11/PA12 with 22 Ω series resistors R1/R2

## 7. MCU Pinout

MCU: STM32F405RGT7 (LQFP64). The function column names the MicroMod pad and what the BAC MCU MicroMod Carrier connects to it.

| Pin | STM32F405 | Net | Dir | Peripheral | Function | Notes |
|---|---|---|---|---|---|---|
| 1 | VBAT | VBAT | – | Supply | – | 3V3 and RTC_3V (pad 72) ORed through D1/D2 |
| 2 | PC13 | G5 | O | GPIO | MicroMod G5/BUS5 (73) – CAN_MUX select | weak output (3 mA, 2 MHz) |
| 3 | PC14 | 32KHZ_IN | – | RCC LSE | – | – |
| 4 | PC15 | 32KHZ_OUT | – | RCC LSE | – | – |
| 5 | PH0 | 20MHZ_IN | – | RCC HSE | – | – |
| 6 | PH1 | 20MHZ_OUT | – | RCC HSE | – | – |
| 7 | NRST | RESET# | IO | SYS | MicroMod RESET# (6) – SW101, J102, function board DFU_RST | pull-up internal, 0.1u; watchdog via WD-BYP jumper |
| 8 | PC0 | D0 | I | GPIO | MicroMod D0 (10) – function board F0/INT | – |
| 9 | PC1 | D1 | O | GPIO | MicroMod D1/CAM_TRIG (18) – function board PWR_EN | – |
| 10 | PC2 | G6 | O | GPIO | MicroMod G6/BUS6 (71) – TCAN334 A standby | – |
| 11 | PC3 | – | – | – | not connected | MicroMod SPI_CS1#/SDIO_DATA3 (70) unused on the carrier |
| 12 | VSSA | GND | – | Supply | – | – |
| 13 | VDDA | +3V3 | – | Supply | – | 0.1u + 1u |
| 14 | PA0 | G2 | IO | GPIO | MicroMod G2/BUS2 (44) – function board F5 | – |
| 15 | PA1 | BATT_VIN_3 | O | ADC123_IN1 | MicroMod BATT_VIN/3 (49) – TCAN334 B standby | – |
| 16 | PA2 | – | – | – | not connected | MicroMod TX2 (22) unused on the carrier |
| 17 | PA3 | – | – | – | not connected | MicroMod RX2 (20) unused on the carrier |
| 18 | VSS | GND | – | Supply | – | – |
| 19 | VDD | +3V3 | – | Supply | – | 0.1u per pin |
| 20 | PA4 | AUD_LRCLK | I | I2S3_WS / GPIO | MicroMod AUD_LRCLK (52) – MCP2518FD INT | – |
| 21 | PA5 | SPI_SCK | O | SPI1_SCK | MicroMod SPI_SCK (57) – SPI_1: MCP2518FD, FRAM, function board | – |
| 22 | PA6 | SPI_POCI | I | SPI1_MISO | MicroMod SPI_SDI (61) – SPI_1: MCP2518FD, FRAM, function board | – |
| 23 | PA7 | SPI_PICO | O | SPI1_MOSI | MicroMod SPI_SDO (59) – SPI_1: MCP2518FD, FRAM, function board | – |
| 24 | PC4 | SPI_CS# | O | GPIO | MicroMod SPI_CS# (55) – function board CS | – |
| 25 | PC5 | A0 | I | ADC12_IN15 | MicroMod A0 (34) – function board A0 | – |
| 26 | PB0 | A1 | O | ADC12_IN8 | MicroMod A1 (38) – TCAL9538 RESET | – |
| 27 | PB1 | I2C_INT# | I | GPIO | MicroMod I2C_INT# (16) – shared interrupt: RTC, expander, function board | – |
| 28 | PB2 | WDI | O | GPIO (BOOT1) | watchdog WDI | watchdog input, 100k pull-down keeps BOOT1 low |
| 29 | PB10 | I2C_SCL | IO | I2C2_SCL | MicroMod I2C_SCL (14) – I2C_1 to the function board | – |
| 30 | PB11 | I2C_SDA | IO | I2C2_SDA | MicroMod I2C_SDA (12) – I2C_1 to the function board | – |
| 31 | VCAP_1 | VCAP_1 | – | Supply | – | 2u2 |
| 32 | VDD | +3V3 | – | Supply | – | 0.1u per pin |
| 33 | PB12 | – | – | – | not connected | MicroMod G11 (8) unused on the carrier |
| 34 | PB13 | G10 | O | GPIO (OTG_HS_VBUS) | MicroMod G10/ADC_D+/CAM_VSYNC (63) – FRAM CS | – |
| 35 | PB14 | USBHOST_DN | IO | OTG_HS_DM | MicroMod USBHOST_D- (37) – function board USB host | – |
| 36 | PB15 | USBHOST_DP | IO | OTG_HS_DP | MicroMod USBHOST_D+ (35) – function board USB host | – |
| 37 | PC6 | PWM0 | O | TIM3_CH1 / TIM8_CH1 | MicroMod PWM0 (32) – function board F2/PWM | – |
| 38 | PC7 | PWM1 | I | TIM3_CH2 / TIM8_CH2 | MicroMod PWM1 (47) – SYNC_PULSE, 1 Hz from the bacBus | – |
| 39 | PC8 | G3 | IO | GPIO | MicroMod G3/BUS3 (46) – function board F6 | – |
| 40 | PC9 | G4 | IO | GPIO | MicroMod G4/BUS4 (48) – function board F7 | – |
| 41 | PA8 | G1 | IO | GPIO | MicroMod G1/BUS1 (42) – function board F4 | – |
| 42 | PA9 | TX1 | O | USART1_TX | MicroMod TX1 (17) – UART multiplexer | – |
| 43 | PA10 | RX1 | I | USART1_RX | MicroMod RX1 (19) – UART multiplexer | – |
| 44 | PA11 | USB_MCU_DN | IO | OTG_FS_DM | MicroMod USB_D- (5) – USB-C J501 | 22R series |
| 45 | PA12 | USB_MCU_DP | IO | OTG_FS_DP | MicroMod USB_D+ (3) – USB-C J501 | 22R series |
| 46 | PA13 | SWDIO | IO | SWDIO | MicroMod SWDIO (23) – J102 | – |
| 47 | VCAP_2 | VCAP_2 | – | Supply | – | 2u2 |
| 48 | VDD | +3V3 | – | Supply | – | 0.1u per pin |
| 49 | PA14 | SWCLK | I | SWCLK | MicroMod SWDCK (21) – J102 | – |
| 50 | PA15 | LED | O | GPIO | status LED | Status LED, active high |
| 51 | PC10 | – | – | – | not connected | MicroMod SPI_SCK1/SDIO_CLK (60) unused on the carrier |
| 52 | PC11 | – | – | – | not connected | MicroMod SPI_SDI1/SDIO_DATA0 (64) unused on the carrier |
| 53 | PC12 | – | – | – | not connected | MicroMod SPI_SDO1/SDIO_CMD (62) unused on the carrier |
| 54 | PD2 | G0 | IO | GPIO | MicroMod G0/BUS0 (40) – function board F3 | – |
| 55 | PB3 | AUD_BCLK | O | I2S3_CK / GPIO (SWO) | MicroMod AUD_BCLK (50) – MCP2518FD CS | – |
| 56 | PB4 | – | – | – | not connected | MicroMod AUD_OUT/CAM_MCLK (56) unused on the carrier |
| 57 | PB5 | – | – | – | not connected | MicroMod AUD_IN/CAM_PCLK (54) unused on the carrier |
| 58 | PB6 | I2C_SCL1 | IO | I2C1_SCL | MicroMod I2C_SCL1 (53) – I2C_2: RTC, LIS2MDL, INA3221, TCAL9538 | – |
| 59 | PB7 | I2C_SDA1 | IO | I2C1_SDA | MicroMod I2C_SDA1 (51) – I2C_2: RTC, LIS2MDL, INA3221, TCAL9538 | – |
| 60 | BOOT0 | BOOT0 | I | SYS | MicroMod BOOT# (11) through Q1 | 100k pull-down; driven high by P-FET when BOOT# low |
| 61 | PB8 | CAN_RX | I | CAN1_RX | MicroMod CAN_RX (41) – CAN 1 via SN74LVC157A | – |
| 62 | PB9 | CAN_TX | O | CAN1_TX | MicroMod CAN_TX (43) – CAN 1 via SN74LVC157A | – |
| 63 | VSS | GND | – | Supply | – | – |
| 64 | VDD | +3V3 | – | Supply | – | 0.1u per pin |

Card edge pads not connected: 3.3V_EN (4), USB_VIN (9), RTS1/CTS1 (13/15, USART1 CTS/RTS sit on the USB pins), AUD_MCLK (58), G7–G9 (69, 67, 65), SDIO_DATA1/2 (66, 68), and the pads the carrier leaves unrouted or on test points only: G11 (8), TX2/RX2 (22/20), AUD_IN/AUD_OUT (54/56), SPI_SCK1/SDO1/SDI1 (60/62/64), SPI_CS1# (70).

## 8. MCU Watchdog Behavior

U2, a TI TPS3813K33 window watchdog, watches the 3V3 supply and the WDI input on PB2. R5 100k pulls WDI low, which also keeps BOOT1 low during reset.

### 8.1 Default Configuration

JP1 (WD-BYP) is open: the watchdog runs, but its open-drain reset output does not reach NRST. Firmware can be developed and debugged without being reset.

### 8.2 Optional Configuration

Close JP1 once the firmware pulses WDI from its main health loop. C1 (22 nF C0G) sets a timeout of about 8.8 s; WDR is tied to VDD for the long window. A WDI pulse that comes too late, or before the lower window boundary, resets the MCU.

## 9. Configurable Components

### 9.1 Watchdog (U2, TPS3813K33)

| Ref | Default | Function | Notes |
|---|---|---|---|
| C1 | 22 nF C0G | Watchdog timeout | about 8.8 s (TI SLVS331J) |
| JP1 | Open | Watchdog reset to NRST | close for flight-like operation |

## 10. Indicators & Jumpers

### 10.1 Indicators

- **D3** (green): on – firmware drives PA15 high (heartbeat while nominal); off – unpowered, held in reset, or the firmware has stopped (Interface Design Guide §12)

### 10.2 Jumpers

| Ref | Function | Default |
|---|---|---|
| JP1 | Watchdog reset to NRST (WD-BYP) | Open |

## 11. Known Limitations & Design Decisions

- **Designed for the BAC MCU MicroMod Carrier**: only the pads that carrier uses are connected; other MicroMod carriers may need signals this board leaves open.
- **20 MHz HSE**: matches the EPS main board v2 so the firmware is shared. SparkFun's prebuilt Arduino and CircuitPython images assume 12 MHz and do not run unchanged; the Zephyr board needs its own definition (bac-software `micromod_stm32f405` uses 12 MHz).
- **0.8 mm 4-layer stackup**: PCBWay's 0.8 mm build of the 4-layer stackup is still to be confirmed.
- **Q1 AO3401A**: catalog row not yet verified (pinout, LCSC number).
- **Vias in pads**: C1, C16, Q1 and D2 have 0.2 mm vias in their pads, tented; this has worked on earlier BAC boards.
- **Not tested**: v1r1 is untested.

## 12. Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-03 | Initial release, CERN-OHL-S 2.0 |

## 13. Notes

- Firmware: PLL M = 10, N = 168, P = 2, Q = 7 for 168 MHz core and 48 MHz USB from the 20 MHz HSE. Set the brown-out reset to level 3 in the option bytes, as on the EPS.
- Not flight-qualified. Development hardware.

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
