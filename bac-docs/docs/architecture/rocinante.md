# Rocinante

Rocinante – Roci for short – is the BAC flight software. It lives in [bac-software]({{ repos.software.url }}) and has three parts:

- the firmware for the microcontroller nodes;
- the flight software for the single-board computer;
- the shared protocol definitions both sides are built against.

## How Nodes Talk

The main transport between nodes is CSP over CAN. On top of it, BAC defines services for heartbeat, housekeeping, time, commands, parameters and alerts. Port numbers, node IDs and message layouts are defined once, in the shared part of the repository, and both sides build against that one definition. The [CSP Ports and Node IDs](../reference/csp.md) page will list them.

## Where the Details Are

Component versions, packet layouts and the state of each implementation belong to the software design documents and the source in [bac-software]({{ repos.software.url }}), not to this page.

{{ stub("an overview of the Rocinante services and of what runs on each node of the Dev Kit.") }}
