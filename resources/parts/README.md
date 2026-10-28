# Parts

The third collection next to the passives and the ICs: connectors, switches, LEDs, holders, spacers, crystals, discretes and the battery cell – everything on a Build a CubeSat board that is neither a resistor or capacitor nor an IC, and that the schematic names by its `Manufacturer PN`. Same columns and the same rules as `ics/bac-ics.csv` (one `slot` per function and footprint, a `reference` row, `alternative` rows with `compat`, a `flight` row where one exists), so `bac-kicad-generate-artifacts` resolves them the same way. Rows with `verified` = `false` have not been confirmed against a manufacturer document yet.

## Version history

| Version | Date | Change |
| :-- | :-- | :-- |
| 0.1.0 | 2026-10-28 | First draft: the 30 parts the boards carried on this date, taken from their symbol fields, all unverified, no LCSC or DigiKey numbers yet. |
