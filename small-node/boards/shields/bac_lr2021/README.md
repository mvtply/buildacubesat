# BAC LR2021 function-board v1r1 wiring

Shield `bac_lr2021_v1r1` maps the BAC LR2021 function board onto
[`bac_micromod_stm32f405`](../../bac/bac_micromod_stm32f405/README.md).
Sources: [#307](https://codeberg.org/buildacubesat-project/bac-software/issues/307)
and the [hardware pin table](https://codeberg.org/buildacubesat-project/bac-hardware/src/branch/main/rf/micromod-function-lr2021/README.md),
release `rf-micromod-function-lr2021-v1r1`.

| LR2021/function-board signal | BAC F405 pin | Description |
|---|---|---|
| SPI SCK / MISO / MOSI | PA5 / PA6 / PA7 | Shared SPI1; declared rate 1 MHz, hardware ceiling 8 MHz |
| NSS | PC4 | Active low |
| BUSY | PC0 | F0/INT is BUSY, not the radio IRQ |
| DIO8 IRQ | PC6 | Active high, EXTI6 |
| NRESET | PC9 | Active low |
| DIO7 | PD2 | Metadata only |
| DIO9 | PC8 | Metadata only; EXTI8 conflict with PA8 on F405 |
| PWR_EN | PC1 | Base board holds low |
| VRF / 2 | PC5 | ADC1 channel 15 metadata; ADC disabled |
| RF_EN | Carrier expander P4 | EPS-driven active-high input; expander disabled |

The shield keeps **both SPI1 and the radio disabled**, and does not initialize
or transmit with the LR2021. SPI1 also serves carrier devices whose chip-select
and power lifecycle must be handled before the bus is activated. `lora0` names
the disabled radio node so follow-up work can use the mapping.

The current shield declares only the radio's `cs-gpios` entry on PC4. When
bringing up the shared bus, define the full chip-select list in the base board:
MCP2518FD on MicroMod G12 (PB3), function board on PC4, and FRAM on PB13.
Update the radio's `reg` chip-select index to match that list, and have the
shield add its device without replacing the base board's chip-select list.

No guessed PA/RF-switch/TCXO profile is included. Enabling the radio node without
its required module properties fails devicetree validation. Supplying those
properties alone is insufficient: carrier bring-up and power/deferred-init
support are still required. This shield does not implement RF_EN enforcement.

Compile instructions and remaining work are in the board README. Renode smoke
tests retain their existing simulated pin map; this physical shield does not
change them or the Ebyte lab wiring.
