# Parts

The third collection next to the passives and the ICs: connectors, switches, LEDs, holders, spacers, crystals, discretes and the battery cell – everything on a Build a CubeSat board that is neither a resistor or capacitor nor an IC, and that the schematic names by its `Manufacturer PN`. Same columns and the same rules as `ics/bac-ics.csv` (one `slot` per function and footprint, a `reference` row, `alternative` rows with `compat`, a `flight` row where one exists), so `bac-kicad-generate-artifacts` resolves them the same way. Rows with `verified` = `false` have not been confirmed against a manufacturer document yet. A part with no qualified variant that is fitted to flight builds by decision has `qualification` `accepted` (the ICs README, section 2.1).

## Version history

| Version | Date | Change |
| :-- | :-- | :-- |
| 0.4.0 | 2026-10-30 | Lookup of 2026-10-30 applied: `SMA-J-P-H-RA-TH1` and `X3C22E3-03S` confirmed with DigiKey codes, the coupler's power rating at 2.4 GHz in its notes; the M2.5 spacer's wrong inner diameter removed. Mill-Max `0337-0-67-80-15-27-10-0` drafted (unverified) as the EPS v2r4 battery-contact receptacle; the `0630-0-15-15-30-27-10-0` becomes its first `alternative`. |
| 0.3.0 | 2026-10-30 | Drafted from the library (unverified): Samtec `SMA-J-P-H-RA-TH1` and TTM `X3C22E3-03S`, heights in their notes; the spacers' former symbol fields (thread, OD, ID, length) recorded in the notes, unchecked. |
| 0.2.2 | 2026-10-29 | USB-C `12402054M611A`: height (9.04 mm) moved from the symbol into the notes. |
| 0.2.1 | 2026-10-29 | Accepted for flight for now (EPS main v2r4): the 1 × 2 header `61300211021`, USB-C `12402054M611A`, crystals `12.87180` and `ECS-200-9-33B-CTP-TR`, diode `BAS116LT1G`, MOSFET `AONR21307`. |
| 0.2.0 | 2026-10-29 | Every row confirmed (lookup of 2026-10-28, Mänu's answers of 2026-10-29) except the new Keystone 5136, DigiKey cut-tape codes and datasheet links added; `accepted` on seven slots (M.2 Key M bacBus and Key E, USB-C 16P, SWD header, coin cell retainer, side tactile switch, M2.5 spacer); Snaptron FB07 replaced by Keystone 5136; flight rows for the white (ROHM `CSL1101WBDW1(C)`), green (Vishay `TLMG1100-GS15`) and amber (Vishay `TLMO1000-GS15`) LEDs; BAT60A removed (BAS116LT1G replaces it on the EPS); `61300811821` is a 1 × 8 socket, `7443844020022` a WE-MXGI, `DX07S016JA1R1500` top-mount. |
| 0.1.0 | 2026-10-28 | First draft: the 30 parts the boards carried on this date, taken from their symbol fields, all unverified, no LCSC or DigiKey numbers yet. |
