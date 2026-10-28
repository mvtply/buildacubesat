# bacBus v4r2

`bacBus` is a custom M.2-based Key-M interconnect standard used to connect subsystems within the **Build a CubeSat** (BAC) architecture.

The system is designed to have two largely identical and independent buses: **bacBus A** on the Ym side and **bacBus B** on the Yp side. The buses can be used for redundancy or for independent capabilities, such as dedicating an entire bus to payload operations. This adds flexibility to the architecture.

The currently available boards support a single bacBus only; future iterations will include dual-bacBus capable boards.

The BAC architecture supports a 5 mm PCB pitch. Interconnect boards are named according to the PCB-to-PCB spacing they bridge, from 15 mm to 50 mm in increments of 5 mm. The physical interconnect PCB is 2.5 mm shorter than its nominal spacing:

| Nominal spacing | Interconnect PCB                  | Physical length |
| --------------- | --------------------------------- | --------------- |
| 15 mm           | [15 mm v2r2](./interconnect/15mm) | 12.5 mm         |
| 20 mm           | [20 mm v2r2](./interconnect/20mm) | 17.5 mm         |
| 25 mm           | [25 mm v2r2](./interconnect/25mm) | 22.5 mm         |
| 30 mm           | [30 mm v2r2](./interconnect/30mm) | 27.5 mm         |
| 35 mm           | [35 mm v2r2](./interconnect/35mm) | 32.5 mm         |
| 40 mm           | [40 mm v2r2](./interconnect/40mm) | 37.5 mm         |
| 45 mm           | [45 mm v2r2](./interconnect/45mm) | 42.5 mm         |
| 50 mm           | [50 mm v2r2](./interconnect/50mm) | 47.5 mm         |

