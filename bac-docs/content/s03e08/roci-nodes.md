## Rocinante Nodes

| | **Small node** | **Medium node** | **Large node** |
|---|---|---|---|
| **What it is** | MCU, lowe power, always-on | MCU, higher performance | Single board computer, payload |
| **Software stack** | Roci firmware on Zephyr RTOS | F Prime on Zephyr | F Prime on Yocto Linux |
| **Status** | Testing (EPS v2) | Upcoming | Work in progress (CM5 carrier) |
| **Platform in work** | STM32F405 | – | Raspberry Pi CM5 |
| **Future candidates** | TBD | STM32H7/U5/N6 | Zynq-7000, i.MX8M, Kria K26 |

All nodes communicate over the **CubeSat Space Protocol** on 2× redundant **CAN 2.0B**.