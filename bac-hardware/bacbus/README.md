# bacBus v4r2

`bacBus` is a custom M.2-based Key-M interconnect standard used to connect subsystems within the **Build a CubeSat** (BAC) architecture.

The system is designed to have two largely identical and independent buses: **bacBus A** on the Ym side and **bacBus B** on the Yp side. The buses can be used for redundancy or for independent capabilities, such as dedicating an entire bus to payload operations. This adds flexibility to the architecture.

The currently available boards support a single bacBus only; future iterations will include dual-bacBus capable boards.

The BAC architecture supports a 5 mm PCB pitch. Interconnect boards are named according to the PCB-to-PCB spacing they bridge, from 20 mm to 55 mm in increments of 5 mm. The physical interconnect PCB is 7.5 mm shorter than its nominal spacing:

| Nominal spacing | Interconnect PCB                  | Physical length |
| --------------- | --------------------------------- | --------------- |
| 20 mm           | [20 mm v2r3](./interconnect/20mm) | 12.5 mm         |
| 25 mm           | [25 mm v2r3](./interconnect/25mm) | 17.5 mm         |
| 30 mm           | [30 mm v2r3](./interconnect/30mm) | 22.5 mm         |
| 35 mm           | [35 mm v2r3](./interconnect/35mm) | 27.5 mm         |
| 40 mm           | [40 mm v2r3](./interconnect/40mm) | 32.5 mm         |
| 45 mm           | [45 mm v2r3](./interconnect/45mm) | 37.5 mm         |
| 50 mm           | [50 mm v2r3](./interconnect/50mm) | 42.5 mm         |
| 55 mm           | [55 mm v2r3](./interconnect/55mm) | 47.5 mm         |

