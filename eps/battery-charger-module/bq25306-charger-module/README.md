# EPS Charger Module – BQ25306

**Subsystem**: EPS<br>
**Status**: `RELEASED`<br>
**Docs**: [bac.page/eps-bq25306-v1r4](https://bac.page/eps-bq25306-v1r4)

**Design Files**:
- **Version**: v1r4
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r4
- **KiCad**: v10
- **Date**: 2026-11-06
- **Release**: [eps-charger-module-bq25306-v1r4](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-charger-module-bq25306-v1r4)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-bq25306-v1r4/bac-eps-bq25306-charger-module-v1r4-render.webp)

## Overview

This buck charger module is intended for the Build a CubeSat EPS v2 with a 2S2P battery pack for development and testing. Its primary use is charging from an external 12 V source (USB-C PD on the EPS main board). It can also be used with solar cell strings that have a maximum power point voltage of around 11 V for a 2S pack (or 5.5 V for 1S), but it has no programmable MPPT setpoint. Under input current limiting, the charger tracks the battery voltage via VINDPM, which typically pulls the solar input below Vmpp. The IC takes 4.1–17 V on its input (VBUS, DS p. 7) and charges to 3.4–9 V, i.e. 1S or 2S Li-ion.

Please refer to the [datasheet](https://www.ti.com/lit/gpn/bq25306) for details on the IC. Page numbers below refer to DS SLUSDC7A.

The BQ25306 features "Input Voltage Dynamic Power Management (VINDPM) tracking":

> When the input current of the device exceeds the current capability of the power supply, the charger device regulates PMID voltage by reducing charge current to avoid crashing the input power supply. VINDPM dynamically tracks the battery voltage. The actual VINDPM is the higher of V INDPM\_MIN and (1.044\*VBAT + 125mV)."
>
> – Datasheet Rev A, p. 18

## Pinout Diagram

![Pinout Diagram](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-charger-module-bq25306-v1r4/bac-eps-bq25306-charger-module-v1r4-pinout.webp)

## Specifications

- **Dimensions**: 25.4 mm × 25.4 mm
- **Thickness**: 1.6 mm
- **Layer Count**: 2
- **Copper Weight**: 1 oz
- **Stackup**: PCBWay standard 2L
    1. F.Cu – Mix
    2. B.Cu – Mix
- **Impedance Targets**: Not controlled
- **Panelization**: No
- **Mounting**: 4× Würth WR-PHD 1×8 pin headers (61300811121, fitted on dev kit modules) for the EPS main board sockets, or soldered directly via the castellated edges
- **ECAD**: KiCad 10

## Connectors and Interfaces

| Pins | Net | Function |
|---|---|---|
| 12–15 | VIN | Charger input (VBUS), 4.1–17 V |
| 1–4 | VBAT | Battery, 3.4–9 V |
| 7 | +3V3 | 3.3 V from the host: STAT pull-up (R5 100k) and LED supply |
| 17 | STAT | Charge status, open drain |
| 18 | POL | EN polarity select (open on the module unless R10 is fitted) |
| 19 | STB | Standby / enable input (BQ25306 EN pin) |
| 5–6, 11, 16, 23–24, 27–32 | GND | Ground |
| 25, 26 | – | Reserved, not connected (also not connected on the EPS main board v2r4) |
| 8–10, 20–22 | – | Not connected |

The thermistor sits on the module; TS is not on the castellations.

## Settings

The module is set up for a 2S2P battery pack and a 12 V input, with which it charges at 2 A. The table shows the fitted values and alternatives.

| Setting | Parameter | Formula | Resistors / jumper | Fitted value | Alternatives |
|---|---|---|---|---|---|
| Charge voltage | VREG | VREG = 1.1 × (1 + R3/R4) (p. 21) | R3 (top, BAT–FB), R4 (bottom, FB–FB_GND) | 8.33 V: R3 657k, R4 100k | 8.07 V: R3 634k; 7.99 V: R3 626k (R4 stays 100k) |
| Charge current | ICHG | ICHG = 40 000 / RICHG (p. 21); RICHG 11.7k–250k (p. 10) | R6 + R7 in series | 2.0 A: R6 10k, R7 10k | 1.0 A: R7 30k2; 3.0 A: R7 3k3 (R6 stays 10k) |
| Battery temperature window | TS | See p. 17 | R1 (top, REGN–TS), R2 (bottom, TS–GND), TH1 to GND | 0–45 °C: R1 4k53, R2 23k2 | See p. 17 |
| Inductor | L1 | See p. 22 | – | 2.2 µH, Würth WE-MXGI 7443844020022 (VBUS above 6.2 V) | 1 µH (VBUS below 6.2 V) |
| STB polarity | POL | Open: STB high disables; GND: STB high enables (p. 6) | R10 (POL–GND), on the back, silkscreen "POL" | DNP: STB high = standby | 0R: STB high = enable |
| STB bias | STB | – | R9 100k, 3-pad footprint on the back (STB to GND, silkscreen "D", or to +3V3, silkscreen "U") | DNP: STB driven by the host only | Fit to D (enabled when undriven) or to U (standby when undriven) |

## Capacitors

| Ref | Value | Function | Notes |
|---|---|---|---|
| C3 | 2.2 µF, 25 V, 0805 | VBUS | TI asks for ≥ 25 V caps with a 15 V input (p. 22) |
| C6 | 2.2 µF, 25 V, 0805 | REGN | p. 5 |
| C5 | 10 µF | PMID | p. 5 |
| C4 | 10 µF | BAT | p. 5 |
| C2 | 47 nF | BTST | p. 5 |
| C1 | 470 pF | FB feed-forward | Fig. 10-1, p. 21 |

## NTC Thermistor

TH1 is a TEWA TT6-10KC8-9-50 probe (10 kΩ ±1 %, B25/85 3435 K, ~45 mm leads). The leads reach the battery pack when the module sits on headers on the EPS main board. It has the same curve as the Semitec 103AT-2 that TI specifies, so R1/R2 follow the datasheet values. For a module soldered directly to the main board, the shorter TT6-10KC8-9-25 (~20 mm leads) is an alternative on the same footprint.

## Safety Features

> - Thermal regulation and thermal shutdown
> - Input Under-Voltage Lockout (UVLO) and Over-Voltage Protection (OVP)
> - Battery overcharge protection
> - Safety timer for precharge and fast charge
> - Charge disabled if battery feedback pin FB is open or short
> - Cold/hot battery temperature protection (charges between 0°C and 45°C)
> - Fault report on STAT pin
> - Reverse discharge protection (automatic sleep mode when input voltage falls below battery voltage)
>
> – Datasheet Rev A, p. 18

## Status and Fault Reporting

| Mode / State | Conditions | REGN LDO | Charging Enabled | STAT Pin Behavior |
|---|---|---|---|---|
| Disable Mode | Device disabled (STB = 1, POL floating) | OFF | NO | OPEN (Hi-Z) |
| HiZ Mode | Device enabled, VBUS < VBUS_UVLOZ | OFF | NO | OPEN (Hi-Z) |
| Sleep Mode | VBUS > VBUS_UVLOZ and VBUS < VBAT + VSLEEPZ | OFF | NO | OPEN (Hi-Z) |
| Charge Mode | VBUS > VBUS_LOW and VBUS > VBAT + VSLEEPZ; no faults; charge not terminated | ON | YES | LOW (short to GND) |
| Charge Termination | VBUS > VBUS_LOW and VBUS > VBAT + VSLEEPZ; charge complete; no faults | ON | NO | OPEN (Hi-Z) |
| Safety Timer Expired (VBAT > recharge threshold) | Safety timer expired after charge completion | ON | NO | OPEN (Hi-Z) |
| Fault Mode | 1. VBUS overvoltage 2. TS hot/cold fault 3. battery overvoltage 4. IC thermal shutdown 5. safety timer expired with VBAT below recharge threshold 6. ICHG pin open/short 7. FB pin open/short | ON | NO | BLINKING at 1 Hz (50% duty) |

Note: The STAT pin is open-drain only. "OPEN (Hi-Z)" indicates the internal transistor is off and the pin must be pulled up externally (R5 100k to the host's 3.3 V on this module). The device never actively drives STAT high.

## Test Points, Indicators & Buttons

All test points are on the back.

| Ref | Net | Function |
|---|---|---|
| TP1 | VIN | Charger input |
| TP2 | STB | Standby / enable |
| TP3 | VBAT | Battery |
| TP4 | STAT | Charge status |
| TP5 | REGN | Internal regulator output |
| TP6 | GND | Ground |

- **D1**: amber LED (WE 150060AS55040), lights while charging (STAT low) and blinks at 1 Hz on a fault. Supplied from the host's 3.3 V via R8 10k (~0.15 mA), so it needs pin 7 powered.

## Known Limitations & Design Decisions

- **1S/2S only**: the BQ25306 charges to at most 9 V (VBATREG). The EPS main board's 4S option needs a different charger module.
- **Charging enabled by default**: with POL open (R10 DNP) the charger runs whenever STB is low or floating (Table 7-1, p. 6). STB has no pull on the module (R9 DNP), so the charger also runs while the host MCU is off or in reset.
- **No programmable MPPT**: The BQ25306 does not provide a programmable MPPT setpoint. When available input current is insufficient, the charger reduces charge current and dynamically regulates the input voltage (PMID) as a function of battery voltage (VINDPM). Solar strings with a Vmpp significantly above the battery voltage may not operate at their maximum power point.
- **STAT pin is open-drain only**: A HIGH (open) state may indicate charge completion, charger idle, sleep mode, or the device being disabled. The STAT pin alone is insufficient to distinguish between these states without additional context (e.g. VBUS presence or battery voltage).
- **Primarily intended for regulated input**: Optimized for external charging from a regulated source (e.g. 12 V from the EPS main board). Solar charging is supported for development and testing but is not optimized for maximum energy harvest.
- **Schematic standard**: thin schematic – passives carry Value and Footprint only; the BOM resolves parts from the catalogs in [`resources/`](../../../resources/).

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r4 | 2026-11-06 | Re-annotated; thermistor TEWA TT6-10KC8-9-50 (~45 mm leads, reaches the pack on headers); amber charge LED D1 with R8 10k from the host 3.3 V; VBUS and REGN caps 2.2 µF 25 V in 0805; BTST 47 nF; STB bias option R9 (3-pad, DNP); test points TP1–TP6; WR-PHD pin headers in the BOM; thin schematic |
| v1r3 | 2026-05-03 | First DVT release |

## Notes

Not flight-rated. For development and suborbital testing only.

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
