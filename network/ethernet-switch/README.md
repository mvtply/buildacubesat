# Build a CubeSat Ethernet Switch PCB v1

**Subsystem**: Network<br>
**Status**: `TESTING`<br>
**Docs**: [bac.page/ethernet-switch-v1r1](https://bac.page/ethernet-switch-v1r1)

**Design Files**:
- **Version**: v1r1
- **KiCad**: [`kicad10/`](kicad10/)

**Manufacturing Files**:
- **Version**: v1r1
- **KiCad**: v10
- **Date**: 2026-12-05
- **Release**: [network-ethernet-switch-v1r1](https://codeberg.org/buildacubesat-project/bac-hardware/releases/tag/network-ethernet-switch-v1r1)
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

    ![3D Render](https://codeberg.org/buildacubesat-project/bac-hardware/releases/download/network-ethernet-switch-v1r1/bac-network-ethernet-switch-v1r1-render.webp)

## Overview

The Ethernet Switch is a 5-port 10/100 Ethernet switch on a stack PCB. It connects the payload nodes of a stack to each other – the [CM5 Carrier](../../sbc/cm5-carrier-board/) and other large nodes – and, during development, to a laptop or a regular switch. It is similar in idea to the small BotBlox switches: transformer-coupled ports on 4-pin PicoBlade connectors.

v1 is a passive switch: no MCU, no firmware, no bacBus data connection. It takes 3.3 V from the bacBus, switches on with PAYLOAD_EN and passes the bacBus through to the next board. It was made to gain experience before deciding between a MicroMod function board and a node with its own MCU.

## Specifications

- **Dimensions**: 85 mm × 85 mm stack PCB outline (BAC template blank v2), with a 3 mm indent on the X+ edge in front of the connectors
- **Thickness**: 1.6 mm
- **Layer Count**: 4 (F.Cu signal, In1.Cu GND, In2.Cu +3V3_SW and GND, B.Cu signal) – PCBWay 4-layer 1.6 mm stackup, 1 oz, 7628 prepreg 0.1855 mm
- **Ports**: 5 × 10/100BASE-TX with auto-negotiation and auto MDI-X, magnetics on every port, 4-pin Molex PicoBlade right-angle headers on the X+ edge
- **Switch**: IC Plus IP175G, unmanaged (default strapping)
- **bacBus**: bus A, front and back connector, all pins passed through; used: A_VREG_3V3, A_PAYLOAD_EN, GND
- **Supply**: 3.3 V from A_VREG_3V3, switched by A_PAYLOAD_EN; about 520 mW with all ports at 100 Mbit/s (IP175Gx-DS-R03, p. 70)
- **Components**: both sides
- **ECAD**: KiCad 10

## Circuit

- **Switch (U201)**: IC Plus IP175G, 5-port 10/100 switch with five integrated PHYs, QFN-48 (IP175Gx-DS-R03, pin diagram p. 8, pin descriptions p. 11–16). Single 3.3 V supply; the internal regulator (VREG_LDO, pin 41) supplies the 1.1 V core (DVDD via R227) and analog (AV10 via R228) rails. PLLVCC comes from +3V3_SW through R226. R226–R228 are 0402 0R links; the datasheet allows a resistor or a bead between VREG_LDO and DVDD/AV10 (p. 16). BGRES is 6k19 to GND (R201). All strap pins are left at their defaults; VLAN_DIS is on TP202.
- **Clock (Y201)**: 25 MHz crystal, 20 pF load, ±20 ppm, ESR 40 Ω max, with 2 × 33 pF (C201, C202). The IP175G asks for ±50 ppm, 20 pF and at most 40 Ω (p. 69–70).
- **Reset**: RC on RESETB, 10k (R203) to +3V3_SW and 4u7 (C217) to GND, about 47 ms; the IP175G needs RESETB low for more than 10 ms after the supplies and the clock are up (p. 12). On TP201.
- **Ports (T201–T205, J201–J205)**: Pulse HX1188NLT 1:1 magnetics per port. Chip-side centre taps are joined per port and decoupled with 0.1u to GND; a DNP 0R to +3V3_SW is provided. Cable-side centre taps go through 75R each to a common 1n 2 kV capacitor to GND (Bob Smith termination). Two TI ESD752 per port protect the cable-side pairs.
- **Supply (U101)**: TI TPS22965 load switch from A_VREG_3V3 to +3V3_SW. ON comes from A_PAYLOAD_EN through R101 (1k) with R102 (100k) to GND. R103 (10k to A_VREG_3V3) keeps the switch on when nothing drives PAYLOAD_EN, for bench use. CT = 1n (C103) gives about 1.33 ms rise time at 3.3 V (SLVSBJ0F, p. 18).
- **Configuration EEPROM (U202, DNP)**: footprint for an ST M24C02 on the SCL/SDA (MDC/MDIO) pins, with test pads TP203 and TP204. Not needed for unmanaged operation.
- **LEDs**: one green link/activity LED per port (D201–D205, 1k), and a power LED on +3V3_SW (D101), labeled PORT 0–4 and POWER on the silkscreen.

## Ports

Ports are numbered as on the IP175G (P0–P4, PORT 0–4 on the silkscreen) and alternate between the top and the bottom side, because five right-angle headers do not fit next to each other on the straight part of the X+ edge.

| Port | Connector | Side | Magnetics |
| --- | --- | --- | --- |
| P3 | J204 | bottom | T204 |
| P4 | J205 | top | T205 |
| P2 | J203 | bottom | T203 |
| P1 | J202 | top | T202 |
| P0 | J201 | bottom | T201 |

The table follows the order along the X+ edge, seen from the top side with the bacBus connector towards the viewer: P3 is furthest from the bacBus connector, P0 nearest.

| PicoBlade pin | Net | IP175G pair |
| --- | --- | --- |
| 4 | Pn_TRD0_P | RX+ |
| 3 | Pn_TRD0_N | RX− |
| 2 | Pn_TRD1_P | TX+ |
| 1 | Pn_TRD1_N | TX− |

The pin order is the same as on J401 of the CM5 Carrier, so a straight 1:1 cable connects the transmit pair of the CM5 to the receive pair of the switch. The IP175G also supports auto MDI-X.

## Layout Notes

- The 100 Ω pairs between the switch and the magnetics are 0.2 mm tracks with 0.2 mm gap on the outer layers over the In1.Cu ground plane. Ports on the bottom side change layer once, with a GND return via next to each pair via.
- Cable-side tracks are 0.3 mm.
- The Bob Smith resistors, the 2 kV capacitor and the centre-tap parts of each port sit on the opposite side of the board, in the gap between the neighboring magnetics.
- There is no isolation gap in the planes under the cable side of the magnetics in v1r1; the Bob Smith capacitors return to GND.
- The connectors sit 7.5 mm in from the X+ edge, behind a 3 mm deep indent (45° lead-ins, 0.5 mm inner radii, like the X− indent of the CM5 Carrier), so the PicoBlade plugs and cables stay inside the stack outline.
- bacBus pins are passed from the front to the back connector with one via per pin. The pad clusters of A_VREG_3V3, A_VREG_5V, VBAT and GND are joined by small copper zones on both sides instead of single tracks.
- +3V3_SW is a polygon on In2.Cu under the switch area; the rest of In2.Cu, all of In1.Cu and both outer layers are GND pours.
- GND vias are in KiCad groups: `GND return vias at pair layer changes`, `GND stitching, pour islands` and `bac-stitch`.
- Placement and routing were generated by script and an autorouter, then reviewed and finished in KiCad.

## Configurable Jumpers and DNP Parts

| Part | Default | Function |
| --- | --- | --- |
| R103 | fitted | 10k pull-up on the load switch ON pin. Remove it to make PAYLOAD_EN from the bus required. |
| R202 | DNP | 0R from the 1.1 V regulator output to PLLVCC, alternative to R226. |
| R226, R227, R228 | 0R | Links from +3V3_SW to PLLVCC and from VREG_LDO to DVDD and AV10, in place of ferrite beads. |
| R213, R216, R219, R222, R225 | DNP | 0R from +3V3_SW to the chip-side centre taps of P0–P4. |
| U202, C219 | DNP | Configuration EEPROM and its decoupling. |

## Test Points

All test points are labeled with their net on the silkscreen.

| Test point | Net |
| --- | --- |
| TP101 | +3V3_SW |
| TP102 | GND |
| TP201 | RESETB |
| TP202 | VLAN_DIS – tie to GND during reset to isolate P0–P3 from each other (each reaches P4 only, p. 15) |
| TP203 | MDC / SCL |
| TP204 | MDIO / SDA |

## Known Limitations & Design Decisions

- **Commercial temperature range**: the IP175G is the 0 to 70 °C part; the IP175GHI is the −40 to 85 °C version in the same package.
- **PLLVCC supply not specified**: the datasheet gives no voltage for PLLVCC (p. 16). v1r1 feeds it 3.3 V through R226, following a published IP175G design; R202 (DNP) is the 1.1 V option.
- **0R links instead of ferrite beads**: R226–R228 are 0R. Whether the 1.1 V and PLLVCC rails need beads (for example BLM18PG221SN1D, 0603, footprint change) is left to the first boards.
- **Chip-side centre taps**: decoupled to GND only; whether the IP175G's drivers need 3.3 V there (R213 and the other DNP 0R) is not stated in the datasheet.
- **RESETB circuit**: the pin description says that with an R/C reset "the capacitor should be connected to PVDD as shown in the figure" (p. 12), but the figure is not readable. The board uses the usual arrangement, resistor to +3V3_SW and capacitor to GND.
- **HX1188NLT pinout**: taken from two secondary sources and the KiCad `Transformer_Pulse_H1100NL` footprint, which lists the HX1188NL; not yet checked against Pulse's drawing.
- **No isolation gap under the magnetics**: the cable side of the magnetics sits over the GND planes.
- **U101 footprint**: `Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm` is no longer in the KiCad 10 library under that name; the footprint is embedded in the board.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v1r1 | 2026-12-05 | Initial release, CERN-OHL-S 2.0 |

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
