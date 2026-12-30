# Architecture

BAC is a platform of replaceable layers. A satellite is put together from boards and parts that each do one job and meet at defined interfaces:

- a **structure** of rails, end pieces and an EPS bay, with a PCB pitch of 5 mm;
- an **electrical power system** (EPS) with battery, charging, regulation, switching, monitoring and protection;
- **carrier boards**: MicroMod carriers for microcontroller nodes and a Raspberry Pi CM5 carrier for higher-level computing;
- **bacBus**, the board-to-board interconnect;
- **Rocinante**, the flight software that runs on the nodes;
- a **ground segment** for commanding and monitoring.

## In This Section

- [Node Classes](node-classes.md) – small, medium and large nodes and what runs on them
- [Rocinante](rocinante.md) – the flight software and how nodes talk to each other
- [bacBus](bacbus.md) – the interconnect standard
- [Coordinate Frame](coordinate-frame.md) – axes, faces and their names
- [Operating Modes](operating-modes.md)
- [Ground Segment](ground-segment.md)

Boards and parts move through their own revisions. For the current revision of anything named here, the repository and its release notes are the authority; the [Reference](../reference/index.md) section links to them.
