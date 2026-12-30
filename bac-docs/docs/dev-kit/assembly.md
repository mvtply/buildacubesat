# Assembly

!!! note "Step-by-Step Pictures Follow"
    The full sequence, with a picture for each step, comes with renders of the assembled kit. This page already has the order of the stack, every joint with its fasteners, and the steps for the EPS bay.

The kit ships assembled, with the 18650 dummies in the EPS bay. To fit the processor boards and the CM5, take their carrier out of the stack, fit the board to it ([Small Node](small-node.md#the-mcu-carriers), [Large Node](large-node.md#fit-the-cm5)) and put the carrier back; this page shows how the stack comes apart and goes back together. Before you start, read [Safety](safety.md). The torques are under [Structure Parts and Fasteners](../reference/structure.md).

## The Stack

{{ kit.kit }}, from the Zp end to the Zm end ([Coordinate Frame](../architecture/coordinate-frame.md)). The EPS bay sits in the middle; the boards on either side of it are held by four self-tapping [PCB Holders 50 mm](in-the-box.md#printed-parts) each, and each pair of neighboring boards is joined on the bacBus by an interconnect.

| Section | Part | Joined to the Next by |
| --- | --- | --- |
| Zp end | End Frame | – |
| Zp end | Utility Breadboard | Interconnect 20 mm |
| Zp end | [{{ boards["mcu-micromod-carrier"].name }}](../reference/boards/mcu-micromod-carrier.md), small node 1 | Interconnect 20 mm |
| Zp end | [{{ boards["mcu-micromod-carrier"].name }}](../reference/boards/mcu-micromod-carrier.md), small node 2 | Interconnect 25 mm |
| Center | [{{ boards["eps-main-board"].name }}](../reference/boards/eps-main-board.md), with the [buck](../reference/boards/eps-buck-module.md) and [charger](../reference/boards/eps-charger-module.md) modules on it | Interconnect 45 mm, through the EPS bay |
| Center | EPS Bay with its inserts and standoffs, the [battery contact PCBs](../reference/boards/eps-battery-contact.md) and the cells (or the 18650 dummies) | – |
| Zm end | [{{ boards["sbc-cm5-carrier"].name }}](../reference/boards/sbc-cm5-carrier.md), the large node | Interconnect 20 mm |
| Zm end | Utility Breadboard | – |
| Zm end | End Plate | – |

{{ placeholder("The whole stack from the side, Zp at the top, every part named", ratio="3:4") }}

## CAN Termination

Each CAN bus needs a termination at its two ends and nowhere else. In the kit, the two Utility Breadboards at the ends of the stack carry it: one 120 Ω through-hole resistor for each CAN bus on each breadboard, fitted before the kit ships. Every other board ships with its split termination open.

If you take a breadboard out, the board that becomes the end of the stack has to terminate instead: close both gaps of its split-termination jumpers, JP901 and JP1001 on the EPS main board or an MCU carrier, JP1001 and JP1002 on the CM5 carrier.

## Board Orientation

Every board in the stack faces its top side (F.Cu, the top copper layer in KiCad) toward Zp wherever it can, whether or not it has bacBus connectors; the side panels and the bacBus interconnects are not part of this rule. On the boards that have bacBus connectors, the connectors then line up from board to board, and the interconnects fit.

{{ placeholder("One board seen from Zp, with its top side and the bacBus A and B edges marked", ratio="16:9") }}

## Joints and Fasteners

| Joint | Bolt | Washer | Nut | Per Kit |
| --- | --- | --- | --- | ---: |
| Rail to EPS bay, through hole | M3 × 14 | Outside and inside | Inside the bay | 8 |
| Rail to EPS bay, tapped hole | M3 × 10 | Outside | – | 4 |
| Rail to PCB holder | M3 × 14 | Outside | – (the bolt cuts its own thread in the holder) | 16 |
| End frame and end plate to rail, from the inside into a tapped hole in the rail | M3 × 14 | Under the head | – | 8 |
| EPS main board through the standoffs and inserts to the EPS bay | M3 × 30 | Under the head | In the hex pocket of the bay | 4 |
| Processor board, function board, M.2 card | M2.5 × 5 | Under the head | Solder nut on the board | 7 |

The kit has spares of every M3 part; see [In the Box](in-the-box.md#fasteners).

For work on the bench, the kit's eight [PCB Holder Clips](in-the-box.md#printed-parts) hold a self-tapping PCB holder on its rail without a bolt: the clip goes through the rail hole and snaps onto the lips of the rail. The clips are not for vibration or flight.

## Rails and the EPS Bay

Each corner of the EPS bay has, from Zp to Zm: a through hole, an alignment shim slot across a pin hole, a tapped hole, a second shim slot across a pin hole, and a second through hole. The pin holes are not used. The brass shims from the kit set the rail's position while it is fixed; do one corner at a time.

{{ placeholder("One corner of the EPS bay: through hole, shim slot, tapped hole, shim slot, through hole", ratio="16:9") }}

1. Put two alignment shims into the two slots of the corner.
2. Hold the rail against the corner, on the shims.
3. Fix it with the M3 × 10 into the tapped hole, washer under the head.
4. Fit the Zm through hole: M3 × 14 with a washer outside, a washer and a nut inside the bay.
5. Pull the shims out.
6. When all four rails are on, put the battery pack into the EPS bay, with the 18650 dummies as shipped ([The Battery Pack](#the-battery-pack)). The steps for real cells are not written yet; until they are, do not fit cells.
7. Fit the Zp through hole of each corner like the Zm one.

## The Battery Pack

The kit ships with the pack in the EPS bay, built with four 18650 dummies instead of cells. Either keep them and run the kit without batteries, or fit real cells.

### Run Without Batteries

Keep the pack as shipped: there is nothing to take apart. The stack runs from the USB-C supply alone ([Bring Your Own](bring-your-own.md#power-supply)). On the EPS main board of the kit this is not yet tested with the full stack, CM5 included: it worked on the previous revision, and the EPS bring-up checks it. Leave the undervoltage lockout bypass SW101 (UVLO BYPASS) ON and the battery bypass JP401 open, both as shipped: without cells the board does not start with SW101 OFF ([Safety](safety.md#the-bypasses)).

!!! danger "Never Close JP401"
    Keep JP401 open, also without cells. With the kit's charger module fitted, a closed JP401 puts 12 V from the USB-C supply onto the charger's battery pin, above its 11 V maximum ([Safety](safety.md#the-bypasses)).

### Fit Real Cells

!!! danger "Never Close JP401"
    With cells fitted, a closed JP401 puts 12 V from the USB-C supply straight onto the 2S cells ([Safety](safety.md#the-bypasses)).

Once the cells are in, switch SW101 (UVLO BYPASS) OFF. It ships ON so the kit runs without batteries; left ON, the lockout never trips and the EPS keeps drawing from an empty pack.

!!! warning "Not Written Yet"
    The steps for the battery pack are being written. Until they are on this page, do not fit cells.

{{ placeholder("The two ends of the pack: EPS bay inserts in pairs, a battery contact PCB in each") }}

{{ placeholder("The cells standing in one end, polarity matched to the silkscreen") }}

{{ placeholder("The pack lifted into the EPS bay") }}

{{ placeholder("Standoffs, EPS main board and four M3 x 30 bolts closing the bay") }}
