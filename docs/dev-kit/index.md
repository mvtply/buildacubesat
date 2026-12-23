# Dev Kit

Dev Kit v1 is a 2U CubeSat stack for the bench. It has four nodes – the electrical power system (EPS), two more small nodes and a large node – joined by the bacBus and held in the aluminum structure. With it you can build and flash Rocinante, the flight software, run the nodes together over CAN, and add boards of your own to the bus.

It is development hardware, not flight hardware. Its boards are in testing – they carry the {{ status("TESTING") }} label, and their open items are listed on each [board page](../reference/boards/index.md). The [product page]({{ links.devkit }}) has the price and availability. The [product sheet]({{ links.devkit_ps }}) sums up the kit for printing or sharing.

{{ placeholder("The assembled Dev Kit v1r1 on the bench", kind="Photo", ratio="16:9") }}

## What Is in the Stack

| Node | Board | Runs ([Node Classes](../architecture/node-classes.md)) |
| --- | --- | --- |
| EPS | [{{ boards["eps-main-board"].name }}](../reference/boards/eps-main-board.md) with a charger and a buck module, on a 2S2P pack of 18650 cells (it ships with dummies in their place) | Zephyr, with the Rocinante EPS firmware |
| Small node, twice | [{{ boards["mcu-micromod-carrier"].name }}](../reference/boards/mcu-micromod-carrier.md) with a MicroMod processor board | Zephyr |
| Large node | [{{ boards["sbc-cm5-carrier"].name }}](../reference/boards/sbc-cm5-carrier.md) with a Raspberry Pi Compute Module 5 | Linux and NASA F Prime |

The processor boards, the Compute Module and the cells are not in the box: see [Bring Your Own](bring-your-own.md).

## In This Section

- [In the Box](in-the-box.md) – every item of the kit, with its design files
- [Bring Your Own](bring-your-own.md) – what the kit needs and does not include
- [Safety](safety.md) – read before applying power
- [Assembly](assembly.md) – from parts to an assembled stack
- [Small Node](small-node.md) – getting started with the microcontroller nodes
- [Large Node](large-node.md) – getting started with the single-board computer
- [First Telemetry](first-telemetry.md) – the first data from the kit on your screen
- [Software Releases and Updates](software-updates.md) – which software belongs to the kit and how to update it
- [Next Steps](next-steps.md) – where to go from a working kit