Longer lengths are possible (feel free to open an [issue](https://codeberg.org/buildacubesat-project/bac-hardware/issues)). KiCad projects for the currently available lengths are linked above; manufacturing files are available in the [releases tab](https://codeberg.org/buildacubesat-project/bac-hardware/releases).

To reach from the EPS to the first board on the Zm side, the 40 or 45 mm interconnects are adequate. Single-bacBus PCBs offer a passthrough on the unconnected side – the same can be implemented on custom boards or models. For PCB-to-PCB distances of less than 5 mm, the use of common board-to-board connectors is recommended (pin headers, mezzanine connectors). Search the [structure repo release section](https://codeberg.org/buildacubesat-project/bac-structure/releases) for "PCB", "Mezzanine" and "Module Volume" for starting points.

![bacBus Assembly Render](./bacbus-assembly-render.webp)

---

## Key Changes in v4

**Version 4** introduces a simplified and more robust system architecture with **CAN-based intra-satellite communication**, improved **power distribution**, and additional **system-wide control and safety signals**.

### Redundant CAN Architecture

*   All intra-sat communication now uses **dual redundant CAN buses**
*   Legacy buses (I2C, SPI, etc.) have been removed from the interconnect
*   CAN routing has been optimized for node placement and signal integrity

### Improved Power Distribution

*   **VBAT is now exposed for power delivery**, not only voltage sensing
*   Improved routing for **power rails on the EPS**
*   Dedicated backup 3.3 V rail support

### System-wide Control Signals

Several control and status signals were added to simplify system coordination:

*   `EPS_OK`: indicates EPS rails are enabled and nominal
*   `SAFE_MODE`: forces nodes into safe configuration
*   `3V3_BKP_EN`: enables backup 3.3V rail
*   `HDRM_EN`: enables hold-down release mechanism deployment
*   `RF_EN`: enables RF subsystems
*   `PAYLOAD_EN`: enables payload subsystem

### Timing Synchronization

*   `SYNC_PULSE` provides a **system-wide timing reference** for timestamp synchronization.

### Redundant Deployment Detection

*   A second deployment switch group `DEPLOY_SW_2` provides redundancy.

---

## Pinout v4r2

### Table

<!-- --8<-- [start:pinout-table] -->
| Pin number | Pin name | Board net (bacBus A) | Type | Bus domain | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_1_L</span> | `A_CAN_1_N` | Differential signal | per bus | Primary CAN bus 1, low |
| 2 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_1_H</span> | `A_CAN_1_P` | Differential signal | per bus | Primary CAN bus 1, high |
| 3, 4 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | `GND` | Ground | shared | Return path |
| 5 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_2_L</span> | `A_CAN_2_N` | Differential signal | per bus | Secondary CAN bus 2, low |
| 6 | <span style="background-color:#6f8fbf; padding:4px 6px; border-radius:4px;">CAN_2_H</span> | `A_CAN_2_P` | Differential signal | per bus | Secondary CAN bus 2, high |
| 7, 8 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | `GND` | Ground | shared | Return path |
| 9 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">EPS_OK</span> | `A_EPS_OK` | Flag / status | per bus | Main power rails status flag |
| 10 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">SYNC_PULSE</span> | `SYNC_PULSE` | Control / timing | shared | System-wide timestamp sync |
| 11 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">SAFE_MODE</span> | `SAFE_MODE` | Flag / status | shared | System safe-mode control |
| 12 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">3V3_BKP_EN</span> | `A_3V3_BKP_EN` | Control / power | per bus | Backup 3.3V enable |
| 13 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">HDRM_EN</span> | `HDRM_EN` | Control / inhibit | shared | Hold-down release enable |
| 14 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">RF_EN</span> | `RF_EN` | Control / inhibit | shared | RF subsystem enable |
| 15 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">PAYLOAD_EN</span> | `A_PAYLOAD_EN` | Control / payload | per bus | Payload power / enable control |
| 16-23 | <span style="background-color:#59c959; padding:4px 6px; border-radius:4px;">GPIO 1-8</span> | `A_GPIO_1` to `A_GPIO_8` | GPIO | per bus | User-defined |
| 24-29 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">3V3_MAIN</span> | `A_VREG_3V3` | Power | per bus | Main 3.3V rail |
| 30-34 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | `GND` | Ground | shared | Return path |
| 35 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">3V3_BKP</span> | `3V3_BKP` | Power | shared | Backup 3.3V rail |
| 36-37 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | `GND` | Ground | shared | Return path |
| 38-41 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">VBAT</span> | `VBAT` | Power | shared | Battery rail, exposed for power and sense |
| 42-43 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | `GND` | Ground | shared | Return path |
| 44 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">RBF</span> | `RBF` | Flag / inhibit | shared | High: Remove-before-flight pin removed |
| 45 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">DEPLOY_SW_1</span> | `DEPLOY_SW_1` | Flag / inhibit | shared | High: Deployment switch group 1 open |
| 46 | <span style="background-color:#bfa34a; padding:4px 6px; border-radius:4px;">DEPLOY_SW_2</span> | `DEPLOY_SW_2` | Flag / inhibit | shared | High: Deployment switch group 2 open |
| 47-49 | <span style="background-color:#b0a7c9; padding:4px 6px; border-radius:4px;">RESERVED 1-3</span> | `A_RESERVED_1` to `A_RESERVED_3` | Reserved | per bus | Do not use |
| 50-57 | <span style="background-color:#59c959; padding:4px 6px; border-radius:4px;">GPIO 9-16</span> | `A_GPIO_9` to `A_GPIO_16` | GPIO | per bus | User-defined |
| 58-63 | <span style="background-color:#9e9e9e; padding:4px 6px; border-radius:4px;">GND</span> | `GND` | Ground | shared | Return path |
| 64-67 | <span style="background-color:#c96b6b; padding:4px 6px; border-radius:4px;">5V_MAIN</span> | `A_VREG_5V` | Power | per bus | Main 5V rail |

Board nets are the names the BAC boards use on their root sheet. bacBus B uses the same names with the `B_` prefix; lines without a prefix are shared between both buses. The connector sheets label 3V3_MAIN and 5V_MAIN as `A_3V3_MAIN` and `A_5V_MAIN`, and the root sheet connects them to the regulator nets `A_VREG_3V3` and `A_VREG_5V`.

**Connector position 75**: the pin numbers above are bacBus pins; the [pin-to-position lookup table](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/bacbus#pin-to-position-lookup-table) maps them to connector positions, which differ between the Zp connector and the mirrored Zm connector. On the Zp connector, position 75 is GND. On the Zm connector it has no counterpart, and the boards and interconnects tie it to 5V_MAIN instead, so 5V_MAIN has 4 contacts on the Zp connector and 5 on the Zm connector.
<!-- --8<-- [end:pinout-table] -->

---

## Reference Files

The following files are provided to simplify hardware design using bacBus.

### Pinout Definition

- [bacbus-v4r2-pinout.csv](./bacbus-v4r2-pinout.csv)

Contains the full pin definition including signal descriptions and electrical constraints.

### Pin-to-position Lookup Table

- [bacbus-v4r2-pin-lut.csv](./bacbus-v4r2-pin-lut.csv)

Provides mappings between:

- bacBus pin numbers
- connector pin number
- schematic net names
- hierarchical label names

This simplifies schematic integration and automated symbol generation.

### KiKit Panel Configuration

KiKit configuration for panelizing **bacBus interconnect boards**.

- [interconnect-panel-4x4-kikit-v1.7-conf.json](./interconnect-panel-4x4-kikit-v1.7-conf.json): Compatible with KiKit v1.7. Full width tab.
- [interconnect-panel-5x5-kikit-v1.8-conf.json](./interconnect-panel-5x5-kikit-v1.8-conf.json): Compatible with KiKit v1.8. Narrow tabs.

## Revision History

| Version | Date | Summary |
|---|---|---|
| v4r2 | 2026-04-21 | Minor change for PCB layout: Switch CAN H and L. |
| v4r1 | 2026-03-11 | Initial v4 release with switch to CAN, deletion of I2C and SPI, new system level logic signals, user GPIOs and VBAT availability. |

## Contributing

Contributions are welcome – see [CONTRIBUTING.md](../CONTRIBUTING.md) for the workflow and the sign-off every commit needs. Everyone in BAC's spaces follows the [BAC Code of Conduct](https://bac.page/conduct).
