# Build a CubeSat – Hardware Design Resources

## KiCad Library
A unified library of curated symbols, footprints, 3D models and KiCad 10 design blocks (bacBus connectors, CAN controllers and transceivers, FRAM, RTC, current sensor).
It's kept as up to date as possible, but if anything is wrong, obsolete, or missing, don't hesitate to [let me know](mailto:hello@buildacubesat.space).

## KiCad Templates
KiCad project template files for the most common boards. Currently includes the following:

- **Blank**: 85 mm × 85 mm board on the PCB v3r1 edge cuts, with the BAC worksheet and the PCBWay 6-layer stackup. The schematic has a connector sheet with all four bacBus v4r2 connectors (A1 and A2 on the Ym side, B1 and B2 on the Yp side).
- **Z-End Antenna**: Zm (nadir) or Zp (zenith) antenna development board for the End Frame for Antenna v1r2. See its [README](kicad-templates/z-end-antenna/README.md).

**Work in progress:**
- **PCB Main, single bacBus**: Main PCB for stacking with bacBus A on the Ym side, pass-through on the Yp side. Mechanical connection: board clamps or holders.
- **PCB Main, double bacBus**: Main PCB with bacBus A on the Ym side and bacBus B on the Yp side. Mechanical connection: board clamps or holders.
- **PCB Daughter, rail mount**: Mezzanine PCB without bacBus, intended to connect to a Main PCB via pin headers or other means. Mechanical connection: board clamps or holders.
- **PCB Daughter, standoff mount**: Mezzanine PCB without bacBus, intended to connect to a main PCB via pin headers or other means. Mechanical connection: bolts to standoffs on main PCB.
- **EPS Main PCB**: PCB that sits atop the battery pack in the EPS bay. bacBus A on the Ym side, pass-through on the Yp side, landing pads for one charger and one voltage regulator module. Mechanical connection: M3 bolts to EPS bay.
- **EPS Module PCB**: 25.4 mm × 25.4 mm voltage regulator or charger module that goes on top of the EPS Main PCB. Mechanical connection: pin headers, or soldered via the castellated edges.
- **Panel PCB**: Side panels for the Xm, Xp, Ym and Yp sides of the satellite, in fixed sizes from 1U to 4U (redesign due 2Q27). Mechanical connection: M3 bolts to structure.

## Component Catalogs
Go-to parts for BAC boards, in `catalog/`. Each catalog is a CSV file – the source of truth, for scripts and BOM tooling – plus a README with the same data as tables and the rules for picking a part.

- **[Passives](catalog/passives/)**: Capacitors and resistors, one part per value, package and grade (dev and flight), with tolerance, ratings, KiCad footprint, MPN, LCSC and DigiKey numbers. The reasoning behind the choices is in `decisions.md`.
- **[ICs](catalog/ics/)**: Commonly used ICs, grouped by function and footprint. Each group lists the part fitted on the reference board, footprint-compatible alternatives – different behavior (such as the TCAN33x transceivers), automotive, enhanced-product or space grade – and the preferred flight candidate.
- **[Other](catalog/other/)**: Everything else that gets bought – connectors, switches, LEDs, holders, spacers, crystals, discretes – in the same columns as the ICs.

Schematics carry value and footprint, plus the manufacturer part number on everything that is not a passive; the dev and flight BOMs are resolved against these catalogs. See [Schematics and BOMs](../README.md#schematics-and-boms) in the main README.

## PCBWay Stackups
Stackup specifications for PCBWay 4- and 6-layer boards with 1 oz or 2 oz outer and 1 oz inner copper, as referenced in the board READMEs.