Longer lengths are possible (feel free to open an [issue](https://codeberg.org/buildacubesat-project/bac-hardware/issues)). KiCad projects for the currently available lengths are linked above; manufacturing files are available in the [releases tab](https://codeberg.org/buildacubesat-project/bac-hardware/releases).

To reach from the EPS to the first board on the Zm side, the 35 or 40 mm interconnects are adequate. Single-bacBus PCBs offer a passthrough on the unconnected side – the same can be implemented on custom boards or models. For PCB-to-PCB distances of less than 5 mm, the use of common board-to-board connectors is recommended (pin headers, mezzanine connectors). Search the [structure repo release section](https://codeberg.org/buildacubesat-project/bac-structure/releases) for "PCB", "Mezzanine" and "Module Volume" for starting points.

![bacBus Assembly Render](./bacbus-assembly-render.webp)

---

## Key Changes in v4

**Version 4** introduces a simplified and more robust system architecture with **CAN-based intra-satellite communication**, improved **power distribution**, and additional **system-wide control and safety signals**.

### Redundant CAN architecture

*   All intra-sat communication now uses **dual redundant CAN buses**
*   Legacy buses (I2C, SPI, etc.) have been removed from the interconnect
*   CAN routing has been optimized for node placement and signal integrity

### Improved power distribution

*   **VBAT is now exposed for power delivery**, not only voltage sensing
*   Improved routing for **power rails on the EPS**
*   Dedicated auxiliary 3.3 V rail support

### System-wide control signals

Several control and status signals were added to simplify system coordination:

*   `EPS_OK`: indicates EPS rails are enabled and nominal
*   `SAFE_MODE`: forces nodes into safe configuration
*   `3V3_AUX_EN`: enables auxiliary 3.3V rail
*   `HDRM_EN`: enables hold-down release mechanism deployment
*   `RF_EN`: enables RF subsystems
*   `PAYLOAD_EN`: enables payload subsystem

### Timing synchronization

*   `SYNC_PULSE` provides a **system-wide timing reference** for timestamp synchronization.

### Redundant deployment detection

*   A second deployment switch group `DEPLOY_SW_2` provides redundancy.

---

## Pinout v4r2

### Table

| Pin number | Pin name | Type | Bus domain | Notes |
| --- | --- | --- | --- | --- |
| 1 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_1_L</span> | Differential signal | per bus | Primary CAN bus 1, low |
| 2 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_1_H</span> | Differential signal | per bus | Primary CAN bus 1, high |
| 3, 4 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | Ground | shared | Return path |
| 5 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_2_L</span> | Differential signal | per bus | Secondary CAN bus 2, low |
| 6 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_2_H</span> | Differential signal | per bus | Secondary CAN bus 2, high |
| 7, 8 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | Ground | shared | Return path |
| 9 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">EPS_OK</span> | Flag / status | per bus | Main power rails status flag |
| 10 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">SYNC_PULSE</span> | Control / timing | shared | System-wide timestamp sync |
| 11 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">SAFE_MODE</span> | Flag / status | shared | System safe-mode control |
| 12 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">3V3_AUX_EN</span> | Control / power | per bus | Auxiliary 3.3V enable |
| 13 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">HDRM_EN</span> | Control / inhibit | shared | Hold-down release enable |
| 14 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">RF_EN</span> | Control / inhibit | shared | RF subsystem enable |
| 15 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">PAYLOAD_EN</span> | Control / payload | per bus | Payload power / enable control |
| 16-23 | <span style="background-color:#59c959; padding:4px 6px; border-radius:4px;">GPIO 1-8</span> | GPIO | per bus | User-defined |
| 24-29 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">3V3_MAIN</span> | Power | per bus | Main 3.3V rail |
| 30-34 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | Ground | shared | Return path |
| 35 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">3V3_AUX</span> | Power | shared | Auxiliary 3.3V rail |
| 36-37 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | Ground | shared | Return path |
| 38-41 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">VBAT</span> | Power | shared | Battery rail, exposed for power and sense |
| 42-43 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | Ground | shared | Return path |
| 44 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">RBF</span> | Flag / inhibit | shared | High: Remove-before-flight pin removed |
| 45 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">DEPLOY_SW_1</span> | Flag / inhibit | shared | High: Deployment switch group 1 open |
| 46 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">DEPLOY_SW_2</span> | Flag / inhibit | shared | High: Deployment switch group 2 open |
| 47-49 | <span style="background-color:#b0a7c9; padding:4px 6px; border-radius:4px;">RESERVED 1-3</span> | Reserved | per bus | Do not use |
| 50-57 | <span style="background-color:#59c959; padding:4px 6px; border-radius:4px;">GPIO 9-16</span> | GPIO | per bus | User-defined |
| 58-63 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | Ground | shared | Return path |
| 64-67 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">5V_MAIN</span> | Power | per bus | Main 5V rail |

### Diagram

![bacBus Assembly Render](./bacbus-v4r2-pinout.webp)

---

## Reference Files

The following files are provided to simplify hardware design using bacBus.

### Pinout definition

- [bacBus-v4r2-pinout.pdf](./bacBus-v4r2-pinout.pdf)
- [bacBus-v4r2-pinout.csv](./bacBus-v4r2-pinout.csv)

Contains the full pin definition including signal descriptions and electrical constraints.

### Pin-to-position lookup table

- [bacBus-v4r2-pin-lut.csv](./bacBus-v4r2-pin-lut.csv)

Provides mappings between:

- bacBus pin numbers
- connector pin number
- schematic net names
- hierarchical label names

This simplifies schematic integration and automated symbol generation.

### KiKit panel configuration

KiKit configuration for panelizing **bacBus interconnect boards**.

- [interconnect-panel-4x4-kikit-v1.7-conf.json](./interconnect-panel-4x4-kikit-v1.7-conf.json): Compatible with KiKit v1.7. Full width tab.
- [interconnect-panel-5x5-kikit-v1.8-conf.json](./interconnect-panel-5x5-kikit-v1.8-conf.json): Compatible with KiKit v1.8. Narrow tabs.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v4r2 | 2026-04-21 | Minor change for PCB layout: Switch CAN H and L. |
| v4r1 | 2026-03-11 | Initial v4 release with switch to CAN, deletion of I2C and SPI, new system level logic signals, user GPIOs and VBAT availability. |