# Panel PV 2U PCB v1

**Subsystem**: Panels<br>
**Status**: `DEVELOPMENT`

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Release**: none yet

## Overview

A fixed, non-modular 2U PV side panel – a sketch of the planned modular 0.5U panels on one board. The outline is the magnetorquer placeholder XY 2U v1r2 without its inner aperture, with the same six M3 holes. The cells sit on the spots of the modular v1r3 panel (two per 0.5U module, 24.6 mm pitch, centered between the screw holes), so the cell layout carries over when the panel is split into modules.

Eight Anysolar SM141K10TF cells form four strings of two cells in series (2s4p). The panel is also a test bed for cell mounting: TF cells are soldered from the back through plated holes, TFS cells are bonded with conductive epoxy to SMD pads. Each string is one 0.5U bay and has its own LM73100 ideal diode to `VPV`; each cell has a BAS116 bypass diode.

## Specifications

- **Dimensions**: 218.4 mm × 79.2 mm (magnetorquer placeholder XY 2U v1r2 outline)
- **Thickness**: 1.6 mm
- **Layer Count**: 2
- **Impedance Targets**: Not controlled
- **Solder Mask / Silkscreen**: white / black
- **Panelization**: No
- **ECAD**: KiCad 10
- **String**: 2 × SM141K10TF, Vmpp 11.16 V, Voc 13.82 V at AM1.5, 1000 W/m², 25 °C (data sheet p. 1)
- **Panel**: 2s4p, about 220 mA and 2.5 W at those conditions

## Key Components

| Designator | Part | Function |
|---|---|---|
| SC1 to SC8 | ANYSOLAR SM141K10TF (SM141K10TFS fits the same footprint) | Solar cells, 2 in series per bay |
| D1 to D8 | onsemi BAS116LT1G | Bypass diodes, one per cell |
| U1 to U4 | TI LM73100RPWR | Ideal diode per string to `VPV` |
| R1 to R12 | 330k, 68k, 24k3 | UVLO/OVLO ladder per string |
| C1 to C8 | 0.1u (IN), 1u (OUT) | LM73100 input and output capacitors |
| TP1, TP2 | THT pads | Bench wires, `VPV` and GND |
| TP3 to TP6 | SMD pads | Placeholder for the EPS contact |
| H1 to H6 | M3 | Mounting holes, GND |

## Connectors and Interfaces

- **TP1 (`VPV`), TP2 (GND)**: THT pads in the free column at the first screw hole, for bench wires to the EPS VPV input.
- **TP3 to TP6**: placeholder on the back for the EPS main board v2r4 side panel contact, pins 3 (GND), 4 (`VPV`), 7 (`VPV`) and 8 (GND) of the `bac-EPS-v2-Side-Panel-Contact-Pads` pattern, at the EPS top face: z = +15.825 mm with the EPS bay centred as in the dev kits (board underside at +14.225 mm). The board is marked Zp/Zm; the B.Fab layer shows both EPS faces. The contact itself is a row of pogo pins on the panel (part still open); the 0.4 mm gap between the EPS edge and the panel back is intended clearance.

## Known Limitations & Design Decisions

- **Cell mounting**: TF spacing (±32 mm) has 3.0 mm plated holes for soldering from the back, as on the modular panel – hand soldering 2 s below 260 °C, no high-temperature reflow for the film-laminated cell (data sheet p. 3). TFS spacing (±25 mm) has 3.0 mm SMD pads for conductive epoxy, with a 1 mm bare FR4 ring around each pad for adhesion; a short trace to the TF hole crosses the ring.
- **Bare substrate**: the front has a 43 × 19 mm solder mask opening without copper under each cell, so a thin layer of epoxy can bond the cell to the laminate.
- **Blocking**: LM73100 per string, Iq 426 µA typ at 12 V and 16.4 mV forward regulation at 10 mA (SNOSDC0A p. 6) – about 1 % of a 55 mA string, against roughly 3 % for a Schottky.
- **UVLO/OVLO**: 330k/68k/24k3 set EN at about 5.5 V and OVLO at about 20.9 V (1.2 V thresholds, SNOSDC0A p. 6; divider p. 18). EN stays at 3.6 V at a cold string Voc of 16.3 V, under the 5 V maximum (p. 5). PGTH sits on the OVLO node (below 1.2 V), PG and dVdt are unused (dVdt open: p. 3).
- **Back side**: all parts sit inside the magnetorquer aperture outline (46.2 × 185.4 mm) and are at most SOT-23 height. The solder joints at X ±32 mm are outside the aperture and sit on the magnetorquer – they are soldered flat, no relief holes for now.
- **End notches**: the panel keeps the 3.13 mm end notches of the magnetorquer outline; the end cells overhang them by 0.23 mm.
- **EPS input**: a cold string can exceed the TPS2121 OV2 threshold of the EPS main board v2r4 (about 14.9 V); the BQ25306 holds VPV well below Vmpp (charger #136).

## Version History

| Version | Date | Change |
|---|---|---|
| v1r1 | 2026-12-06 | First sketch: outline, cells on the modular spots, 2s4p with LM73100 per string, BAS116 bypass, bench pads, EPS contact placeholder at the EPS height; TF holes for soldering, TFS pads for conductive epoxy |
