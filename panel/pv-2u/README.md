# Panel PV 2U PCB v1

**Subsystem**: Panels<br>
**Status**: `DEVELOPMENT`

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Release**: none yet

## Overview

A fixed, non-modular 2U PV side panel – a sketch of the planned modular 0.5U panels on one board. The outline is the magnetorquer placeholder XY 2U v1r2 without its inner aperture and without the end notches (left over from the modular panels), with the same six M3 holes and the small indents at the Z ends. The cells sit on the spots of the modular v1r3 panel (two per 0.5U module, 24.6 mm pitch, 1.6 mm apart, centered between the screw holes, 0.95 mm to the M3 heads), so the cell layout carries over when the panel is split into modules. The end cells are 2.1 mm from the indents at the Z ends.

Eight Anysolar SM141K10TF cells form four strings of two cells in series (2s4p). The panel is also a test bed for cell mounting: TF cells are soldered from the back through plated holes, TFS cells are bonded with conductive epoxy to SMD pads. Each string is one 0.5U bay and has its own LM73100 ideal diode to `VPV`; each cell has a BAS116 bypass diode. A Mill-Max pogo strip on the back connects the panel to the side panel pads of the EPS main board v2r4; RBF and the deployment switch line are broken out on test pads.

## Specifications

- **Dimensions**: 218.4 mm × 79.2 mm (magnetorquer placeholder XY 2U v1r2 outline, end notches removed)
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
| C1 to C8 | 0.1u 0603 50 V (IN, pinned to Yageo CC0603KRX7R9BB104), 1u 0603 (OUT) | LM73100 input and output capacitors |
| J1 | Mill-Max 810-22-010-40-005191 | Pogo strip onto the EPS side panel pads |
| TP1 to TP9 | THT pads | `VPV`, GND and `DSW` in every bolt row |
| TP10 to TP21 | SMD pads | RBF and GND pad pairs on the front |
| TP22 to TP37 | SMD pads | Dev pads on the back, per string: `STRn_P`, `STRn_MID`, `STRn_EN` and GND |
| H1 to H6 | M3 | Mounting holes, GND |
| FID1 to FID3 | Fiducial 0.5 mm, 1 mm mask | Fiducials on the back, the assembly side |

## Connectors and Interfaces

- **Pad row in every bolt row** (between the two bolts at the same Z): RBF / GND / VPV / GND / DSW / GND / RBF. The THT pads (TP1 to TP9: `VPV`, GND, `DSW`) are 5.08 mm apart, the inner GND pads 5.08 mm further out and the RBF pads 2.54 mm beyond them (TP10 to TP21, SMD on the front). `VPV` takes bench wires to the EPS VPV input; `DSW` takes a deployment switch or a bench jumper to the GND pad next to it.
- **J1**: Mill-Max 810-22-010-40-005191, a 10-position horizontal SMT pogo strip on the back. The pistons point at Zm and press on the EPS top face at z = +15.825 mm (EPS bay centered as in the dev kits, board underside at +14.225 mm), at mid-stroke (1.14 mm of 2.29 mm). The contact axis sits 0.915 mm above the panel, so with the intended 0.4 mm gap the pistons land 0.515 mm in from the EPS edge on the side panel pads. The board is marked Zp/Zm; the B.Fab layer shows both EPS faces.

  | J1 pin | EPS pin | Net | On this panel |
  |---|---|---|---|
  | 1 | 2 | 3V3 | Not connected |
  | 2 | 3 | GND | GND |
  | 3 | 4 | VPV | `VPV` |
  | 4 | 5 | PANEL_SDA | Not connected |
  | 5 | 6 | PANEL_SCL | Not connected |
  | 6 | 7 | VPV | `VPV` |
  | 7 | 8 | GND | GND |
  | 8 | 9 | RBF | `RBF`, to the RBF pads |
  | 9 | 10 | DEPLOY_SW_1 | `DSW`, to TP3, TP6, TP9 |
  | 10 | 11 | DEPLOY_SW_2 | Not connected (both deployment switch lines for v2) |

