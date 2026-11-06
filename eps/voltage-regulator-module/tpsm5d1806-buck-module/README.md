# EPS Buck Converter Module – TPSM5D1806

**Subsystem**: EPS<br>
**Status**: `RELEASED`<br>
**Docs**: [bac.page/eps-tpsm5d1806-v2r3](https://bac.page/eps-tpsm5d1806-v2r3)

**Design Files**:
- **Version**: v2r3
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v2r3
- **KiCad**: v10
- **Date**: 2026-11-06
- **Release**: [eps-buck-module-tpsm5d1806-v2r3](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-buck-module-tpsm5d1806-v2r3)
- **Artifacts**:
    - **Schematics**: Included (PDF)
    - **Gerbers, Drill and Centroid**: Included (ZIP)
    - **BOM**: Included (CSV, HTML)
    - **Instruction**:
        - **Ordering**: Included (PCBWay: TXT)
        - **Sourcing**: Included (DigiKey: CSV, URL)
        - **Assembly**: Included (PCBWay: TXT)
    - **3D Model**: Included (STEP)
    - **3D Render**: Included (WebP)

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r3/bac-eps-tpsm5d1806-buck-module-v2r3-render.webp)

## Overview

This compact 4-layer module implements a dual buck converter with the TI TPSM5D1806 power module. It regulates the battery voltage of the Build a CubeSat EPS (2S pack) to 5 V (VOUT1) and 3.3 V (VOUT2). TI rates the TPSM5D1806 for 6 A per output (DS SLUSDV8B p. 1); the output this module delivers on the EPS is not yet characterized (see Known Limitations).

The castellated edges allow it to be used as a modular building block within the EPS stack or as a drop-in regulator on other PCBs.

