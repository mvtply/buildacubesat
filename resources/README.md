# Build a CubeSat: Hardware Design Resources

## KiCad Library
This contains a unified library of curated symbols, footprints, 3D models and KiCad blocks. Currently, there are only a few KiCad 9 schematic blocks available, but should become more populated with the switch to KiCad 10.
It's kept as up to date as possible, but if anything is wrong, obsolete, or missing, don't hesitate to [let me know](mailto:hello@buildacubesat.space).

## KiCad Templates
KiCad project template files for the most common boards. Currently includes the following:

- **Blank**: No edge cuts.
- **Z End Antenna**: Zm (nadir) or Zp (zenith) antenna development board for the End Frame for Deployable Antenna v1r2. See its [README](kicad-templates/z-end-antenna/README.md).

**Work in progress:**
- **PCB Main, single bacBus**: Main PCB for stacking with bacBus on the Xp side, pass-through on the Xm side. Mechanical connection: board clamps or holders.
- **PCB Main, double bacBus**: Main PCB with bacBus on both Xm and Xp sides. Mechanical connection: board clamps or holders.
- **PCB Daughter, rail mount**: Mezzanine PCB without bacBus, intended to connect to a Main PCB via pin headers or other means. Mechanical connection: board clamps or holders.
- **PCB Daughter, standoff mount**: Mezzanine PCB without bacBus, intended to connect to a main PCB via pin headers or other means. Mechanical connection: bolts to standoffs on main PCB.
- **EPS Main PCB**: PCB that sits atop the battery pack in the EPS bay. Dual bacBus connectors, 4 landing pads for modules (2 chargers, 2 voltage regulators). Mechanical connection: M3 bolts to EPS bay.
- **EPS Module PCB**: Stamp sized voltage regulator or charging module that go on top (or underneath) the EPS Main PCB. Mechanical connection: Soldering or pin headers.
- **Panel PCB**: Side panels for the Xm, Xp, Ym, Yp sides of the satellite. 0.5U size. Mechanical connection: M3 bolts to structure.

## Component Catalogs
Go-to parts for BAC boards, in `catalog/`. Each catalog is a CSV file – the source of truth, for scripts and BOM tooling – plus a README with the same data as tables and the rules for picking a part.

- **[Passives](catalog/passives/)**: Capacitors and resistors, one part per value, package and grade (dev and flight), with tolerance, ratings, KiCad footprint, MPN, LCSC and DigiKey numbers. The reasoning behind the choices is in `decisions.md`.
- **[ICs](catalog/ics/)**: Commonly used ICs, grouped by function and footprint. Each group lists the part fitted on the reference board, footprint-compatible alternatives – different behavior (such as the TCAN33x transceivers), automotive, enhanced-product or space grade – and the preferred flight candidate.
- **[Other](catalog/other/)**: Everything else that gets bought – connectors, switches, LEDs, holders, spacers, crystals, discretes – in the same columns as the ICs.

Schematics carry value and footprint, plus the manufacturer part number on everything that is not a passive; the dev and flight BOMs are resolved against these catalogs. See [Schematics and BOMs](../README.md#schematics-and-boms) in the main README.

## PCBWay Stackups
Stackup specifications for PCBWay 4- and 6-layer boards with 1 oz or 2 oz outer and 1 oz inner copper, as referenced in the board READMEs.