- **Dev pads** (back, SMD, 1.5 mm, marked with the string number: P1, MID1, EN1 and GND for string 1, and so on): per string, P sits on the `STRn_P` trace, MID on the `STRn_MID` trace next to the upper bypass diode, and EN with a GND pad 2.54 mm away next to the UVLO/OVLO ladder. Shorting EN to GND switches that string's LM73100 off; P is then free for a probe or an IV-curve load on that string alone, and MID gives the voltage of each cell.
- **RBF pads**: shorting an RBF pad to the GND pad next to it holds RBF low and keeps the EPS LDO off (EPS README 7.).
- **GND**: poured on both layers, solid pad connections; only the cell TF solder pads have thermal reliefs. The TFS epoxy pads stay off the pour (1.1 mm clearance) and keep their bare ring.

## Known Limitations & Design Decisions

- **Cell mounting**: TF spacing (±32 mm) has 3.0 mm plated holes for soldering from the back, as on the modular panel – hand soldering 2 s below 260 °C, no high-temperature reflow for the film-laminated cell (data sheet p. 3). TFS spacing (±25 mm) has 3.0 mm SMD pads for conductive epoxy, with a 1 mm bare FR4 ring around each pad for adhesion; a short trace to the TF hole crosses the ring. The bare window under each cell has 1 mm corner radii.
- **Bare substrate**: the front has a 43 × 19 mm solder mask opening without copper under each cell, so a thin layer of epoxy can bond the cell to the laminate.
- **Input capacitors**: the strings reach about 16–17 V open circuit when cold, so C1, C3, C5 and C7 pin the catalog's 50 V 0603 dev part (c-0.1u-0603-dev-50v); the 0603 defaults are 25 V. A pinned part number only applies to the dev grade (catalog passives README 2.3) – a flight build needs a 50 V flight row.
- **Blocking**: LM73100 per string, Iq 426 µA typ at 12 V and 16.4 mV forward regulation at 10 mA (SNOSDC0A p. 6) – about 1 % of a 55 mA string, against roughly 3 % for a Schottky.
- **UVLO/OVLO**: 330k/68k/24k3 set EN at about 5.5 V and OVLO at about 20.9 V (1.2 V thresholds, SNOSDC0A p. 6; divider p. 18). EN stays at 3.6 V at a cold string Voc of 16.3 V, under the 5 V maximum (p. 5). PGTH sits on the OVLO node (below 1.2 V), PG and dVdt are unused (dVdt open: p. 3). IMON is tied to GND: its range starts at 0.5 A (p. 1), far above the 55 mA of a string.
- **Back side**: all parts sit inside the magnetorquer aperture outline (46.2 × 185.4 mm); J1 is the tallest at 2.44 mm, the rest is at most SOT-23 height. The solder joints at X ±32 mm are outside the aperture and sit on the magnetorquer – they are soldered flat, no relief holes for now.
- **Orientation**: the board stands on the sheet with Zp up (A3 landscape), turned by 90° against the magnetorquer placeholder, centered on the sheet at (210, 148.5) mm; the drill/place and grid origins are there too.
- **Mating along Z**: at mid-stroke the pistons reach 1.14 mm past the EPS top face plane. The EPS has to come into place moving towards Zp (or the panel towards Zm); a panel screwed on radially with the EPS already in place pushes the pistons sideways.
- **J1 pads**: 1.78 × 6.09 mm as suggested by Mill-Max. The drawing does not dimension their position along the piston; they are centered on the contact body. Check against a sample before ordering.
- **EPS input**: a cold string can exceed the TPS2121 OV2 threshold of the EPS main board v2r4 (about 14.9 V); the BQ25306 holds VPV well below Vmpp (charger #136).

## Version History

| Version | Date | Change |
|---|---|---|
| v1r1 | 2026-12-07 | First sketch: outline, 2s4p with LM73100 per string, BAS116 bypass, bench pads; TF holes for soldering, TFS pads for conductive epoxy; end notches removed; Zp up on the sheet; Mill-Max 810 pogo strip to the EPS at its top face; pad rows RBF/GND/VPV/GND/DSW/GND/RBF in every bolt row; GND pours; filleted cell windows; schematic in the MicroMod carrier style; board and origins at the sheet center; dev pads per string, fiducials; silkscreen at 0°, no overlaps |
