# CM5 MINIMA Respin
## 1. Deletions
- 1x USB-C
- HDMI
- IO:
    - SPI conn
    - I2C conn
    - Power LED
    - Env sensor
- PCI-E 3v3 buck converter

## 2. Changes
- Move CSI0 further left
- Extend M.2 to 2242
- Passives: 0402 -> 0603
- Horizontal USB-C conn
- ~~M3 solder nuts~~
- Switches -> jumper pads

## 3. Additions
- CSI1
- PicoBlade for ethernet (instead of RJ45)
- CAN controller/transceiver: MCP251863T-H/SS
- Power multiplexing
- 2 current sensors: INA260
- bacBus M.2 connectors: MDT350M01001VT
- IMU: BNO086