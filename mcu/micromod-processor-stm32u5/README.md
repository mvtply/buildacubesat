# MicroMod Processor STM32U5 PCB

**Subsystem**: MCU<br>
**Status**: `DEVELOPMENT`<br>
**Docs**: [bac.page/micromod-u5-v1r1](https://bac.page/micromod-u5-v1r1) (planned)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

## Overview

The MicroMod Processor STM32U5 is the first medium-node processor board for the [MCU MicroMod Carrier](../micromod-carrier-board-single/). It is an M.2 2222 Key E card and runs the BAC node firmware (Zephyr) from [bac-software](https://codeberg.org/buildacubesat-project/bac-software).

The board is a BAC design built on the [MicroMod Processor STM32F405](../micromod-processor-stm32f405/): the same card, placement and circuit blocks, with an STM32U5A5 in the same LQFP64 footprint and parts from the BAC component catalogs. Its pins sit where SparkFun's MicroMod STM32 processor board has them, except where the STM32U5 needs other pins, and it routes only the signals the BAC MCU MicroMod Carrier uses – it is designed for that carrier, not for MicroMod carriers in general. Compared with the STM32F405 board it has a Cortex-M33 with 4 MB flash and 2.5 MB SRAM, connects the UART flow control (RTS1/CTS1) the carrier provides, runs the HSE at 16 MHz and has no USB host port (no STM32U5 has a second USB controller).

The MicroMod interface (card outline and pin assignment) is SparkFun's MicroMod standard; thanks to SparkFun Electronics for publishing it. This board is not made or endorsed by SparkFun.

## Specifications

- **Dimensions**: 22 mm × 22 mm (M.2 2222 card)
- **Thickness**: 0.8 mm
- **Layer Count**: 4 (F.Cu signal, In1.Cu GND, In2.Cu 3V3 with some signals, B.Cu signal)
- **Card edge**: M.2 Key E, 67 contacts, gold fingers with a 20° bevel
- **Components**: both sides, as on the STM32F405 board
- **ECAD**: KiCad 10

## Circuit

- **MCU**: ST STM32U5A5RJT6, LQFP64 without SMPS, 160 MHz Cortex-M33, 4 MB flash, 2.5 MB SRAM. The STM32U575RG/RI, U585RI and U595RI/RJ (LDO versions) have the same pinout and fit unchanged; the U575 and U585 have OTG_FS instead of OTG_HS. The SMPS (Q) versions do not fit.
- **Clocks**: HSE 16 MHz (ECS-160-9-33B-CTP-TR, 2× 10 pF), LSE 32.768 kHz (Epson X1A0001410006, 2× 4.7 pF)
- **USB**: OTG_HS with the embedded PHY on PA11/PA12, straight to the card edge – the PHY has its matching impedance built in, so there are no series resistors. The PHY reference clock comes from the 16 MHz HSE.
- **Watchdog**: TI TPS3813K33 on PB2 (WDI), ~8.8 s timeout (22 nF C0G), long window. Its open-drain reset reaches NRST only through solder jumper JP1 (WD-BYP, open by default); close it once the firmware pulses WDI
- **Boot**: MicroMod `BOOT#` low turns on Q1 (AO3401A) and pulls PH3-BOOT0 high, so the STM32 starts its system bootloader (USB DFU, USART)
- **VBAT**: 3V3 and the carrier's RTC_3V (pad 72) ORed through two BAS116 – the MCU's backup domain keeps running from the carrier's backup cell when the MCU carrier's JP101 is closed
- **Status LED**: green, PA15, active high
- **Decoupling**: VCAP 4.7 µF; VDD 0.1 µF per pin plus 10 µF; VDDA 0.1 µF plus 1 µF; VDDUSB 0.1 µF (STM32U5A5 datasheet DS13543 Rev 3, p. 182)

## Pin Assignment

Every MicroMod pin not marked otherwise is where SparkFun's MicroMod STM32 board has it. The board connects only the pads the BAC MCU MicroMod Carrier uses.

| MicroMod | Pad | STM32 | Function |
| --- | --- | --- | --- |
| D0, D1 | 10, 18 | PC0, PC1 | GPIO |
| A0, A1 | 34, 38 | PC5, PB0 | ADC1_IN14, ADC1_IN15 |
| BATT_VIN/3 | 49 | PA1 | GPIO (ADC1_IN6) |
| PWM0, PWM1 | 32, 47 | PC6, PC7 | TIM3_CH1/CH2 |
| G0–G6 | 40, 42, 44, 46, 48, 73, 71 | PD2, **PB15**, **PC3**, PC8, PC9, PC13, PC2 | GPIO |
| G10 | 63 | PB13 | GPIO |
| I2C | 14, 12, 16 | PB10, **PB14**, PB1 | I2C2 SCL/SDA, INT |
| I2C1 | 53, 51 | PB6, PB7 | I2C1 SCL/SDA |
| SPI | 57, 59, 61, 55 | PA5, PA7, PA6, PC4 | SPI1 SCK/PICO/POCI, CS |
| UART1 | 17, 19 | PA9, PA10 | USART1 TX/RX |
| RTS1, CTS1 (BAC) | 13, 15 | PB3, PB4 | USART1 RTS/CTS |
| CAN | 43, 41 | PB9, PB8 | FDCAN1 TX/RX |
| AUD_BCLK, AUD_LRCLK | 50, 52 | **PB5**, PA4 | GPIO |
| USB | 3, 5 | PA12, PA11 | OTG_HS (embedded PHY) |
| SWD | 21, 23 | PA14, PA13 | SWCLK, SWDIO |
| RESET#, BOOT# | 6, 11 | NRST, PH3-BOOT0 | via Q1 for BOOT0 |
| RTC_3V (BAC) | 72 | VBAT | through D2 |

Bold: moved from SparkFun's position – PB11 does not exist on the STM32U5 LQFP64 (pin 30 is VCAP), PB3 now carries RTS1, and G1/G2 moved so that every function-board line has its own EXTI line.

Not connected: 3.3V_EN (4), USB_VIN (9), USBHOST_D+/D- (35/37), AUD_MCLK (58), G7–G9 (69, 67, 65), SDIO_DATA1/2 (66, 68). Also not connected, because the carrier leaves them unrouted or on test points only: G11 (8), TX2/RX2 (22/20), AUD_IN/AUD_OUT (54/56), SPI_SCK1/SDO1/SDI1 (60/62/64), SPI_CS1# (70). On board only: PB2 watchdog input, PA15 status LED. Unused STM32 pins: PA0, PA2, PA3, PA8, PB12, PC10, PC11, PC12.

## Firmware Notes

- HSE is 16 MHz. It feeds the PLL for the 160 MHz system clock and, directly, the OTG_HS PHY reference (16 MHz is one of the PHY's reference frequencies). MSI cannot clock the OTG_HS PHY.
- The carrier routes USB for full speed; limit the OTG_HS controller to full speed in the board definition.
- LSE: set the drive level to medium-high (Gmcritmax 1.7 µA/V, DS13543 Rev 3, Table 73, p. 248).
- PB3/PB4 (RTS1/CTS1) are JTDO/NJTRST after reset; with SWD only, the firmware takes them over as USART1 pins. RTS1 is not driven until then.
- Set the brown-out reset level in the option bytes, as on the EPS.
- Pulse WDI from the main health loop before closing JP1.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-02 | Initial design, in development |

## Notes

This board is not flight-qualified and is intended for development and integration use only.

## License

[CERN OHL-S 2.0](../../LICENSE)

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](../../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).

## Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
