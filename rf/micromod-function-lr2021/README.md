# Build a CubeSat MicroMod Function LR2021 v1

**Subsystem**: RF<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/micromod-lr2021-v1r1](https://bac.page/micromod-lr2021-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-12-04
- **Release**: [rf-micromod-function-lr2021-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/rf-micromod-function-lr2021-v1r1)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/rf-micromod-function-lr2021-v1r1/bac-rf-micromod-function-lr2021-v1r1-render.webp)

## Overview

The MicroMod Function LR2021 is a LoRa radio function board for the [MCU MicroMod Carrier](../../mcu/micromod-carrier-board-single/). It turns an MCU node into the radio node – the backup radio next to the SatNOGS COMMS respin – and works with the LR2021 driver in [bac-software](https://codeberg.org/buildacubesat-project/bac-software).

The radio is an Ebyte E80-400M2212S module (Semtech LR2021, built-in TCXO and RF front end). The board adds what the module needs to sit on a shared node: a load switch on the carrier's function-board enable, buffers that keep the shared SPI bus clean while the radio is off, an ID EEPROM and 50 Ω SMP outputs for both bands, sub-GHz and 2.4 GHz. The module is the one on Ebyte's E80-400MBL-02 evaluation kit, which is used for the driver work. It is designed for the BAC MCU MicroMod Carrier, not for MicroMod carriers in general.

The MicroMod interface (function board outline and pin assignment) is SparkFun's MicroMod standard; thanks to SparkFun Electronics for publishing it. This board is not made or endorsed by SparkFun.

## Specifications

- **Dimensions**: 38 mm × 65 mm including the 4 mm card tab (MicroMod function board)
- **Thickness**: 0.8 mm
- **Layer Count**: 4 (F.Cu signal and RF, In1.Cu GND, In2.Cu GND, B.Cu signal) – same 0.8 mm stackup as the MicroMod Processor STM32F405, to confirm with PCBWay
- **Card edge**: M.2 Key E, 67 contacts, gold fingers with a 20° bevel
- **Components**: top side only
- **RF outputs**: sub-GHz (J2) and 2.4 GHz (J3), 50 Ω, SMP straight plugs (male, surface mount) on the far edge
- **Supply**: 3.3 V from the carrier, switched on the board by PWR_EN; below 120 mA in transmit
- **ECAD**: KiCad 10

## Circuit

- **Radio (U1)**: Ebyte E80-400M2212S – Semtech LR2021, 410–493 MHz up to 22 dBm and 2.4–2.5 GHz up to 12 dBm, 32 MHz TCXO, SPI. Supply 2.5–3.7 V; transmit about 102 mA at 433 MHz, receive about 7.4 mA (Ebyte E80-xxxM2212S user manual v1.0, p. 2). Pinout and land pattern from the manual's drawing (p. 3); The reference circuit asks for 22 µF + 100 nF at VCC (p. 9): VRF has C4 (at U2) and C5 (at the module), 10 µF each, and C6 0.1 µF at the module pin.
- **Radio supply (U2)**: TI TPS22965 load switch from +3V3, ON = PWR_EN (pin 71). The carrier's R105 holds PWR_EN low, so the radio is off until the processor enables it. Quick output discharge empties VRF when off; CT = 1 nF gives about 1.33 ms rise time at 3.3 V (SLVSBJ0F, p. 18).
- **Bus isolation (U3, U4)**: SPI_1 is shared with the carrier's MCP2518FD and FRAM. An unpowered module would clamp the bus through its pin diodes, so all radio signals pass through buffers that run from VRF and have Ioff (high impedance when unpowered): SN74LVC244A (SCAS414AG, p. 1) for RESET, SDI, SCK, CS towards the module and BUSY, DIO8, DIO7, DIO9 towards the host; SN74LVC1G125 (SCES223U, p. 1) drives SPI_SDO only while the module's NSS is low.
- **Pull resistors**: host side R2–R6 keep IRQ, DIO9, DIO7 low and BUSY, RESET high while the radio is off; module side R7–R11 define BUSY, DIO7–DIO9 (high impedance after reset) and MISO (high impedance while NSS is high) at the buffer inputs.
- **ID EEPROM (U5)**: ST M24C02-R, 2 Kbit, on the function board I2C. E0–E2 come from the card edge; the carrier grounds them, so the address is 0x50 (DS9398, p. 9). WC is pulled high by R12 (write protected); bridge JP1 to program it.
- **RF outputs**: module pin 12 (sub-GHz) → R1 0R → J2, and pin 15 (2.4 GHz) → R16 0R → J3 (pins p. 3, both about 50 Ω p. 1 of the Ebyte manual), each with two DNP shunt pads (C10/C11, C12/C13) for matching or harmonic filtering. Remove R1 or R16 to use the module's own IPEX connector for that band instead.
- **SMP jacks (J2, J3)**: Rosenberger SMP straight plug PCB, SMD, footprint per Rosenberger PCB layout B 120. The same land pattern takes 19S101-40ML5 (limited detent, at least 500 mating cycles, 9 N disengagement) for development and 19S161-40ML5 (full detent, 100 cycles, at least 22 N) for flight. Connect bench equipment with SMP-to-SMA cables.
- **Indicator and monitor**: green LED D1 on VRF (remove R15 for flight); VRF / 2 on A0 (R13/R14).

## Pin Assignment

| Pad | Function board name | Carrier net | Use | Processor pin |
| --- | --- | --- | --- | --- |
| 3, 5, 7 | SPI_SCK, SPI_SDI, SPI_SDO | SPI_1 | SCK, MOSI in (U3), MISO out (U4) | PA5, PA7, PA6 |
| 49 | F1/CS | SPI_1_~CS2 | NSS (U3) | PC4 |
| 47 | F0/INT | D1 | BUSY (U3), R3 pull-up | PC0 |
| 51 | F2/PWM | PWM1 | DIO8, radio IRQ (U3), R2 pull-down | PC6 |
| 53 | F3 | GPIO0 | DIO7 (U3), R6 pull-down | PD2 |
| 59 | F6 | GPIO3 | DIO9, second IRQ option (U3), R5 pull-down | PC8 |
| 61 | F7 | GPIO4 | NRESET (U3), R4 pull-up | PC9 |
| 38 | A0 | ADC1 | VRF / 2 | PC5 |
| 71 | PWR_EN | F1_EN | U2 ON | PC1 |
| 19, 21 | I2C_SDA, I2C_SCL | I2C_1 | ID EEPROM | PB11, PB10 |
| 36, 34, 32 | EEPROM_A0–A2 | GND | EEPROM address | – |
| 40 | EEPROM_WP | – | EEPROM WC | – |
| 73 | 3.3V | +3V3 | U2 input, EEPROM | – |
| 1, 2, 8, 33, 39, 45, 75 | GND | GND | ground | – |

Processor pins are those of the MicroMod Processor STM32F405 v1r1. The six F lines land on the same pins on the MicroMod Processor STM32U5A5 v1r1; the processor card pads are 10 (D0) for F0, 55 for F1, 32 (PWM0) for F2, 40 (G0) for F3, 46 (G3) for F6 and 48 (G4) for F7. On the STM32U5A5 each line besides CS has its own EXTI line (F0, F2, F3, F6, F7: EXTI 0, 6, 2, 8, 9); on the STM32F405 PC8 shares EXTI8 with PA8 (G1, F4), which this board leaves unused.

Not connected: VCC 5 V (72, 74), USB_VIN (70), I2C_INT (23), UART and flow control (13, 15, 16, 18), DFU (4, 6, 10, 66, 68), USB host (35, 37), CAN (41, 43), F4 (55), F5 (57), and the pads the function board standard does not define.

## Firmware Notes

- SPI mode 0. The LR2021 runs SPI up to 16 MHz (DS Rev. 2.2, p. 73); through the buffers use 8 MHz or less.
- Power-up: drive PWR_EN high, wait about 5 ms, pulse RESET low for at least 100 µs (DS Rev. 2.2, p. 76), wait for BUSY low.
- DIO5 and DIO6 drive the module's internal RF switch (from the vendor SDK); configure them as RF switch outputs. They are on test points only.
- IRQ: the vendor SDK uses DIO8 (F2/PWM – PC6, EXTI6 on both processor boards); the manual's reference circuit shows DIO9 (F6 – PC8, EXTI8). Both reach the processor. BUSY is on F0/INT (PC0). The F lines follow the board routing, not the usual F0 = interrupt convention.
- TCXO: the vendor SDK sets the TCXO supply to 2.2 V – check against the bac-software driver.
- With PWR_EN low, BUSY reads high and the IRQ lines read low.

## Layout Notes

- **RF**: RF_ANT_SUBG/RF_OUT_SUBG and RF_ANT_2G4/RF_OUT_2G4 are 50 Ω grounded coplanar lines on F.Cu over In1 GND – net class `RF 50R`, 0.18 mm track with 0.2 mm gaps for the 0.1 mm prepreg in the project stackup; recompute once PCBWay confirms the stackup. Each band runs straight from its module pin through the shunt pad, the 0R and the second shunt pad into the SMP's signal tab (about 7 mm), with GND stitching vias along both sides and around the SMP ground ring. The pi parts are 0402 to keep the pad discontinuity small at 2.4 GHz.
- **SMP land pattern**: the ground is a 5.2 mm square with a 4.0 mm round cut-out; the centre contact leaves as a tab through a 2.0 mm slot facing the module. The footprint keeps copper pour out of the ring and the slot. Footprint geometry follows the CERN KiCad library's ROSENBERGER_19S101-40ML5; check it against drawing B 120 before ordering.
- **Module**: no tracks under the module on any layer (Ebyte manual, chapter 5, p. 9); In1 stays solid GND. Ground pad 27 (3 × 3 pads) needs vias to the GND planes. Keep-out drawings on User.Comments.
- **Screw notches and clamp points**: both long edges have the MicroMod function-board notch, a half circle R 1.75 mm centred on the edge 44 mm from the contact edge (SparkFun `M.2-CARD-E-22_FUNCTION_STANDARD`). The carrier's M2.5 screws (spacers MP201/MP202, 0.2 mm inside the board edge) pass through them and their heads clamp the board. No parts, tracks or vias within 3.5 mm of those points (User.Comments drawings).
- **Signal routing**: every net is routed, on F.Cu and B.Cu only, with the pin order planned per side so no bundle crosses another. Module left pads (NRESET, DIO7–DIO9) drop through a via column beside the pads and run on B.Cu below the module to vias above U3; module right pads (BUSY, NSS, SCK, MOSI) run on F.Cu around the module corner into U3's top row; U3's bottom row goes straight down to card pads 61–47 with the host pull resistors between the tracks. SPI_SCK and SPI_SDI cross on B.Cu from the card edge to vias under U3; SPI_SDO drops straight from U4. Tracks 0.15 mm, supply 0.25–0.4 mm, vias 0.5/0.2 mm.
- **GND vias**: three KiCad groups, each selectable with one click – `GND vias: RF fence and module pad` (36, along both RF lines, around the SMP rings and under module pad 27; keep), `GND stitching: 5 mm grid` (45) and `GND stitching: 2.5 mm fill (optional)` (129). The fill is optional: In1 is a solid plane 0.1 mm under F.Cu, and DRC is unchanged without it.
- **Card edge**: copper pours stop above the fingers; the bevel needs gold fingers and no inner-layer copper at the edge.
- **Bottom side**: no parts. The carrier has nothing under the function board except J201 and the two spacers.

## Configurable Jumpers and DNP Parts

| Ref | Default | Function |
| --- | --- | --- |
| JP1 | open | EEPROM write enable (bridge to program) |
| R1 | 0R | Sub-GHz output to J2; remove to use the module's IPEX |
| R16 | 0R | 2.4 GHz output to J3; remove to use the module's IPEX |
| C10–C13 | DNP | Pi pads for matching or filtering (C10/C11 sub-GHz, C12/C13 2.4 GHz) |
| R15 | 1k | LED D1; remove for flight |

## Test Points

| Ref | Net |
| --- | --- |
| TP1 | VRF |
| TP2 | GND |
| TP3, TP4 | DIO5, DIO6 (internal RF switch) |
| TP5, TP6 | DIO10, DIO11 |

## Known Limitations & Design Decisions

- **Designed for the BAC MCU MicroMod Carrier**: only the pads that carrier uses are connected.
- **Interrupt on F2, not F0**: the F lines follow the board routing – BUSY F0, CS F1, IRQ (DIO8) F2, DIO7 F3, DIO9 F6, NRESET F7. Firmware has to use this map.
- **No hardware RF inhibit**: the board does not see the bacBus RF_EN line; the carrier only takes it to its I/O expander. Firmware has to hold PWR_EN low while RF_EN is low. A hardware interlock is planned for v2 and needs RF_EN on the carrier's function socket.
- **50 Ω lines not verified**: the 0.18 mm coplanar lines are calculated for the 0.1 mm prepreg of the 0.8 mm 4-layer stackup; PCBWay's build of that stackup is still to be confirmed.
- **Module ground pad**: the pitch of the nine pads under the module (pad 27) is read from the Ebyte drawing as about 1.45 mm; the land pattern takes 1.4 to 1.5 mm.
- **TP3 next to the module**: its courtyard overlaps the module's by about 0.4 mm (DRC exclusion). The module body ends 1.4 mm before the pad.
- **SMP jacks**: the land pattern takes the limited-detent 19S101-40ML5 (fitted) and the full-detent 19S161-40ML5. Check the height of the mated cable plugs against the stack pitch.
- **Flight parts**: no flight candidate for the Ebyte module (U1) and the ID EEPROM (U5). The catalog rows of U1–U5, J2/J3 and the flight LED are not yet verified against their datasheets; C12/C13 (1 pF, not fitted) have no catalog row.
- **3D models**: the module and the SMP jacks are simplified envelopes.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-04 | Initial release, CERN-OHL-S 2.0 |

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
