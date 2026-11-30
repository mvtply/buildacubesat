# bacBus

bacBus is the BAC interconnect standard: it connects the subsystems of a satellite board to board, using the M.2 Key-M form factor. The current version is v4r2.

## Two Buses

The architecture provides two largely identical and independent buses: bacBus A on the Ym side and bacBus B on the Yp side (see [Coordinate Frame](coordinate-frame.md)). They can serve redundancy, or one bus can be given to a separate job such as payload operations.

The boards available today support a single bacBus. Boards for both buses are planned.

## Interconnects

Boards stack at a pitch of 5 mm. An interconnect board bridges two neighboring boards and is named after the board-to-board spacing it bridges, from 20 mm to 55 mm in steps of 5 mm.

## Pinout and Design Files

The pinout, the interconnect designs and the revision history are in the [bacBus folder of bac-hardware]({{ links.bacbus }}). The [bacBus Pinout](../reference/bacbus-pinout.md) page will show the pinout on this site.
