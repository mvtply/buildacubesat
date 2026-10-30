# EPS Buck Converter Module – TPSM5D1806

**Subsystem**: EPS<br>
**Status**: `RELEASED`

**Design Files**:
- **Version**: v2r2
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v2r2
- **KiCad**: v10
- **Date**: 2026-04-30
- **Release**: [eps-buck-module-tpsm5d1806-v2r2](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-buck-module-tpsm5d1806-v2r2)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r2/bac-eps-tpsm5d1806-buck-module-v2r2-render.webp)

## Overview

This compact 4-layer PCB implements a high-efficiency buck converter stage using the TPSM5D1806 module. It regulates power from a 2s2p battery pack to 3.3V and 5V at up to 4A each (verified on the previous version).

The castellated edges allow it to be used as a modular building block within the EPS stack or as a drop-in regulator in other PCBs.

Please refer to the [datasheet](https://www.ti.com/lit/gpn/tpsm5d1806) for details on the IC.

## Pinout Diagram

![Pinout Diagram](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r2/bac-eps-tpsm5d1806-buck-module-v2r2-pinout.webp)

## Specifications

- **Dimensions**: 25.4 mm × 25.4 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 4
- **Copper Weight**: 1 oz outer, 1 oz inner
- **Stackup**: PCBWay standard 4L
- **Impedance Targets**: Not controlled
- **Panelization**: No
- **Mounting**: Castellated edges or THT pin headers for modular integration
- **ECAD**: Schematic and layout created in KiCad 9.0.8 and migrated to KiCad 10 for release

## Connectors and Interfaces

- **Power Input**: VIN (4.5V to 15V) via castellated edge or THT pin header
- **Power Output**: VOUT1 (5V) and VOUT2 (3.3V) via castellated edge or THT pin header
- **Control/Status**: EN1, EN2, PGOOD1, PGOOD2 via castellated edge or THT pin header (pins 28, 27, 25, 26 respectively)

## Settings

Operating parameters are set via resistor straps and feedback dividers. The switching frequency is configured to 1 MHz (DS p. 16), which allows a minimum input voltage of `4.5V or VOUT × 1.3 (whichever is greater)` (DS p. 14). Output voltages are set by the FB dividers R2/R3 and R5/R6 (DS p. 22) using the formula RFBT = 20 × (VOUT − 0.5) kΩ (DS p. 13).

| Setting | Channel | Parameter / Pin | Resistors (as populated) | Implemented value | Datasheet |
|---|---|---|---|---|---|
| Phase offset selection | Both | MODE1 | R1 = 15k4 (MODE1–GNDA) | Phase offset set via MODE1 strap | p. 16 |
| Switching frequency | Both | MODE2 | R4 = 17k4 (MODE2–GND) | 1 MHz | p. 16 (min VIN note: p. 14) |
| Output voltage | 1 | FB1 divider (VOUT1_5V – FB1 – GND) | R2 = 90k (top), R3 = 10k (bottom) | 5V (VOUT1_5V) | p. 22 |
| Output voltage | 2 | FB2 divider (VOUT2_3V3 – FB2 – GND) | R5 = 56k (top), R6 = 10k (bottom) | 3.3V (VOUT2_3V3) | p. 22 |

## Safety Features

- Integrated overcurrent protection (Datasheet Rev B, p. 20)
- Integrated thermal shutdown (Datasheet Rev B, p. 20)

## Status and Fault Reporting

EN1 and EN2 (pins 28 and 27) allow external enable control by the EPS main board or test fixtures. PGOOD1 and PGOOD2 (pins 25 and 26) are pulled up to 5V locally on the module and broken out for status monitoring.

| Mode / State | Conditions | Output | PGOOD |
|---|---|---|---|
| Startup / Soft-start | VIN ≥ turn-on threshold, EN high or floating, soft-start in progress | Ramping to target voltage | Low (inactive until soft-start completes) |
| Regulation (Normal operation) | Output voltage within ±10% of target, VIN ≥ 1.5V | Regulated at target voltage | High (after 50 µs internal delay) |
| Output out of regulation | Output voltage outside ±10% of target during operation | Below or above regulation window | Low (after 10 µs internal delay) |
| Overcurrent protection | Peak current limit reached; valley current remains above threshold for 16 consecutive cycles | Enters hiccup mode (repeated shutdown and restart) | Low |
| Thermal shutdown | Junction temperature ≥ ~165°C | Switching stopped | Low |
| Thermal recovery | Junction temperature ≤ ~145°C | Restarts via normal power-up sequence | Low during restart, then High if regulation achieved |
| Shutdown mode | EN pin below EN low threshold | Outputs disabled | Low |
| VIN below PGOOD active range | VIN < 1.5V | Outputs not guaranteed | Low |
| Pre-biased output startup | Output externally pre-biased at startup | Low-side FET prevented from discharging output | Low until regulation achieved |

## Test Points, Indicators & Buttons

- **D1, D2**: Output power LEDs for VOUT1 (5V) and VOUT2 (3.3V)

## v2r2 Test Report
- D1, D2 status LEDs have inverted logic: they will be off when power is nominal
- D1, D2 status LEDs are too dim
- The voltage divider pairs for PGOOD (R8/R9, R12/R13) are inverted, so we are only getting 1.9 V instead of 3 V when deasserted
- When PGOOD is asserted, we get 5 V instead of the expected 0 V. The STM32F405RGT7 GPIOs are 5V-tolerant
- The module's standby power usage is about 100 mA; fine for development, too high for flight
- Measured usable power output with only one rail active:
    - 3.3V rail: voltage drops below 3.15 V above 3.8 A (~11.8 W)
    - 5V rail: voltage drops below 4.85 V at 2.17 A (~10.5 W)
- Measured usable power output with both rails active:
    - 3.3V rail: voltage remains at 3.2 V at 1.75 A (~5.7 W)
    - 5V rail: voltage remains at 4.8 V at 1.18 A (~5.7 W)
- When both rails deliver their maximum power, the module's temperature rises to 51 °C after 10 minutes at 28 °C ambient
- [Check the tickets](https://codeberg.org/buildacubesat-project/bac-hardware/issues?state=open&q=TPSM5D1806+v2r2) for items that might not included here

**Deferred:**
- PGOOD assert delay and deassert latency on fault
- Output ripple/noise on both rails under load
- Load transient response (step load, overshoot/undershoot, recovery time)
- Efficiency curve (Pout/Pin) vs. load
- Line/input regulation across full input range
- OCP/short-circuit behavior (latch vs. foldback vs. auto-recover)
- Startup/soft-start inrush and ramp time
- Standby current across temperature and input voltage
- Thermal soak beyond 10 minutes to confirm 65 °C is steady-state
- TVAC testing

## v2r2.1 Hardware Patch
- Replace the PGOOD divider resistors to match the v2r3 fix: R8 and R12 → 56kΩ, R9 and R13 → 90kΩ

## v2r3 To-Do
- Fix D1, D2 status LED logic by adding a logic inverter
- Use 4k7 current limiting resistors for D1, D2
- Use main board 3.3 V for PGOOD pull-up instead of the onboard 5 V; delete with voltage dividers
- Investigate output power bottleneck – nominally, the IC should be capable of 6 A per channel
- Investigate high standby power usage

## Revision History

| Version | Date | Summary |
|---|---|---|
| v2r2.1 | 2026-07-15 | Swapped PGOOD voltage divider resistors (R8, R12 → 56kΩ; R9, R13 → 90kΩ) to correct inverted divider logic found in v2r2 testing |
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