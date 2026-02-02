![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r1/bac-eps-tpsm5d1806-buck-module-v2r1-render.webp)

# EPS Buck Converter Module – TPSM5D1806

**Subsystem**: EPS

**Status**: 🧪 Testing

**Latest Release**: 
- **Version**: v2r1
- **Date**: 2026-01-29 
- **KiCad**: v9 

## Overview
This compact 4-layer PCB implements a high-efficiency buck converter stage using the TPSM5D1806 module. It regulates power from a 2s2p battery pack to 3.3V and 5V at up to 4A each (verified on the previous version).

Please refer to the [datasheet](https://www.ti.com/lit/gpn/tpsm5d1806) for details on the IC.

The castellated edges allow it to be used as a modular building block within the EPS stack or as a drop-in regulator in other PCBs. The EPS main board accepts two such DC-DC modules.

This board can be tested using the [Butter.CubeSat.Utils](https://github.com/butter-robotics/Butter.CubeSat.Utils) test board developed by Butter Robotics.

## Pinout Diagram
![Pinout Diagram](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r1/bac-eps-tpsm5d1806-buck-module-v2r1-pinout.webp)

## PCB Specifications
- **Dimensions**: 23 mm × 23 mm  
- **Layer Count**: 4  
- **Panelization**: No  
- **Mounting**: Castellated edges for modular integration  
- **Stacking**: Not applicable  

## Design Files
- **KiCad project**: Located in the `kicad9/` folder  
- **Schematics**: [PDF](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r1/bac-eps-tpsm5d1806-buck-module-v2r1-schematic.pdf)  
- **Pinout diagram**: [WebP](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r1/bac-eps-tpsm5d1806-buck-module-v2r1-pinout.webp) 
- **3D Render**: [Webp](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/eps-buck-module-tpsm5d1806-v2r1/bac-eps-tpsm5d1806-buck-module-v2r1-render.webp)

## Manufacturing Files
- **Release**: [eps-buck-module-tpsm5d1806-v2r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/eps-buck-module-tpsm5d1806-v2r1)  
- **BOM**: Included
- **IBOM**: Included  
- **Instruction**:  
  - **Ordering**: Included (PCBWay)  
  - **Sourcing**: Not Included  
  - **Assembly**: Not Included  

## Settings
This module's operating parameters are set via resistor straps and feedback dividers. The switching frequency is configured to 1 MHz (DS p. 16) which allows a minimum input voltage of `4.5 V or VOUT × 1.3 (whichever is greater)` (DS p. 14). Output voltages are set by the FB dividers R2 / R3 and R5 / R6 (DS p. 22) using the formula RFBT = 20 x (VOUT - 0.5) kOhm (DS p. 13).

| Setting | Channel | Parameter / Pin | Resistors (as populated) | Implemented value | Datasheet |
| --- | --- | --- | --- | --- | --- |
| Phase offset selection | Both | MODE1 | R1 = 15k4 (MODE1–GNDA) | Phase offset set via MODE1 strap | p. 16 |
| Switching frequency | Both | MODE2 | R4 = 17k4 (MODE2–GND) | 1 MHz switching frequency | p. 16 (min VIN note: p. 14) |
| Output voltage | 1 | FB1 divider (VOUT1_5V – FB1 – GND) | R2 = 90k (top), R3 = 10k (bottom) | 5 V (VOUT1_5V) | p. 22 |
| Output voltage | 2 | FB2 divider (VOUT2_3V3 – FB2 – GND) | R5 = 56k (top), R6 = 10k (bottom) | 3.3 V (VOUT2_3V3) | p. 22 |

## Safety Features
- Integrated overcurrent protection (Datasheet Rev B, p. 20)
- Integrated thermal shutdown (Datasheet Rev B, p. 20)

## Status and fault reporting
The enable signals for the two buck channels are available as **EN1** and **EN2**, broken out to pins **28** and **27** respectively, allowing external control by the EPS main board or test fixtures. The **PGOOD** signals (**PGOOD1** and **PGOOD2**) are pulled up to **3 V locally on the module** and are broken out to pins **25** and **26** for status and fault monitoring.

| Mode / State | Conditions | Output | PGOOD |
|-------------|------------|--------|-------|
| Startup / Soft-start | VIN ≥ turn-on threshold, EN high or floating, soft-start in progress | Ramping to target voltage | Low (inactive until soft-start completes) |
| Regulation (Normal operation) | Output voltage within ±10% of target, VIN ≥ 1.5 V | Regulated at target voltage | High (after 50 µs internal delay) |
| Output out of regulation | Output voltage outside ±10% of target during operation | Below or above regulation window | Low (after 10 µs internal delay) |
| Overcurrent protection | Peak current limit reached; valley current remains above threshold for 16 consecutive cycles | Enters hiccup mode (repeated shutdown and restart) | Low |
| Thermal shutdown | Junction temperature ≥ ~165 °C | Switching stopped | Low |
| Thermal recovery | Junction temperature ≤ ~145 °C | Restarts via normal power-up sequence | Low during restart, then High if regulation achieved |
| Shutdown mode | EN pin below EN low threshold | Outputs disabled | Low |
| VIN below PGOOD active range | VIN < 1.5 V | Outputs not guaranteed | PGOOD inactive (low) |
| Pre-biased output startup | Output externally pre-biased at startup | Low-side FET prevented from discharging output | Low until regulation achieved |

## Design Notes and Limitations
- Electrical testing has only been performed on the previous revision (v1r2)
- v1r2 was verified up to 4 A continuous load per channel at ambient temperature and pressure
- Noise performance and transient response have not been characterized
- v2r1 introduces additional capacitance and LEDs but has not yet been electrically validated
- Not flight-rated. For development, ground testing, and suborbital applications only.

## License
[CC BY-SA 4.0](../../../LICENSE)

