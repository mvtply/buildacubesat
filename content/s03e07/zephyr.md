# Why Zephyr?

## Advantages over FreeRTOS
- Devicetree: Hardware is described declaratively
- Drivers for many peripherals, shared across hundreds of boards
- The `west` tool for building, flashing, and managing dependencies

## Great fit for the Roci Stack
- Same Roci application, different silicon
- Swap the processor board, keep the firmware

## Zephyr-supported MicroMod processor boards
- ESP32
- nRF52840
- RP2040
- STM32F405
- STM32WB5MMG
- Teensy