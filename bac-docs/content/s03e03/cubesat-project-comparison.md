## CubeSat Flight Software Architecture Comparison

| Mission | Organisation / author | MCU(s) | SBC / SoC | Runtime / OS | Main langs | Physical buses | Middleware / protocols | Topology | Transceivers vs MCU IO | Time sync | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AcubeSAT | SpaceDot – Aristotle University Thessaloniki | ATSAMV71Q21B | – | FreeRTOS | C/C++ | CAN-FD, I2C | ISO-TP over CAN-FD, custom | Dual redundant CAN-FD | Dedicated CAN-FD PHYs | UTC broadcast on CAN | ECSS-style OBDH; subsystems are CAN nodes |
| AlbertaSat (Athena) | University of Alberta | TMS570LC4357 | – | FreeRTOS | C | CAN, UART, SPI, I2C | CSP | Central OBC with peripheral nodes | External CAN PHYs | OBC-driven (CSP time pkts) | Open CubeSat Platform; lockstep safety MCU |
| Alpha CubeSat | Cornell University (SSDS) | Teensy 4.1 | – | State machine / RTOS (unclear) | C/C++, Python | – | Custom mission messaging | Mothership + ChipSats | – | – | Separate CubeSat and ChipSat codebases |
| BIRDS-1 | Kyutech BIRDS program | Multiple MCUs | – | State machine | C | UART, SPI, shared flash | Custom BIRDS BUS | Distributed, point-to-point | Simple level shifting | Lightweight reference clock | Educational 1U bus architecture |
| EQUiSat | Brown University | SAMD21 | – | FreeRTOS | C | – | – | – | – | – | Modular “satellite OS” on FreeRTOS |
| FOSSASAT | FOSSA Systems | ATmega328P | – | Arduino state machine | C/C++ | I2C | Simple register protocol | I2C star | Direct MCU IO | – | Low-cost IoT-style CubeSat |
| ORCASat | ORCASat team | TMS570LS0714 | – | FreeRTOS | C | I2C | – | – | – | – | ADCS noted to disturb I2C |
| OreSat | OreSat project | STM32F091 | Octavo OSD335x-SM | ChibiOS / Debian | C | Dual CAN | CANOopen / OLAF | Multi-node CAN | External CAN PHYs | CAN time master | Strong ECSS-aligned CAN design |
| Project Shadow | bytecod3 | STM32F401 | – | FreeRTOS | C | UART, SPI, I2C, PC/104 | CCSDS-like framing | PC/104 stack | Mixed IO + glue logic | – | 1U EO CubeSat prototype |
| PROVES  | Bronco Space / Cal Poly Pomona; Open Source Space Foundation | RP2350A | – | Zephyr RTOS + F´ | C/C++, Python (tools) | I2C, SPI, UART, USB | F´ component framework + GDS | Central flight computer with peripheral boards | Radio modules via SPI; sensors via I²C mux / expanders | RTC (RV-3028) | V5d Pro FC board; integrated sensors, dual radios (UHF + S-band), rad-tolerant watchdog |
| PyCubed | PyCubed project | ATSAMD51 | – | State machine | CircuitPython | UART, SPI, I2C | Simple framing | Star from main board | Direct MCU IO | – | Rapid-development platform |
| SUCHAI | University of Chile (SPEL) | NanoMind A3200 | Linux-capable OBC | FreeRTOS (flight) | C | – | – | – | – | – | Service-oriented FSW |
| UPSat | LibreCube / UPSat | STM32F405R | – | FreeRTOS | C | CAN, I2C, SPI, UART | ECSS-inspired SpaceCAN, CCSDS TM/TC | Distributed CAN, OBC master | Dedicated CAN PHYs | OBC broadcast over CAN | Open-source ECSS-style CubeSat reference |
| EIRSAT-1 | University College Dublin | SmartFusion2 | PC/104 OBC | FreeRTOS | C | – | – | PC/104 stack | External backplane PHYs | OBC-driven | FreeRTOS task-based FSW |