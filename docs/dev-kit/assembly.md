# Assembly

{{ stub("the assembly of the kit, step by step, from the structure to the stacked boards, with fasteners and torques.") }}

Until then, the fastener lengths and torques are under [Structure Parts and Fasteners](../reference/structure.md), and the order of the stack is below.

## The Stack

{{ kit.kit }}, from the Zp end to the Zm end ([Coordinate Frame](../architecture/coordinate-frame.md)). The EPS bay sits in the middle; the boards on either side of it are held by four [PCB Holders 50 mm](in-the-box.md#printed-parts) each, and each pair of neighboring boards is joined on the bacBus by an interconnect.

| Section | Part | Joined to the Next by |
| --- | --- | --- |
| Zp end | End Frame | – |
| Zp end | Utility Breadboard | Interconnect 20 mm |
| Zp end | [{{ boards["mcu-micromod-carrier"].name }}](../reference/boards/mcu-micromod-carrier.md), small node 1 | Interconnect 20 mm |
| Zp end | [{{ boards["mcu-micromod-carrier"].name }}](../reference/boards/mcu-micromod-carrier.md), small node 2 | Interconnect 20 mm |
| Center | [{{ boards["eps-main-board"].name }}](../reference/boards/eps-main-board.md), with the [buck](../reference/boards/eps-buck-module.md) and [charger](../reference/boards/eps-charger-module.md) modules on it | Interconnect 40 mm, through the EPS bay |
| Center | EPS Bay with its inserts and standoffs, the [battery contact PCBs](../reference/boards/eps-battery-contact.md) and the cells (or the 18650 dummies) | – |
| Zm end | [{{ boards["sbc-cm5-carrier"].name }}](../reference/boards/sbc-cm5-carrier.md), the large node | Interconnect 20 mm |
| Zm end | Utility Breadboard | – |
| Zm end | End Plate | – |

At each Z end, four Deployment Switch Pocket Nut Inserts sit in the switch pockets of the rails and hold the nuts for the end piece, and a Handling Fixture 2U goes on the end.
