# Node Classes

A BAC satellite is a set of nodes on a shared bus. Rocinante sorts them into three classes by what they have to do, and each class runs the software that fits it.

| Class | Runs | Hardware | Used For |
| --- | --- | --- | --- |
| Small node | Zephyr | Small, energy-efficient microcontrollers on a MicroMod carrier, or on the board itself | Deterministic control of one subsystem; mainly always-on nodes such as the EPS, and sensor heads |
| Medium node | Zephyr and NASA F Prime | Larger microcontrollers on a MicroMod carrier | More demanding flight tasks such as fault detection, isolation and recovery (FDIR) and communications |
| Large node | Linux and NASA F Prime | Higher-capability computers such as the Raspberry Pi CM5 on its carrier | Payload computing; in the Dev Kit, the on-board computer |

Medium nodes are a planned class: no medium-node software exists yet.

Nodes do not all run the same framework. They meet at a shared protocol boundary, described under [Rocinante](rocinante.md).
