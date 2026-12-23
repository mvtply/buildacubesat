# Bring Your Own

The kit leaves out the parts that you may already have, that come in variants, or that cannot be shipped with it: the cells, the computers and the power supply. This page lists them with the variants that work.

## Needed

| What | Quantity | Which | Why |
| --- | --- | --- | --- |
| USB-C power supply | 1 | USB Power Delivery, offers 12 V at 3 A or more (36 W and up) – the label lists `12V⎓3A` | Runs the stack from the EPS, and charges the cells once they are fitted; with the 18650 dummies in, as shipped, it runs the stack alone ([Run Without Batteries](assembly.md#run-without-batteries)) |
| USB-C cable | 1 | USB-C to USB-C, rated for 3 A | For the power supply |
| Raspberry Pi Compute Module 5 | 1 | Any variant with eMMC; Wi-Fi recommended | The large node |
| CM5 heat sink | 1 | The official Raspberry Pi CM5 heat sink, with its nylon washers and bolts | The CM5 runs hot without one, and its bolts hold the CM5 on the carrier ([Large Node](large-node.md#fit-the-cm5)) |
| MicroMod processor board | 2 | SparkFun MicroMod STM32 Processor (STM32F405) | One per small node |
| SWD debug probe | 1 | Any probe with the 10-pin, 1.27 mm Cortex debug connector; an ST-LINK V3MINIE is used in testing | Flashing and debugging the microcontrollers |
| USB-C data cables | 1 or more | USB-C to your computer | The console of each node, and flashing the CM5 |
| Computer | 1 | Linux; Ubuntu 24.04 is tested | Building and flashing the software |

### Power Supply

The EPS asks the supply for 12 V at about 2.75 A ([EPS Main Board README, Section 11.13]({{ repos.hardware.url }}/src/branch/main/eps/main-board#1113-usb-c-pd-u1103-husb238)). The charger module charges the pack only from that 12 V input. 12 V is an optional level in USB Power Delivery: many supplies offer 5, 9, 15 and 20 V and skip it, so check the label before you buy.

### Compute Module 5

The SD card interface is not routed on the carrier, so the CM5 needs its eMMC. A CM5 Lite works only when it boots from an NVMe card in the carrier's M.2 slot, which the kit's software does not set up. The CM5 used in development has 4 GB of RAM and 16 GB of eMMC; variants with less RAM are not tested yet. Wi-Fi gives you a network connection to the large node without a cable.

### Processor Boards

The SparkFun MicroMod STM32 Processor is the only processor board the Rocinante firmware supports at first. The carrier is also wired for the Teensy MicroMod and the SparkFun MicroMod nRF52840, and they should work, but they are not tested. Function boards are optional; none is needed for the kit.

{{ placeholder("What you add: a 12 V USB-C PD supply, a CM5 with its heat sink, two MicroMod processor boards", kind="Photo", ratio="16:9") }}

## Recommended

- A multimeter.
- An antistatic mat and wrist strap.
- A fireproof bag or box for charging and storing the cells.
- A small torque screwdriver for M2.5 and M3, for the torques under [Structure Parts and Fasteners](../reference/structure.md).
- An external Wi-Fi antenna with a U.FL plug for the CM5, such as the Raspberry Pi Antenna Kit, if Wi-Fi drops packets where you use the kit. The CM5's own antenna is the default and serves on the bench ([Large Node](large-node.md#wi-fi-antenna)).

## Optional

- Four 18650 Li-ion cells, LG INR18650 MJ1, unprotected, flat top, from one batch, for the 2S2P pack of the EPS: the charger is set up for this cell, and the battery contact PCBs for its size. The kit runs without them ([Run Without Batteries](assembly.md#run-without-batteries)); the steps to fit them are still being written ([Fit Real Cells](assembly.md#fit-real-cells)).
- RTC backup cells, Seiko MS621T (rechargeable), for the holders on the EPS main board, the MCU carriers and the CM5 carrier. No board ships with one. Without a cell the clocks run while the board has power and start over after a power cycle. Fit only rechargeable cells: the boards charge them.
- An Ethernet cable from Molex PicoBlade to RJ45 (Botblox sells one) for the CM5 carrier's Ethernet port J401: a steadier link to the large node than Wi-Fi. The carrier has no magnetics; the port at the RJ45 end provides them.
- A USB-CAN adapter (a CANable 2.0 is tested), only to talk to the EPS over CAN without the CM5, as in the EPS bring-up guide. The kit does not need one: the CM5 carrier has its own CAN controllers.
- An NVMe card (M.2 2230 to 2260) for the CM5 carrier.
- MicroMod function boards and Raspberry Pi cameras for your own payloads.