Please refer to the [datasheet](https://www.ti.com/lit/gpn/tpsm5d1806) for details on the IC. Page numbers below refer to DS SLUSDV8B.

## Pinout Diagram

![Pinout Diagram](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r3/bac-eps-tpsm5d1806-buck-module-v2r3-pinout.webp)

## Specifications

- **Dimensions**: 25.4 mm × 25.4 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 4
- **Copper Weight**: 1 oz outer, 1 oz inner
- **Stackup**: PCBWay standard 4L
- **Impedance Targets**: Not controlled
- **Panelization**: No
- **Mounting**: 4× Würth WR-PHD 1×8 pin headers (61300811121, fitted on dev kit modules) for the EPS main board sockets, or soldered directly via the castellated edges
- **ECAD**: KiCad 10

## Connectors and Interfaces

| Pins | Net | Function |
|---|---|---|
| 1–3, 30–32 | VBAT | Power input, 4.5–15 V (16 V abs max, p. 5) |
| 17–19 | VOUT1_5V | 5 V output |
| 21–23 | VOUT2_3V3 | 3.3 V output |
| 28 | EN1 | Enable, 5 V channel (U1 pin 1) |
| 27 | EN2 | Enable, 3.3 V channel (U1 pin 46) |
| 26 | PGOOD1 | Power good, 5 V channel, open drain (U1 pin 3) |
| 25 | PGOOD2 | Power good, 3.3 V channel, open drain (U1 pin 2) |
| 4–6, 13–16, 20, 24, 29 | GND | Ground |
| 7–12 | – | Not connected |

- **EN1/EN2**: 100k pull-downs (R10, R11) keep both channels off until the host drives EN high. EN high is 1.3–5.5 V (p. 5, p. 7), so 3.3 V logic works.
- **PGOOD1/PGOOD2**: bare open-drain outputs with no pull-up on the module. The host board provides it: 1k–100k to ≤ 5.5 V (p. 19). The EPS main board v2r4 uses 100k to its 3V3.

## Settings

The switching frequency is set to 1 MHz (p. 16), which requires a minimum input voltage of 4.5 V or VOUT × 1.3, whichever is greater (p. 14) – 6.5 V for the 5 V rail. The 2S UVLO on the EPS main board (7.06 V) stays above that. Output voltages are set by the FB dividers using RFBT = 20 × (VOUT − 0.5) kΩ with a 10k bottom resistor (p. 13).

| Setting | Channel | Pin | Resistors | Value | Datasheet |
|---|---|---|---|---|---|
| Output mode and phase | Both | MODE1 | R1 = 15k4 to AGND, R9 = 10k between MODE1 and MODE2 | Dual output, 0°/180° | p. 16 |
| Switching frequency | Both | MODE2 | R4 = 17k4 to AGND | 1 MHz | p. 16 |
| Output voltage | 1 | FB1 | R2 = 90k9 (top), R3 = 10k (bottom) | 5.05 V (90k9 is the nearest E96 value to 90k) | p. 13 |
| Output voltage | 2 | FB2 | R5 = 56k (top), R6 = 10k (bottom) | 3.3 V | p. 13 |
| Clock | Both | SYNC | Tied to AGND | Internal oscillator | p. 19 |
| Soft start | Both | SS | Open | 1 ms internal soft start (dual output) | p. 19 |

## Capacitors

| Ref | Value | Function | Notes |
|---|---|---|---|
| C3–C6 | 4× 22 µF X7R, 1210 | Input, ceramic | TI asks ≥ 88 µF ceramic (p. 17) |
| C1, C2 | 2× 47 µF polymer, 2917 | Input, bulk | TI recommends ~100 µF bulk (p. 22) |
| C7, C10, C12 | 3× 100 µF X5R 10 V, 1206 | Output, 5 V | 35 µF each at 5 V DC bias (Murata SimSurfing), ~71 µF after tolerance and temperature vs. 50 µF ceramic minimum (p. 15, p. 17) |
| C8, C11, C13 | 3× 100 µF X5R 10 V, 1206 | Output, 3.3 V | 55 µF each at 3.3 V DC bias, ~112 µF after tolerance and temperature vs. 75 µF ceramic minimum (p. 15, p. 17) |
| C9 | 4.7 µF, 0805 | BP5 | ≥ 1.5 µF effective (p. 3) |

TI requires the minimum output capacitance to be ceramic; polymer capacitors can only add to it (§7.3.7, p. 17). The output caps are Murata GRM31CR61A107MEA8L.

## Safety Features

- Integrated overcurrent protection with hiccup mode (p. 20)
- Integrated thermal shutdown (p. 20)

## Status and Fault Reporting

PGOOD is only meaningful with the channel enabled and after soft start. It goes high 50 µs after the output enters the ±10 % window and low 10 µs after it leaves it (p. 19).

| Mode / State | Conditions | Output | PGOOD |
|---|---|---|---|
| Startup / Soft start | VIN above turn-on threshold, EN high, soft start in progress | Ramping to target voltage | Low until soft start completes |
| Regulation (normal operation) | Output within ±10 % of target, VIN ≥ 1.5 V | Regulated at target voltage | High (after 50 µs) |
| Output out of regulation | Output outside ±10 % of target during operation | Below or above the regulation window | Low (after 10 µs) |
| Overcurrent protection | Peak current limit reached; valley current above threshold for 16 consecutive cycles | Hiccup mode (repeated shutdown and restart) | Low |
| Thermal shutdown | Junction temperature ≥ ~165 °C | Switching stopped | Low |
| Thermal recovery | Junction temperature ≤ ~145 °C | Restarts via the normal power-up sequence | Low during restart, then high once in regulation |
| Shutdown mode | EN below the EN low threshold | Output disabled | Low |
| VIN below PGOOD active range | VIN < 1.5 V | Output not guaranteed | Low |
| Pre-biased output startup | Output externally pre-biased at startup | Low-side FET prevented from discharging the output | Low until in regulation |

## Test Points, Indicators & Buttons

The module has no separate test points. Use the castellated pads instead (see Connectors and Interfaces): VBAT on pins 1–3, 5 V on 17–19, 3.3 V on 21–23, PGOOD1 on 26, PGOOD2 on 25, GND on 4–6.

- **D1**: green LED, lights while the 5 V rail is up (R7 15k4, ~0.2 mA)
- **D2**: green LED, lights while the 3.3 V rail is up (R8 10k, ~0.14 mA)

The LEDs show the rail voltage, not PGOOD. There are no test points on the switch nodes.

## Known Limitations & Design Decisions

- **2S packs only on the EPS**: VIN is 4.5–15 V with 16 V abs max (p. 5). A full 4S pack (16.8 V) is above the abs max, and a 1S pack is below the 6.5 V minimum for the 5 V rail at 1 MHz.
- **Output power not yet characterized**: the deliverable output current per rail and with both rails loaded is still to be measured on v2r3. Earlier revisions stayed well below TI's 6 A per output rating; the cause is still to be investigated. Up to v2r2 the outputs had only polymer capacitors and no ceramic, below TI's ceramic minimum – one candidate cause.
- **85 °C maximum**: the X5R output capacitors are rated to 85 °C.
- **Standby current**: the quiescent draw of the module is high for flight use and still to be characterized on v2r3.
- **EN mapping and PGOOD on older modules**: modules up to v2r2 have EN1/EN2 swapped and a PGOOD divider instead of open-drain outputs. Use v2r3 or later with the EPS main board v2r4.
- **Schematic standard**: thin schematic – passives carry Value and Footprint only; the BOM resolves parts from the catalogs in [`resources/`](../../../resources/).

## Revision History

| Version | Date | Summary |
|---|---|---|
| v2r3 | 2026-11-06 | EN1/EN2 corrected (EN1 = 5 V on pin 28, EN2 = 3.3 V on pin 27); PGOOD1/PGOOD2 as bare open-drain outputs, pull-up on the host board; rail LEDs D1/D2 driven from the outputs; SYNC tied to AGND; ceramic output caps (3× 100 µF X5R 1206 per rail) instead of polymer, to meet TI's ceramic minimum; BP5 cap C9 on 0805; FB1 top resistor 90k9; WR-PHD pin headers in the BOM; thin schematic |
| v2r2.1 | 2026-07-15 | Swapped PGOOD voltage divider resistors (v2r2 designators: R8, R12 → 56kΩ; R9, R13 → 90kΩ) to correct inverted divider logic found in v2r2 testing |
| v2r2 | 2026-04-30 | New edge cuts for EPS v2 compatibility |
| v2r1 | 2026-01-31 | Additional output capacitance and power LEDs. Not electrically validated. |
| v1r2 | 2025 | Initial DVT release |

## Notes

**Not flight-rated.** For development, ground testing, and suborbital applications only.

## License

[CERN OHL-S 2.0](../../../LICENSE)

## Contributing

Contributions to the _Build a CubeSat_ hardware ecosystem are highly appreciated! To keep things structured, here's how you can contribute:

### Fixes & Improvements to Existing Designs
1. Create a **new feature branch** (`git checkout -b feature/your-feature-name`)
2. **Commit** your changes (`git commit -m 'Brief description of change'`)
3. **Push** to the branch (`git push origin feature/your-feature-name`)
4. Submit a **Pull Request (PR)** with a clear description of the changes

### New Designs & Community Contributions
- Create your own repository
- Share a link in community discussions or open an issue
- If relevant, it will be referenced in the docs

## Supporting This Project

If you'd like to support the _Build a CubeSat_ project further, consider these options:
- [Patreon](https://bac.page/patreon)
- [YouTube Membership](https://bac.page/youtube-join)
- [Ko-fi](https://bac.page/kofi)
- [PayPal](https://bac.page/paypal-donate)
