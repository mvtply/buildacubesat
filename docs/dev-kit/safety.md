# Safety

Read this page before you fit the cells or apply power. The kit is development hardware: its boards are in testing, and a fault on the bench is part of what it is for. The points below keep such a fault small.

## The Bypasses

!!! danger "Never Close JP401"
    The battery bypass JP401 (BAT BYPASS, on the EPS main board) connects the USB-C input straight to the pack. With cells fitted and a 12 V supply, that puts 12 V onto the 2S cells.

    It also stays open whenever the charger module is fitted, even without cells: 12 V would exceed the 11 V absolute maximum of the charger's battery pin. The kit ships with the charger module, so on the kit JP401 always stays open.

The undervoltage lockout bypass SW101 (UVLO BYPASS, on the EPS main board) ships ON. Without cells the board does not start unless the lockout is bypassed, so leave SW101 ON to [run without batteries](assembly.md#run-without-batteries). **Switch SW101 OFF once real cells are fitted.** With it ON the lockout never trips, and the EPS keeps drawing from an empty pack ([EPS Main Board README, Section 11.4]({{ repos.hardware.url }}/src/branch/main/eps/main-board#114-uvlo-u303-tps3842a010)).

## Lithium Cells

The pack holds four 18650 Li-ion cells, about 50 Wh. Treat it like any loose lithium pack.

!!! warning "Charging"
    Charge only through the charger module on the EPS, from the 12 V USB-C supply, and never unattended. Charge on a surface that does not burn, or in a fireproof bag.

- **Use matched cells.** Four LG INR18650 MJ1 from one batch, at the same voltage (within 0.05 V) when you fit them. The pack has no cell balancing, so cells that start apart stay apart.
- **Check the polarity** of every cell before you close the EPS bay; [Assembly](assembly.md) shows the orientation.
- **Stop at the first sign of trouble.** A cell that gets warm while resting, swells, smells or leaks comes out and is recycled, not used again.
- **Charge with the deployment switches released.** While they are held, the charge current takes a path through a diode of the load switch ([EPS Main Board README, Section 14]({{ repos.hardware.url }}/src/branch/main/eps/main-board#14-known-limitations--design-decisions)).
- **Never close the battery bypass (JP401)**, and switch SW101 OFF once the cells are in ([The Bypasses](#the-bypasses)).
- **Take the cells out for storage.** The EPS draws a small current from the pack even when it is off (up to about 0.25 mA), and cells keep best at about half charge (3.6 to 3.8 V each). Store them in a fireproof container, with the terminals covered.
- **Do not short the cells.** Keep tools and loose fasteners away from the open EPS bay, and cover the terminals of loose cells.

## The Inhibits

The EPS main board ships with two jumpers fitted, RBF (JP101) and DEPLOY (JP102), as the silkscreen names them. Both sit on the Xm side of the board; DEPLOY is the lower one, toward Ym. They do on the bench what the remove-before-flight pin and the deployment switches do on a satellite: with them fitted, the EPS cannot start and the pack stays disconnected from the stack. Leave them in until the stack is assembled and you are ready to power it, and put them back before you open it again.

{{ placeholder("The RBF and DEPLOY jumpers on the EPS main board, fitted", kind="Photo", ratio="16:9") }}

## Electrostatic Discharge

Hold boards by their edges, work on an antistatic mat with a wrist strap, and keep boards that are not in the stack in antistatic bags.

## Power and Heat

- **Power off before you add or remove a board on the bacBus**, and before you plug or unplug an interconnect.
- **Fit the heat sink on the CM5.** A bare CM5 under full load reached 85 to 87 °C on the carrier ([CM5 Carrier README, Section 12]({{ repos.hardware.url }}/src/branch/main/sbc/cm5-carrier-board#12-known-limitations--design-decisions)).
- **Use rechargeable RTC cells only** (Seiko MS621T). The boards charge the backup cell, and a non-rechargeable cell must not be charged.
- **One fault at a time.** If something gets hot or a supply limits, remove power first and look second.
