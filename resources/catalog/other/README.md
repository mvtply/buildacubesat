# Other parts

`bac-other.csv` covers connectors, switches, LEDs, holders, spacers, crystals, discretes and the battery cell. Schematics identify each part by its exact `Manufacturer PN`. The CSV uses the [IC catalog columns and selection rules](../ics/README.md#2-how-to-use): one reference per function/footprint slot, explicit alternatives and flight candidates.

`verified=false` flags an unresolved MPN, pinout, polarity or declared-compatibility check; read the row notes before use. `qualification=accepted` records a project flight-use decision, not manufacturer qualification. Apply the stated acceptance conditions and development-only exclusions.

## Current use and open items

- Use exact supplier MPNs, including packaging. LCSC is preferred for dev assembly, but distributor/manual sourcing also exists; confirm the procurement route. Stock snapshots are not maintained here.
- `used_on` records actual fitment where established. Historical tags on alternatives need BOM confirmation and are not proof of interchangeability.
- Module socket 61300811821 and header 61300811121 are dev-only. Flight modules are soldered directly: the landing-pad sockets J401/J601 on the EPS main v2r4 carry `Build` = `dev`, so the flight BOM lists them as DNP. The module-side J1 headers (buck v2r3, charger v1r4) have no `Build` field yet.
- Mill-Max 0337: the DigiKey cut-tape code is recorded, but manufacturer datasheet and mounting-fit checks remain open against the holes tuned for the 0630 press-fit receptacle.
- Keystone 5136: confirm the drawing and exact ordering identity; LCSC C5506959 lists 5136TR rather than bulk 5136. Resolve the code/MPN mismatch before ordering.
- YE-to-Nidec DIP-switch land patterns and the three flight LED polarity/land-pattern comparisons remain unverified. The Nidec orderables and operating ranges have manufacturer sources.
- Confirm the CM5 M2/M2.5 spacer fitment and unverified dimensions. Confirm Samtec SMA and TTM coupler heights against their drawings.
- Verify the Epson-to-G8 crystal footprint, Geyer replacement ordering/geometry and controlled drawing for the legacy 9 pF crystal. Gain margins in notes are calculated assumptions, not startup measurements.
- Verify the TEWA thermistor curves and lead reach at the actual module mounting height. Preserve the bench finding that the shorter lead variant does not reach the pack when the module is on headers.
- Check remaining unverified rows and source references in the CSV. A catalog cleanup does not close hardware checks.

## Version history

| Version | Date | Change |
| :-- | :-- | :-- |
| 0.6.0 | 2026-11-11 | Introduction shortened, pointing to the ICs README rules; current checks gathered in "Current use and open items"; flight LED rows back to `verified` = `false` (polarity and land pattern); Mill-Max 0337 DigiKey cut-tape code; Nidec CHS and WR-PHD header manufacturer data; stock snapshots removed from the notes; `Build` field for the dev-only module sockets. |
| 0.5.2 | 2026-11-06 | Moved to `resources/catalog/other/` as `bac-other.csv` (ids unchanged); title "Other parts"; `qualification` `commercial` on the Mill-Max 0337 receptacle, the Samtec SMA and the TTM coupler (was empty); the footprint columns follow the library renames `Keystone-5136` (was `Snaptron-FB07`) and `Semitec-103AT-2`. |
| 0.5.1 | 2026-11-03 | `crystal-32k-3215-6pf`: Epson `X1A0001410006` (reference, LCSC C94673) and Geyer `12.87081` (drop-in alternative) for the EPS main v2r4 LSE; the `12.87180` notes say why v2r4 moved on. `eps-main-v2r4` added to `used_on` of `FTSH-105-01-F-D-RA-K` and `BAS116LT1G`. |
| 0.5.0 | 2026-11-03 | EPS v2r4 and module rows (unverified unless noted): DIP switches `switch-dip-1-hp` (YE `DSHP01TSGET`, Nidec `CHS-01TB` flight) and `switch-dip-2-hp` (YE `DSHP02TSGET`, Nidec `CHS-02TB` flight); module pin header `61300811121` (`conn-module-32p-header`, dev only); TEWA `TT6-10KC8-9-50` as `thermistor-10k-probe` reference and `TT6-10KC8-9-25` as `drop-in-behavior` alternative (verified on the v1r3 samples, leads too short on headers), both on the new `TEWA-TT6-10KC8-9` footprint. |
| 0.4.0 | 2026-10-30 | Lookup of 2026-10-30 applied: `SMA-J-P-H-RA-TH1` and `X3C22E3-03S` confirmed with DigiKey codes, the coupler's power rating at 2.4 GHz in its notes; the M2.5 spacer's wrong inner diameter removed. Mill-Max `0337-0-67-80-15-27-10-0` drafted (unverified) as the EPS v2r4 battery-contact receptacle; the `0630-0-15-15-30-27-10-0` becomes its first `alternative`. |
| 0.3.0 | 2026-10-30 | Drafted from the library (unverified): Samtec `SMA-J-P-H-RA-TH1` and TTM `X3C22E3-03S`, heights in their notes; the spacers' former symbol fields (thread, OD, ID, length) recorded in the notes, unchecked. |
| 0.2.2 | 2026-10-29 | USB-C `12402054M611A`: height (9.04 mm) moved from the symbol into the notes. |
| 0.2.1 | 2026-10-29 | Accepted for flight for now (EPS main v2r4): the 1 × 2 header `61300211021`, USB-C `12402054M611A`, crystals `12.87180` and `ECS-200-9-33B-CTP-TR`, diode `BAS116LT1G`, MOSFET `AONR21307`. |
| 0.2.0 | 2026-10-29 | Every row confirmed (lookup of 2026-10-28, Manuel's answers of 2026-10-29) except the new Keystone 5136, DigiKey cut-tape codes and datasheet links added; `accepted` on seven slots (M.2 Key M bacBus and Key E, USB-C 16P, SWD header, coin cell retainer, side tactile switch, M2.5 spacer); Snaptron FB07 replaced by Keystone 5136; flight rows for the white (ROHM `CSL1101WBDW1(C)`), green (Vishay `TLMG1100-GS15`) and amber (Vishay `TLMO1000-GS15`) LEDs; BAT60A removed (BAS116LT1G replaces it on the EPS); `61300811821` is a 1 × 8 socket, `7443844020022` a WE-MXGI, `DX07S016JA1R1500` top-mount. |
| 0.1.0 | 2026-10-28 | First draft: the 30 parts the boards carried on this date, taken from their symbol fields, all unverified, no LCSC or DigiKey numbers yet. |
