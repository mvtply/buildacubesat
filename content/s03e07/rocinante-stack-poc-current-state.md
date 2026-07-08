---
title: Rocinante Stack – Dev Kit v1 · PoC status
markmap:
  initialExpandLevel: 1
  colorFreezeLevel: 2
---

# Roci PoC Snapshot

## ![](assets/rpi-24px.webp) <span style="background-color:#2e7d32;color:#fff">**CM5 Carrier v2: OBC**</span></br>large node, CSP address 1
### ![](assets/yocto-24px.webp) <span style="background-color:#2e7d32;color:#fff">Yocto Linux</span>
#### ![](assets/fprime-24px.webp) <span style="background-color:#2e7d32;color:#fff">NASA F Prime</span>
- <span style="background-color:#c2410c;color:#fff">CspBridge: CSP ↔ F Prime</span>
- <span style="background-color:#c2410c;color:#fff">HkCollector: INA228 · BNO086 IMU</span>
- CamCapture: dual cameras
- <span style="background-color:#2e7d32;color:#fff">C&DH + CCSDS comms</span>
- <span style="background-color:#c2410c;color:#fff">FileUplink / FileDownlink · DataProducts</span>
- <span style="background-color:#2e7d32;color:#fff">Ground system: GDS</span> / YAMCS

## ![](assets/st-24px.webp) <span style="background-color:#2e7d32;color:#fff">**EPS v2: Power Authority**</span></br>small node, CSP address 4
### ![](assets/st-24px.webp) <span style="background-color:#2e7d32;color:#fff">STM32F405</span>
#### ![](assets/zephyr-24px.webp) <span style="background-color:#2e7d32;color:#fff">Roci EPS firmware on Zephyr</span>
- <span style="background-color:#c2410c;color:#fff">Power rails: PGOOD-gated startup</span>
- <span style="background-color:#c2410c;color:#fff">Charger: BQ25306</span>
- <span style="background-color:#c2410c;color:#fff">Sensors: TMP1075 · 3x INA228 · ADS1115</span>
- <span style="background-color:#c2410c;color:#fff">NOMINAL / SAFE state machine</span>
- <span style="background-color:#c2410c;color:#fff">Autonomous FDIR: rail-loss recovery</span>
- <span style="background-color:#c2410c;color:#fff">External watchdog: TPS3813K33</span>
- <span style="background-color:#c2410c;color:#fff">RTC + time distribution</span>

## ![](assets/st-24px.webp) **MCU Carrier v2 1**</br>small node, CSP address 2
### ![](assets/sparkfun-24px.webp) Processor board
#### ![](assets/st-24px.webp) <span style="background-color:#2e7d32;color:#fff">STM32F405</span>
##### ![](assets/zephyr-24px.webp) <span style="background-color:#c2410c;color:#fff">Roci firmware</span>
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
#### ![](assets/st-24px.webp) <span style="background-color:#2e7d32;color:#fff">STM32F405</span>
##### ![](assets/zephyr-24px.webp) <span style="background-color:#c2410c;color:#fff">Roci firmware on Zephyr</span>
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

## ![](assets/bac-24px.webp) <span style="background-color:#2e7d32;color:#fff">**bacBus A**</span>
### <span style="background-color:#2e7d32;color:#fff">2x CAN 2.0B</span>
- <span style="background-color:#2e7d32;color:#fff">CAN 1: primary</span>
- <span style="background-color:#c2410c;color:#fff">CAN 2: redundant · auto failover on bus-off</span>
### <span style="background-color:#2e7d32;color:#fff">CSP (CubeSat Space Protocol)</span>
- <span style="background-color:#2e7d32;color:#fff">per-node addresses</span>
- <span style="background-color:#2e7d32;color:#fff">routing · fragmentation (CFP)</span>
- <span style="background-color:#2e7d32;color:#fff">peer-to-peer</span>
- <span style="background-color:#2e7d32;color:#fff">official Zephyr module</span>
### <span style="background-color:#2e7d32;color:#fff">Services (from SpaceCAN)</span>
- <span style="background-color:#2e7d32;color:#fff">heartbeat</span> · <span style="background-color:#c2410c;color:#fff">sync</span> · <span style="background-color:#c2410c;color:#fff">time</span>
- <span style="background-color:#c2410c;color:#fff">housekeeping</span> · <span style="background-color:#c2410c;color:#fff">commands</span>
- <span style="background-color:#c2410c;color:#fff">power alert</span> · <span style="background-color:#c2410c;color:#fff">FDIR</span>