# Build a CubeSat MicroMod Processor STM32U5A5 v1

**Subsystem**: MCU (medium nodes)<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/micromod-u5a5-v1r1](https://bac.page/micromod-u5a5-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-12-04
- **Release**: [mcu-micromod-processor-stm32u5a5-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/mcu-micromod-processor-stm32u5a5-v1r1)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/mcu-micromod-processor-stm32u5a5-v1r1/bac-mcu-micromod-processor-stm32u5a5-v1r1-render.webp)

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

The MicroMod Processor STM32U5A5 is the medium-node processor board for the [MCU MicroMod Carrier Board Single](../micromod-carrier-board-single/). It is an M.2 2222 Key E card with an STM32U5A5 and runs the BAC node firmware (Zephyr) from [bac-software](https://codeberg.org/buildacubesat-project/bac-software).

The board is a BAC design built on the [MicroMod Processor STM32F405](../micromod-processor-stm32f405/): the same card, placement and circuit blocks, with an STM32U5A5 in the same LQFP64 footprint and parts from the BAC component catalogs. Its pins sit where SparkFun's MicroMod STM32 processor board has them, except where the STM32U5 needs other pins, and it connects only the signals the BAC MCU MicroMod Carrier uses – it is designed for that carrier, not for MicroMod carriers in general. Compared with the STM32F405 board it has a Cortex-M33 with 4 MB flash and 2.5 MB SRAM, connects the UART flow control (RTS1/CTS1) the carrier provides, runs the HSE at 16 MHz and has no USB host port (no STM32U5 has a second USB controller).

The MicroMod interface (card outline and pin assignment) is SparkFun's MicroMod standard; thanks to SparkFun Electronics for publishing it. This board is not made or endorsed by SparkFun.

## 2. Block Diagram

```mermaid
flowchart LR
    EDGE[M.2 Key E card edge] -- 3V3 --> MCU[STM32U5A5RJT6]
    EDGE -- USB, SWD --> MCU
    EDGE -- I2C x2, SPI, UART with RTS/CTS, CAN, GPIO --> MCU
    EDGE -- RESET# --> MCU
    EDGE -- BOOT# --> Q1[Q1 BOOT0 inverter] --> MCU
    EDGE -- RTC_3V --> OR[D1/D2 VBAT OR] --> MCU
    HSE[16 MHz crystal] --> MCU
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
- **Impedance Targets**: Not controlled (USB runs at full speed on the carrier)
- **Card Edge**: M.2 Key E, 67 contacts at 0.5 mm, gold fingers with a 20° bevel
- **Components**: both sides – MCU, crystals and LED on top; decoupling, watchdog, boot and VBAT circuits on the bottom
- **Mounting**: In the MicroMod processor socket (J101) of the MCU MicroMod Carrier Board Single
- **ECAD**: Schematic and layout created in KiCad 10.0.

## 4. Key Components

| Designator | Part | Function | Grade | Upgrade Path |
|---|---|---|---|---|
| U1 | STM32U5A5RJT6 | MCU, Cortex-M33, 160 MHz, 4 MB flash, 2.5 MB SRAM, LQFP64 without SMPS | Industrial (−40 to 85 °C) | – |
| U2 | TPS3813K33DBVR | Window watchdog supervisor, 3.3 V | Industrial | TPS3813K33QDBVRQ1 (automotive), TPS3813K33MDBVREP (enhanced product) |
| Y1 | ECS-160-9-33B-CTP-TR | 16 MHz crystal, 9 pF | Industrial | – |
| Y2 | Epson X1A0001410006 | 32.768 kHz crystal, 6 pF | Commercial | – |
| Q1 | AO3401A | P-FET, BOOT0 inverter | Commercial | – |
| D1, D2 | BAS116LT1G | VBAT OR diodes | Industrial | – |
| D3 | Würth 150060VS55040 | Status LED, green | Commercial | Vishay TLMG1100-GS15 (AEC-Q102) |

The same PCB takes the other STM32U5 parts in LQFP64 without SMPS, which have the same pinout: STM32U575RG/RI, STM32U585RI and STM32U595RI/RJ. The U575 and U585 have OTG_FS instead of OTG_HS and need their own firmware board variant. The SMPS versions (suffix Q) do not fit: their pins 24 to 33 and 62 differ.

## 5. Connectors and Interfaces

- **J1 card edge**: M.2 2222 Key E, MicroMod processor pinout. Only the pads the BAC MCU MicroMod Carrier uses are connected (section 7).
- **Communication**: two I2C buses (I2C2 on MicroMod I2C, I2C1 on MicroMod I2C1), SPI1, USART1 with RTS/CTS, FDCAN1, USB OTG_HS with its embedded PHY (device)
- **Debug**: SWD on the card edge (pads 21/23), on the carrier's J102

## 6. On-Board Functions

- **Clocks**: HSE 16 MHz (Y1, C5/C6 10 pF), LSE 32.768 kHz (Y2, C7/C8 4.7 pF). The HSE also is the reference of the USB PHY.
- **Boot**: MicroMod BOOT# low turns on Q1 and pulls PH3-BOOT0 high, so the STM32 starts its system bootloader (USB DFU on the carrier's USB-C, or USART1). R3 100k pulls BOOT# high, R4 100k pulls BOOT0 low.
- **VBAT**: 3V3 and the carrier's RTC_3V (pad 72) ORed through D1/D2 – the MCU's backup domain runs from the carrier's backup cell when the carrier's JP101 is closed
- **Watchdog**: TPS3813K33 window watchdog on PB2 (section 8)
- **USB**: OTG_HS on PA11/PA12, straight to the card edge. The embedded PHY has its matching impedance built in, so there are no series resistors (ST AN4879).
- **Supply**: internal LDO with 4.7 µF on VCAP (C9); 0.1 µF per VDD pin plus 10 µF; VDDA 0.1 µF plus 1 µF; VDDUSB 0.1 µF (DS13543 Rev 3, Figure 23, p. 182)

## 7. MCU Pinout

MCU: STM32U5A5RJT6 (LQFP64 without SMPS), pin names from DS13543 Rev 3, Table 27 (p. 115). The function column names the MicroMod pad and what the BAC MCU MicroMod Carrier connects to it.

| Pin | STM32U5A5 | Net | Dir | Peripheral | Function | Notes |
|---|---|---|---|---|---|---|
| 1 | VBAT | VBAT | – | Supply | – | 3V3 and RTC_3V (pad 72) ORed through D1/D2; 1.65 to 3.6 V |
| 2 | PC13 | G5 | O | GPIO | MicroMod G5/BUS5 (73) – CAN_MUX select | PC13: low drive, fine for a logic input |
| 3 | PC14-OSC32_IN | 32KHZ_IN | – | RCC LSE | – | Y2 |
| 4 | PC15-OSC32_OUT | 32KHZ_OUT | – | RCC LSE | – | Y2 |
| 5 | PH0-OSC_IN | HSE_IN | – | RCC HSE | – | 16 MHz, Y1 |
| 6 | PH1-OSC_OUT | HSE_OUT | – | RCC HSE | – | 16 MHz, Y1 |
| 7 | NRST | RESET# | IO | SYS | MicroMod RESET# (6) – SW101, J102, function board DFU_RST | pull-up internal, 0.1u; watchdog via WD-BYP jumper |
| 8 | PC0 | D0 | I | GPIO (EXTI0) | MicroMod D0 (10) – function board F0/INT | – |
| 9 | PC1 | D1 | O | GPIO | MicroMod D1/CAM_TRIG (18) – function board PWR_EN | – |
| 10 | PC2 | G6 | O | GPIO | MicroMod G6/BUS6 (71) – TCAN334 A standby | – |
| 11 | PC3 | G2 | IO | GPIO (EXTI3, ADC1_IN4) | MicroMod G2/BUS2 (44) – function board F5 | SparkFun: PA0 (shares EXTI0 with D0) |
| 12 | VSSA | GND | – | Supply | – | – |
| 13 | VDDA | +3V3 | – | Supply | – | 0.1u + 1u |
| 14 | PA0 | – | – | – | not connected | spare; TIM2_CH1/TIM5_CH1 for a 32-bit SYNC capture |
| 15 | PA1 | BATT_VIN_3 | O | GPIO (ADC1_IN6) | MicroMod BATT_VIN/3 (49) – TCAN334 B standby | – |
| 16 | PA2 | – | – | – | not connected | spare; MicroMod TX2 (22) unused on the carrier |
| 17 | PA3 | – | – | – | not connected | spare; MicroMod RX2 (20) unused on the carrier |
| 18 | VSS | GND | – | Supply | – | – |
| 19 | VDD | +3V3 | – | Supply | – | 0.1u |
| 20 | PA4 | AUD_LRCLK | I | GPIO (EXTI4) | MicroMod AUD_LRCLK (52) – MCP2518FD INT | – |
| 21 | PA5 | SPI_SCK | O | SPI1_SCK | MicroMod SPI_SCK (57) – SPI_1: MCP2518FD, FRAM, function board | – |
| 22 | PA6 | SPI_POCI | I | SPI1_MISO | MicroMod SPI_SDI (61) – SPI_1: MCP2518FD, FRAM, function board | – |
| 23 | PA7 | SPI_PICO | O | SPI1_MOSI | MicroMod SPI_SDO (59) – SPI_1: MCP2518FD, FRAM, function board | – |
| 24 | PC4 | SPI_CS# | O | GPIO | MicroMod SPI_CS# (55) – function board CS | – |
| 25 | PC5 | A0 | I | ADC1_IN14 | MicroMod A0 (34) – function board A0 | – |
| 26 | PB0 | A1 | O | GPIO (ADC1_IN15) | MicroMod A1 (38) – TCAL9538 RESET | – |
| 27 | PB1 | I2C_INT# | I | GPIO (EXTI1) | MicroMod I2C_INT# (16) – shared interrupt: RTC, expander, function board | – |
| 28 | PB2 | WDI | O | GPIO | watchdog WDI | 100k pull-down; the STM32U5 has no BOOT1 pin |
| 29 | PB10 | I2C_SCL | IO | I2C2_SCL | MicroMod I2C_SCL (14) – I2C_1 to the function board | – |
| 30 | VCAP | VCAP | – | Supply | – | 4.7 µF (C9) |
| 31 | VSS | GND | – | Supply | – | – |
| 32 | VDD | +3V3 | – | Supply | – | 0.1u |
| 33 | PB12 | – | – | – | not connected | spare; MicroMod G11 (8) unused on the carrier |
| 34 | PB13 | G10 | O | GPIO | MicroMod G10/ADC_D+/CAM_VSYNC (63) – FRAM CS | – |
| 35 | PB14 | I2C_SDA | IO | I2C2_SDA | MicroMod I2C_SDA (12) – I2C_1 to the function board | SparkFun: PB11, which the STM32U5 LQFP64 does not have |
| 36 | PB15 | G1 | IO | GPIO (EXTI15) | MicroMod G1/BUS1 (42) – function board F4 | SparkFun: PA8 (shares EXTI8 with G3) |
| 37 | PC6 | PWM0 | O | TIM3_CH1 | MicroMod PWM0 (32) – function board F2/PWM | – |
| 38 | PC7 | PWM1 | I | TIM3_CH2 | MicroMod PWM1 (47) – SYNC_PULSE, 1 Hz from the bacBus | TIM3 is 16-bit; PA0 (TIM2/TIM5) is spare for a 32-bit capture |
| 39 | PC8 | G3 | IO | GPIO (EXTI8) | MicroMod G3/BUS3 (46) – function board F6 | – |
| 40 | PC9 | G4 | IO | GPIO (EXTI9) | MicroMod G4/BUS4 (48) – function board F7 | – |
| 41 | PA8 | – | – | – | not connected | spare (SparkFun G1) |
| 42 | PA9 | TX1 | O | USART1_TX | MicroMod TX1 (17) – UART multiplexer | – |
| 43 | PA10 | RX1 | I | USART1_RX | MicroMod RX1 (19) – UART multiplexer | – |
| 44 | PA11 | USB_DN | IO | OTG_HS_DM | MicroMod USB_D- (5) – USB-C J501 | no series resistor (AN4879) |
| 45 | PA12 | USB_DP | IO | OTG_HS_DP | MicroMod USB_D+ (3) – USB-C J501 | no series resistor (AN4879) |
| 46 | PA13 | SWDIO | IO | SWDIO | MicroMod SWDIO (23) – J102 | – |
| 47 | VSS | GND | – | Supply | – | – |
| 48 | VDDUSB | +3V3 | – | Supply | – | VDDUSB, 0.1u; 3.0 to 3.6 V with USB in use |
| 49 | PA14 | SWCLK | I | SWCLK | MicroMod SWDCK (21) – J102 | – |
| 50 | PA15 | LED | O | GPIO | status LED | Status LED, active high |
| 51 | PC10 | – | – | – | not connected | spare; MicroMod SPI_SCK1 (60) unused on the carrier |
| 52 | PC11 | – | – | – | not connected | spare; MicroMod SPI_SDI1 (64) unused on the carrier |
| 53 | PC12 | – | – | – | not connected | spare; MicroMod SPI_SDO1 (62) unused on the carrier |
| 54 | PD2 | G0 | IO | GPIO (EXTI2) | MicroMod G0/BUS0 (40) – function board F3 | – |
| 55 | PB3 | RTS1 | O | USART1_RTS | MicroMod RTS1 (13) – function board flow control | JTDO after reset until the firmware takes the pin |
| 56 | PB4 | CTS1 | I | USART1_CTS | MicroMod CTS1 (15) – function board flow control | NJTRST (pull-up) after reset until the firmware takes the pin |
| 57 | PB5 | AUD_BCLK | O | GPIO | MicroMod AUD_BCLK (50) – MCP2518FD CS | SparkFun: PB3, now RTS1 |
| 58 | PB6 | I2C_SCL1 | IO | I2C1_SCL | MicroMod I2C_SCL1 (53) – I2C_2: RTC, LIS2MDL, INA3221, TCAL9538 | – |
| 59 | PB7 | I2C_SDA1 | IO | I2C1_SDA | MicroMod I2C_SDA1 (51) – I2C_2: RTC, LIS2MDL, INA3221, TCAL9538 | – |
| 60 | PH3-BOOT0 | BOOT0 | I | SYS | MicroMod BOOT# (11) through Q1 | 100k pull-down; driven high by the P-FET when BOOT# is low |
| 61 | PB8 | CAN_RX | I | FDCAN1_RX | MicroMod CAN_RX (41) – CAN 1 via SN74LVC157A | – |
| 62 | PB9 | CAN_TX | O | FDCAN1_TX | MicroMod CAN_TX (43) – CAN 1 via SN74LVC157A | – |
| 63 | VSS | GND | – | Supply | – | – |
| 64 | VDD | +3V3 | – | Supply | – | 0.1u |

Four signals sit on other pins than on SparkFun's MicroMod STM32 board – I2C_SDA (PB14), G1 (PB15), G2 (PC3) and AUD_BCLK (PB5) – and RTS1/CTS1 (PB3/PB4) are added. With them, every line that can serve as an interrupt has its own EXTI line: 0 D0, 1 I2C_INT#, 2 G0, 3 G2, 4 AUD_LRCLK (MCP2518FD INT), 5 A0, 6 PWM0, 7 PWM1, 8 G3, 9 G4, 15 G1.

Card edge pads not connected: 3.3V_EN (4), USB_VIN (9), USBHOST_D+/D- (35/37, no second USB controller), AUD_MCLK (58), G7–G9 (69, 67, 65), SDIO_DATA1/2 (66, 68), and the pads the carrier leaves unrouted or on test points only: G11 (8), TX2/RX2 (22/20), AUD_IN/AUD_OUT (54/56), SPI_SCK1/SDO1/SDI1 (60/62/64), SPI_CS1# (70).

## 8. MCU Watchdog Behavior

U2, a TI TPS3813K33 window watchdog, watches the 3V3 supply and the WDI input on PB2. R5 100k pulls WDI low while the MCU is in reset.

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
- **No USB host port**: MicroMod USBHOST_D+/D- (pads 35/37) are open. The STM32F405 board serves them from its second USB controller; no STM32U5 has one.
- **16 MHz HSE**: the BAC HSE frequency from this board on; the EPS follows with v3r1. 16 MHz is one of the reference frequencies of the USB PHY, and MSI cannot clock that PHY, so the crystal is required for USB.
- **USB at full speed**: the PHY is high-speed capable, but the carrier routes USB for full speed. The firmware limits the controller to full speed.
- **Routing taken from the STM32F405 v1r1 board**: placement and all tracks whose net keeps its pads are the same; the nets that moved (I2C_SDA, G1, G2, AUD_BCLK, VCAP, USB) and the new RTS1/CTS1 are routed for this board, RTS1/CTS1 partly on the +3V3 layer.
- **0.8 mm 4-layer stackup**: PCBWay's 0.8 mm build of the 4-layer stackup is still to be confirmed.
- **Catalog rows not yet verified**: U1 STM32U5A5RJT6, Y1 ECS-160-9-33B-CTP-TR and Q1 AO3401A.
- **Vias in pads**: C1, C16, Q1 and D2 have 0.2 mm vias in their pads, tented, as on the STM32F405 board.
- **Not tested**: v1r1 is untested.

## 12. Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-04 | Initial release, CERN-OHL-S 2.0 |

## 13. Notes

- Firmware clock tree, as on ST's Nucleo-U5A5ZJ-Q (also 16 MHz): PLL1 M = 4, N = 80, R = 2 for 160 MHz, FDCAN1 on PLL1_Q; the USB PHY takes the HSE directly.
- LSE: the crystal (CL 6 pF, ESR 50 kΩ) needs about 0.42 µA/V. Set LSEDRV to medium-high (Gmcritmax 1.7 µA/V, DS13543 Rev 3, Table 73, p. 248).
- PB3/PB4 (RTS1/CTS1) are JTDO/NJTRST after reset. With SWD only, the firmware takes them over as USART1 pins; RTS1 is not driven until then.
- Set the brown-out reset level in the option bytes, as on the EPS.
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
