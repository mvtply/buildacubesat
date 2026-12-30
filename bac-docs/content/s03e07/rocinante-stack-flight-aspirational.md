---
title: Rocinante Stack – Flight (aspirational)
markmap:
  initialExpandLevel: 1
  colorFreezeLevel: 2
---

# Rocinante Flight Stack</br>node count & mix is mission-specific

## ![](assets/node-l-24px.webp) **Large Nodes**</br>![](assets/fprime-24px.webp)![](assets/yocto-24px.webp) F Prime on Yocto Linux
### Full Linux computer running NASA F Prime
### Example: CM5 carrier
### Typical role: payload computer / heavy compute, powered on demand
### F Prime application
- CspBridge: CSP ↔ F Prime
- HkCollector · CamCapture
- C&DH + CCSDS comms
- FileUplink / FileDownlink · DataProducts
- Ground system: GDS / YAMCS

## ![](assets/node-m-24px.webp) **Medium Nodes**</br>![](assets/fprime-24px.webp)![](assets/zephyr-24px.webp)F Prime on Zephyr
### MCU big enough to run F Prime on Zephyr
### Integrate seamlessly with large nodes
### Example processor: STM32U5A</br>but many are possible
### Function boards (shared across carrier nodes)
#### Comms
- LoRa · LTE · UHF 435–438 MHz · NTN modem · S-band downlink
#### Navigation
- GNSS · Space-grade GNSS
#### ADCS
- Magnetometer + gyroscope
#### Payload / other
- Imagers · rad sensor · FRAM storage

## ![](assets/node-s-24px.webp) **Small Nodes**</br>![](assets/zephyr-24px.webp)Roci firmware on Zephyr
### Lean Zephyr app, low-power, always-on
### Typical roles: power authority (EPS), sensor heads, watchdogs
### Processor boards (Zephyr today)
- STM32F405 – Roci baseline
- ESP32 · Teensy · nRF52840 · RP2040 · STM32WB5MMG
- nRF9151 – NTN-capable
- Vorago VA416x0 – rad-hard
### Space-grade option
- 
### Function boards (shared across carrier nodes)
#### Comms
- LoRa · LTE · UHF 435–438 MHz · NTN modem · S-band downlink
#### Navigation
- GNSS · Space-grade GNSS
#### ADCS
- Magnetometer + gyroscope
#### Payload / other
- Imagers · rad sensor · FRAM storage

## 🎛️ **Dynamic Roles**</br>assigned to nodes, not baked in
### OBC
- potential defaults: EPS or COMMS
- migrates to another capable node on failure
- decoupled from CSP address
### Primary comms
- e.g. UHF radio, with fallback to NTN (nRF9151)
### Roles follow capability, not a fixed slot

## 🔐 **Command Authentication**</br>flight uplink security
### AES-CMAC tag on every command
### Monotonic sequence number (anti-replay)
### Pre-shared key loaded at integration
### Authentication, not encryption (ham-band legal)

## ![](assets/bac-24px.webp) **Transport Layer**
### bacBus A + B
- both enabled → more redundancy or flexibility
- each have primary and secondary CAN
- secondary bus configurable: redundancy OR dedicated payload bus
### CAN 2.0B
- CAN 1 / CAN 2 auto failover + fail-back monitoring
### CSP (CubeSat Space Protocol)
- addresses · routing · fragmentation (CFP) · peer-to-peer
### Services (from SpaceCAN)
- heartbeat · sync · time
- housekeeping · commands
- power alert · FDIR
- more as needed