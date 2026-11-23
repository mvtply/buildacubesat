# MCU MicroMod Carrier Single v1 – Zephyr firmware notes

These notes target Zephyr main, checked against v4.5.0-rc1 on 2026-10-08. `nxp,pcal9538`, `microcrystal,rv3032` and `infineon,fm25xxx` are not in Zephyr 3.7.1, which bac-software builds on for now (see [bac-software#193](https://codeberg.org/buildacubesat-project/bac-software/issues/193)). Pin allocation matches schematic v1r1 as of 2026-10-26 (netlist with the consolidated interrupt line: F1_EN on D1, CAN B STB on BATT_VIN/3, expander RESET on A1, shared INT on I2C_INT).

## Processor boards

| Processor board | Zephyr board | Notes |
|---|---|---|
| SparkFun MicroMod nRF52840 | `micromod/nrf52840` | upstream |
| Teensy MicroMod | `teensymm` | upstream; no SWD |
| SparkFun MicroMod STM32 (F405) | – | needs a custom board definition |

Structure the carrier as a shield:

- The main overlay uses the labels both upstream boards define: `micromod_header` (`sparkfun,micromod-gpio` nexus: A0, A1, D0, D1, I2C_INT, G0–G11, SPI_CS), `micromod_0_spi`, `micromod_0_i2c`, `micromod_1_i2c`, `micromod_1_uart`.
- Pins outside the nexus (G12, G13, BATT_VIN/3, PWM1) and the processor's CAN go into per-board overlays (`boards/<board>.overlay` in the shield).
- Give the custom STM32 board the same nexus and labels. On the SparkFun STM32 leave out G7–G9 (not connected there). Peripherals: I2C = I2C2 (PB10/PB11), I2C1 = I2C1 (PB6/PB7), SPI = SPI1 (PA5/PA6/PA7), UART1 = USART1 (PA9/PA10), CAN = CAN1 (PB9/PB8).

## Buses

| Carrier net | MicroMod | Zephyr label | Devices |
|---|---|---|---|
| I2C_1 | I2C (12/14) | `micromod_0_i2c` | function board |
| I2C_2 | I2C1 (51/53) | `micromod_1_i2c` | LIS2MDL 0x1E, INA3221 0x40, RV-3032 0x51, TCAL9538 0x70 |
| SPI_1 | SPI (55/57/59/61) | `micromod_0_spi` | SPI_1_~CS1 MCP2518FD (G12), SPI_1_~CS2 function board (SPI_CS), SPI_1_~CS3 FRAM (G10) |
| UART_1 | UART1 (17/19) | `micromod_1_uart` | via the TMUX1309A to the function board or J701 – selected in hardware (J701 pin 3, function board DFU_ACTIVE) |

Careful with the names: the carrier's I2C_2 is MicroMod I2C1, which is `micromod_1_i2c`.

## Pin map

| Function | MicroMod | Nexus | STM32 F405 | Teensy (pin / pad) | nRF52840 |
|---|---|---|---|---|---|
| CAN_MUX | G5 / 73 | 10 | PC13 | 45 / B0_09 | P0.17 |
| CAN A STB | G6 / 71 | 11 | PC2 | 6 / B0_10 | P1.06 |
| CAN B STB | BATT_VIN/3 / 49 | – | PA1 | 22 / AD_B1_08 | P0.30 |
| MCP2518FD CS (SPI_1_~CS1) | G12 (AUD_BCLK) / 50 | – | PB3 | 21 / AD_B1_11 | P0.25 |
| MCP2518FD INT (SPI_1_~INT1) | G13 (AUD_LRCLK) / 52 | – | PA4 | 20 / AD_B1_10 | P0.26 |
| Function board CS (SPI_1_~CS2) | SPI_CS / 55 | 17 | PC4 | 10 / B0_00 | P0.20 |
| FRAM CS (SPI_1_~CS3) | G10 / 63 | 15 | PB13 | 33 / EMC_07 | P0.10 (NFC2) |
| Shared INT: RTC, expander, function board | I2C_INT / 16 | 4 | PB1 | 29 / EMC_31 | P0.15 |
| Expander RESET | A1 / 38 | 1 | PB0 | 15 / AD_B1_03 | P0.05 |
| Function board PWR_EN (F1_EN) | D1 / 18 | 3 | PC1 | 5 / EMC_08 | P1.08 |
| Function board GPIO0–GPIO4 | G0–G4 / 40–48 | 5–9 | PD2, PA8, PA0, PC8, PC9 | 40–44 / B0_04–B0_08 | P0.29, P0.03, P1.13, P1.12, P1.11 |
| SYNC_PULSE (input) | PWM1 / 47 | – | PC7 | 2 / EMC_04 | P0.16 |
| Function board INT | D0 / 10 | 2 | PC0 | 4 / EMC_06 | P0.27 |
| Processor CAN TX/RX | 43 / 41 | – | PB9 / PB8 (CAN1) | 31 / 30 (FlexCAN3) | – |
| 3.3V_EN | 4 | – | – | 28 / EMC_32 | P1.15 |

Pin quirks:

- **STM32 PB3** comes up as JTDO after reset. Zephyr's GPIO config takes it over; until then R805 holds the MCP2518FD CS high.
- **STM32 PC13** is an RTC-domain pin with weak drive. That's fine for the static CAN_MUX select, but don't use it to drive a load.
- **STM32 PA4** (G13, MCP2518FD INT) is SPI1_NSS: use software NSS (`cs-gpios`), never hardware NSS. **PB13** (G10, FRAM CS) is the OTG HS VBUS sense: disable hardware VBUS sensing if USB host is used.
- **Pins 18, 38 and 49** are plain GPIO outputs here despite their MicroMod names (D1, A1, BATT_VIN/3). Keep F1_EN low until the function board should be powered; normally hold the expander RESET high.
- **nRF52840 P0.10** (G10, FRAM CS) is an NFC pin. The upstream board already sets `&uicr { nfct-pins-as-gpios; }`; keep it in any custom board. Once written to UICR, only a UICR erase undoes it.
- **Teensy pad to GPIO:** AD_B1_n is GPIO1_(16+n), B0_n is GPIO2_n, B1_n is GPIO2_(16+n), EMC_n is GPIO4_n.

## CAN

- **Buses:** CAN A (U901) is bacBus CAN 1, CAN B (U1001) is bacBus CAN 2.
- **Run both buses as classical CAN** while any STM32F405 node (bxCAN, e.g. the EPS) is on them. bxCAN isn't CAN FD tolerant and will error-frame FD traffic. The MCP2518FD, the Teensy's FlexCAN3 and the TCAN334G (5 Mbit/s) could all do FD.
- **Mux:**
  - CAN_MUX low (the default, set by R803) puts the MCP2518FD on CAN A and the processor on CAN B. High swaps them.
  - Only switch while both controllers are stopped (`can_stop()`), then restart them.
- **nRF52840:** it has no CAN controller of its own, so the MCP2518FD is its only one: one bus at a time, CAN_MUX low for CAN A, high for CAN B. Keep the other transceiver in standby permanently (pin 43 is unconnected on this board, see below).
- **STM32 and Teensy:** set CAN_MUX high (native CAN on A, MCP2518FD on B) before enabling the transceivers.
- **Undriven processor TX:** R801/R802 are not on the v1r1 PCB (r2 fits R802), so the mux input from the processor's CAN TX floats until the CAN driver configures the pin (on the nRF52840 it always floats). The transceiver it is muxed to (CAN B with the default mux) then sees an undefined TXD.
  - Drive that transceiver's STB high as early as possible: a `gpio-hog` with `output-high` on the SoC GPIO node in the per-board overlay, or first thing in `main()`. Hogs don't reserve the pin; the application can reconfigure it later.
  - Release STB only after the CAN controller is configured and started.
- **Transceivers:**
  - STB is active high (standby), with an internal pull-down, so an undriven STB means normal mode. SHDN is tied to GND.
  - Don't link the transceivers through `phys`: the mux changes which controller drives which transceiver. Drive both STB lines from the application (`zephyr,user` below).
- **MCP2518FD:**
  - Clocked from the 40 MHz SiT5000: `osc-freq = <40000000>`, no PLL.
  - SPI clock up to 0.85 × SYSCLK/2 = 17 MHz.
  - XSTBY, INT0/INT1 and CLKO are unused.
  - CLKO can't be switched off; it outputs either SYSCLK/`clko-div` (default /10, 4 MHz) or a start-of-frame pulse (DS20006027B, Register 3-1 p. 17, Register 3-2 p. 19). Set `sof-on-clko` so the unconnected pin only pulses at each frame start.
  - The shared bus means the MCP2518FD's SPI traffic competes with the function board and the FRAM.

## RTC – RV-3032-C7

- Use `microcrystal,rv3032-mfd` with a `microcrystal,rv3032` child.
- Backup cell: MS621T, charge voltage 2.8–3.3 V, standard 3.1 V (SII). Use `backup-switch-mode = "level"` with `trickle-charger-mode = <3000>` (charge pump ~3.0 V, only valid in level mode). R301 (1k) sits in series on top of `trickle-resistor-ohms`.
- Leave `clkout-frequency` out. The driver then clears CLKOUT (the dangling 32kHz net).
- Set `always-on`. Without it, the driver treats every boot as a fresh start and clears alarms.
- **EVI / SYNC_PULSE timestamping is a TODO in the driver.** Configure the EVI and timestamp registers yourself with `mfd_rv3032_write_reg8()`. Don't set `evi-gpios`: EVI is driven by the bus, not by the MCU.
- JP101 (RTC-3V3-EN) is open by default: the backup cell only runs the RV-3032. Close it only for a processor board with a dedicated backup input on pin 72 (Teensy, the BAC F405 respin). Never close it on the nRF52840: pin 72 is that board's 3.3 V rail.

## I/O expander – TCAL9538

- Use `compatible = "nxp,pcal9538"`. It has the same register map (TCAL9538 p. 24).
- Ports:

| Port | Net | Direction |
|---|---|---|
| P0 | A_EPS_OK | in |
| P1 | SAFE_MODE | in |
| P2 | A_3V3_BKP_EN | in (driven by the EPS; out only as a bench stand-in without an EPS) |
| P3 | HDRM_EN | in (driven by the EPS; out only as a bench stand-in without an EPS) |
| P4 | RF_EN | in (driven by the EPS; out only as a bench stand-in without an EPS) |
| P5 | A_PAYLOAD_EN | in (driven by the EPS; out only as a bench stand-in without an EPS; also enables the local 5 V eFuse when JP401 1–2 is closed) |
| P6 | PWR_ALERT | in, active low (INA3221 WARNING + CRITICAL, wire-OR) |
| P7 | USER_LED | out |

- **At power-on, all ports are inputs with pulls disabled** (pp. 25–26), and the bias resistors are DNP.
  - A_3V3_BKP_EN, HDRM_EN, RF_EN and A_PAYLOAD_EN are driven by the EPS, which holds them low with its own pull-downs. Leave P2 to P5 as inputs. A node that needs one of these lines switched asks the EPS over CSP.
  - Without an EPS in the stack they float: fit R607 as the RF_EN pull-down (pads 1–2). As a bench stand-in, configure the ones you need as outputs with `gpio-hog` nodes and `output-low` (or whatever their safe level is), so they are fixed at driver init.
  - Internal pull-ups (`GPIO_PULL_UP`) on A_EPS_OK and SAFE_MODE don't work on Zephyr 3.7.1: `gpio_pca953x.c:203` returns `-ENOTSUP`. Until bac-software#193 lands, fit R603/R604 as pull-ups on bench carriers without an EPS.
- **Driver reset:** the driver resets the expander at init.
  - Default: every MCU reboot drops all outputs to safe, which is probably what you want after a watchdog reset.
  - To keep outputs alive through an MCU reset (e.g. payload power on a bench stand-in), set `no-auto-reset` and drop the hogs.
- **INT and RESET availability:**
  - The expander INT shares MicroMod I2C_INT (16, nexus 4) with the RTC INT and the function board INT (R201 10k; R302/R601 are not on the PCB). All three sources are open-drain and level-active.
  - Give `int-gpios` on that pin to one driver only (the expander, below). Two drivers configuring interrupts on the same pin works on most SoCs but is fragile. Handle the RTC alarm by reading its status when the expander callback fires, or poll it.
  - A second source asserting while the first is still low produces no new edge: after every interrupt, loop over the expander, the RTC and the function board until the line is high again.
  - `reset-gpios` is on A1 (38, nexus 1), connected on all three boards.

## Power monitor – INA3221

- Use `ti,ina3221` with `shunt-resistors = <50 50 50>` (mΩ).
- Channels:
  - CH1: 3V3 (R426, after the eFuse)
  - CH2: 5 V (R430)
  - CH3: user (TP401/TP402)
- The driver reads one channel at a time (`SENSOR_ATTR_INA3221_SELECTED_CHANNEL`).
- **Alert limits aren't in the driver.** Write the registers directly over I2C:
  - CH1 critical 0x07, warning 0x08
  - CH2 critical 0x09, warning 0x0A
  - CH3 critical 0x0B, warning 0x0C
  - Mask/Enable 0x0F
- Limit value = round(I × R_shunt / 40 µV) << 3. That's 0.8 mA per LSB at 50 mΩ. Example: 1.2 A = 60 mV = 1500, giving 0x2EE0.
- Critical compares every conversion; warning compares the averaged value (SBOS576C p. 12). Use `avg-mode` (e.g. 2 = 16 samples) so warning ignores short spikes.
- **Enable latched mode on both alerts:** set CEN (bit 10) and WEN (bit 11) in Mask/Enable 0x0F (p. 34; default is transparent).
  - Why: CRITICAL and WARNING share PWR_ALERT. In transparent mode an active Critical holds the line low, so a later Warning produces no new edge.
- **Servicing an alert:** the expander INT fires; read the expander input port; if P6 is low, read 0x0F.
  - CF1–3 (bits 9–7) and WF1–3 (bits 5–3) show which alert fired on which channel. Reading clears the flags (p. 34).
  - The datasheet doesn't say when a latched pin releases. Check during bring-up that PWR_ALERT goes high again after the read.
  - Set P6 to falling-edge interrupts so the release doesn't trigger the callback.
  - A condition that persists re-asserts at the next conversion or average, i.e. an interrupt every cycle. After the first event, raise the limit or rate-limit.
- Keep limits below the eFuse limits (1.40 A with 4k7).

## Magnetometer – LIS2MDL

- Use `st,lis2mdl` at 0x1E on `micromod_1_i2c`.
- DRDY isn't connected: poll it (`CONFIG_LIS2MDL_TRIGGER_NONE`).
- C1 is decoupled with C308 (0.22u), the 220 nF the datasheet asks for.

## FRAM – CY15B102Q

- Use `infineon,fm25xxx` with `size = <262144>` (2 Mbit). The driver switches to 3-byte addressing automatically. Possible fallback on Zephyr 3.7.1, untested: `atmel,at25` with `address-width = <24>`.
- Accessed through the Zephyr EEPROM API.
- WP# and HOLD# are tied high, so there's no hardware write protection.

## Power, reset, boot

- **STM32F405 brown-out reset is off by default** (option byte BOR_LEV = 11). Set level 3 (~2.7 V) once per board:
  `STM32_Programmer_CLI -c port=SWD -ob BOR_LEV=0`, then check with `-ob displ` (RM0090, option bytes).
- **nRF52840:** keep `&uicr { gpio-as-nreset; }` so the carrier's reset button works. The upstream board sets it.
- **Teensy:**
  - The carrier's RESET line goes to Teensy's ON/OFF pin: holding it 5 s powers the Teensy off.
  - BOOT goes to the Teensy bootloader's PROGRAM input.
- **3.3V_EN:** if JP402 is closed, driving it low switches off the processor's own rail, and it stays off until the carrier is power cycled (latch-off). Leave the pin as an input unless that is intended.
- **SYNC_PULSE (PWM1) is an input; the bus drives it.** Never configure it as a PWM output.
  - STM32 PC7: TIM3_CH2 / TIM8_CH2 for input capture.
  - nRF52840 P0.16: GPIOTE.
  - Teensy: pin 2.
- **Watchdog:** use the on-chip one (IWDG / WDT / RTWDOG) until the processor boards get an external watchdog.

## Debug and logging

- **STM32 and nRF52840:** SWD on J102; RTT works over SWDIO/SWCLK. SWO isn't wired.
- **Teensy:** no SWD. Use USB CDC ACM or a UART console.
- `micromod_1_uart` (UART1) only reaches J701 when the TMUX1309A selects it (J701 pin 3 pulled to GND).

## Devicetree sketch

Main shield overlay:

```dts
/ {
	zephyr,user {
		can-mux-gpios = <&micromod_header 10 GPIO_ACTIVE_HIGH>;	/* G5 */
		can-a-stb-gpios = <&micromod_header 11 GPIO_ACTIVE_HIGH>;	/* G6 */
		/* CAN B STB on BATT_VIN/3 (49): per-board overlay */
		f1-en-gpios = <&micromod_header 3 GPIO_ACTIVE_HIGH>;	/* D1, function board PWR_EN */
	};
};

&micromod_0_spi {
	status = "okay";
	/* cs-gpios in the per-board overlay; index = carrier CS number - 1: G12, SPI_CS, G10 */

	mcp2518fd: can@0 {
		compatible = "microchip,mcp251xfd";
		reg = <0>;
		spi-max-frequency = <17000000>;
		osc-freq = <40000000>;
		sof-on-clko;	/* CLKO unconnected; pulse at frame start instead of a 4 MHz clock */
		/* int-gpios (G13) in the per-board overlay */
		status = "okay";
	};

	fram: fram@2 {
		compatible = "infineon,fm25xxx";
		reg = <2>;
		size = <262144>;
		spi-max-frequency = <16000000>;
		status = "okay";
	};
};

&micromod_1_i2c {
	status = "okay";
	clock-frequency = <I2C_BITRATE_FAST>;

	lis2mdl@1e {
		compatible = "st,lis2mdl";
		reg = <0x1e>;
	};

	ina3221@40 {
		compatible = "ti,ina3221";
		reg = <0x40>;
		shunt-resistors = <50 50 50>;
		avg-mode = <2>;
	};

	rv3032@51 {
		compatible = "microcrystal,rv3032-mfd";
		reg = <0x51>;
		/* INT shares I2C_INT (16) with the expander; see the expander node */
		backup-switch-mode = "level";
		trickle-charger-mode = <3000>;
		trickle-resistor-ohms = <2000>;
		always-on;

		rtc0: rtc {
			compatible = "microcrystal,rv3032";
		};
	};

	expander: gpio@70 {
		compatible = "nxp,pcal9538";
		reg = <0x70>;
		gpio-controller;
		#gpio-cells = <2>;
		ngpios = <8>;
		int-gpios = <&micromod_header 4 GPIO_ACTIVE_LOW>;	/* I2C_INT (16), shared */
		reset-gpios = <&micromod_header 1 GPIO_ACTIVE_LOW>;	/* A1 (38) */
	};
};
```

Per-board overlays:

```dts
/* micromod/nrf52840 */
&micromod_0_spi {
	cs-gpios = <&gpio0 25 GPIO_ACTIVE_LOW>,	/* CS1 MCP2518FD, G12 */
		   <&gpio0 20 GPIO_ACTIVE_LOW>,	/* CS2 function board, SPI_CS */
		   <&gpio0 10 GPIO_ACTIVE_LOW>;	/* CS3 FRAM, G10 (NFC2) */
};
&mcp2518fd {
	int-gpios = <&gpio0 26 GPIO_ACTIVE_LOW>;	/* G13 */
};
/ {
	zephyr,user {
		can-b-stb-gpios = <&gpio0 30 GPIO_ACTIVE_HIGH>;	/* BATT_VIN/3 */
	};
};
&gpio0 {
	can-b-stb-hog {
		gpio-hog;
		gpios = <30 GPIO_ACTIVE_HIGH>;
		output-high;	/* CAN B in standby: processor TX (pin 43) is unconnected */
	};
};

/* teensymm */
&micromod_0_spi {
	cs-gpios = <&gpio1 27 GPIO_ACTIVE_LOW>,	/* CS1 MCP2518FD, G12, AD_B1_11 */
		   <&gpio2 0 GPIO_ACTIVE_LOW>,	/* CS2 function board, SPI_CS, B0_00 */
		   <&gpio4 7 GPIO_ACTIVE_LOW>;	/* CS3 FRAM, G10, EMC_07 */
};
&mcp2518fd {
	int-gpios = <&gpio1 26 GPIO_ACTIVE_LOW>;	/* G13, AD_B1_10 */
};
/ {
	zephyr,user {
		can-b-stb-gpios = <&gpio1 24 GPIO_ACTIVE_HIGH>;	/* BATT_VIN/3, AD_B1_08 */
	};
};
&flexcan3 {
	pinctrl-0 = <&pinmux_flexcan3>;
	pinctrl-names = "default";
	status = "okay";
};

/* custom STM32F405 MicroMod board */
&micromod_0_spi {
	cs-gpios = <&gpiob 3 GPIO_ACTIVE_LOW>,	/* CS1 MCP2518FD, G12 */
		   <&gpioc 4 GPIO_ACTIVE_LOW>,	/* CS2 function board, SPI_CS */
		   <&gpiob 13 GPIO_ACTIVE_LOW>;	/* CS3 FRAM, G10 */
};
&mcp2518fd {
	int-gpios = <&gpioa 4 GPIO_ACTIVE_LOW>;	/* G13 */
};
/ {
	zephyr,user {
		can-b-stb-gpios = <&gpioa 1 GPIO_ACTIVE_HIGH>;	/* BATT_VIN/3 */
	};
};
&can1 {
	pinctrl-0 = <&can1_rx_pb8 &can1_tx_pb9>;
	pinctrl-names = "default";
	status = "okay";
};
```

On the Teensy and STM32, add a hog on the STB of whichever transceiver the processor CAN is muxed to at boot (CAN B with the default mux), as in the nRF52840 overlay, and release it after the CAN controller has started.

Kconfig basics: `CONFIG_GPIO`, `CONFIG_I2C`, `CONFIG_SPI`, `CONFIG_CAN`, `CONFIG_MFD`, `CONFIG_RTC`, `CONFIG_SENSOR`, `CONFIG_EEPROM`, `CONFIG_GPIO_HOGS`.