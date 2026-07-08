---
title: Rocinante Stack – Dev Kit v1 · PoC
markmap:
  initialExpandLevel: 1
  colorFreezeLevel: 2
---

# Roci PoC

## ![](assets/rpi-24px.webp) **CM5 Carrier v2: OBC**</br>large node, CSP address 1
### ![](assets/yocto-24px.webp) Yocto Linux
#### ![](assets/fprime-24px.webp) NASA F Prime
- CspBridge: CSP ↔ F Prime
- HkCollector: INA228 · BNO086 IMU
- CamCapture: dual cameras
- C&DH + CCSDS comms
- FileUplink / FileDownlink · DataProducts
- Ground system: GDS / YAMCS

## ![](assets/st-24px.webp) **EPS v2: Power Authority**</br>small node, CSP address 4
### ![](assets/st-24px.webp) STM32F405
#### ![](assets/zephyr-24px.webp) Roci EPS firmware on Zephyr
- Power rails: PGOOD-gated startup
- Charger: BQ25306
- Sensors: TMP1075 · 3x INA228 · ADS1115
- NOMINAL / SAFE state machine
- Autonomous FDIR: rail-loss recovery
- External watchdog: TPS3813K33
- RTC + time distribution

## ![](assets/st-24px.webp) **MCU Carrier v2 1**</br>small node, CSP address 2
### ![](assets/sparkfun-24px.webp) Processor board
#### ![](assets/st-24px.webp) STM32F405
##### ![](assets/zephyr-24px.webp) Roci firmware
[comment]: #### Other MCUs with Zephyr support
[comment]: - ESP32
[comment]: - Teensy
[comment]: - nRF52840
[comment]: - RP2040
[comment]: - STM32WB5MMG
[comment]: - nRF9151
### ![](assets/sparkfun-24px.webp) Function board
- LoRa
- GPS
- LTE

## ![](assets/st-24px.webp) **MCU Carrier v2 2**</br>small node, CSP address 3
### ![](assets/sparkfun-24px.webp) Processor board
#### ![](assets/st-24px.webp) STM32F405
##### ![](assets/zephyr-24px.webp) Roci firmware on Zephyr
[comment]: #### Other MCUs with Zephyr support
[comment]: - ESP32
[comment]: - Teensy
[comment]: - nRF52840
[comment]: - RP2040
[comment]: - STM32WB5MMG
[comment]: - nRF9151
### ![](assets/sparkfun-24px.webp) Function board
- LoRa
- GPS
- LTE

## ![](assets/bac-24px.webp) **bacBus A**
### 2x CAN 2.0B
- CAN 1: primary
- CAN 2: redundant · auto failover on bus-off
### CSP (CubeSat Space Protocol)
- per-node addresses
- routing · fragmentation (CFP)
- peer-to-peer
- official Zephyr module
### Services (from SpaceCAN)
- heartbeat · sync · time
- housekeeping · commands
- power alert · FDIR