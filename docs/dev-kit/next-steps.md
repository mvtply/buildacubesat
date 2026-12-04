# Next Steps

Once the stack sends telemetry, the kit is a base for your own work: a circuit on the bacBus, software for a node, a board of your own.

## A Circuit on the bacBus

The two Utility Breadboards in the stack bring the bacBus out to 2.54 mm pins: the power rails and every system signal the two-layer board can route. They are the quickest way to put a sensor, a radio module or a test circuit on the bus.

- The [bacBus Pinout](../reference/bacbus-pinout.md) says which pin carries what, and [bacBus](../architecture/bacbus.md) how the bus is meant to be used.
- The EPS switches the payload supply and the other control lines; a node asks it over CAN instead of switching them itself.
- If your circuit takes the place of a breadboard at the end of the stack, it takes over the CAN termination too ([Assembly](assembly.md#can-termination)).

## Software for a Node

- **Small nodes**: the two MCU carriers ship without firmware, so they are free for your own Zephyr application. The `small-node/` workspace of [bac-software]({{ repos.software.url }}) has the EPS firmware to start from, and the [EPS guide](https://codeberg.org/buildacubesat-project/bac-software/src/branch/main/small-node/docs/BAC-FSW-SUM-001.md) shows the build and flash steps.
- **Large node**: Rocinante on the CM5 is an F Prime deployment in `large-node/fprime/`; a new component sits next to the existing ones.
- **Between nodes**: messages go over CSP on CAN. Port numbers and node IDs are defined once in `shared/` of bac-software, so every node agrees on them ([CSP Ports and Node IDs](../reference/csp.md)).

## A Board of Your Own

- Start from the [README templates]({{ links.templates }}) and the boards in the [Hardware Index](../reference/hardware.md): they show the outline, the bacBus connectors and the way a board is documented.
- The PCB holders of the structure come in lengths from 10 to 100 mm, so a board can sit anywhere in the stack ([Structure Parts and Fasteners](../reference/structure.md)).
- [Conventions](../contributing/conventions.md) has the guides every BAC repository follows, and [Release Process](../contributing/release-process.md) how a board becomes a release.

## Share It

- Questions, ideas and results go to the [community]({{ links.discord }}) ([Community](../contributing/community.md)).
- Fixes and improvements go to the repositories as issues and pull requests ([Contributing](../contributing/index.md)). A module of your own can live in your own repository and still meet the interfaces.

## Stay Up to Date

- [Software Releases and Updates](software-updates.md) says which release belongs to the kit and how to update each node.
- The [board pages](../reference/boards/index.md) always show the newest release summary of each board, and the [Roadmap](../roadmap.md) what comes next.
