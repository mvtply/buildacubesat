/* SPDX-License-Identifier: Apache-2.0 */
/* Compile the physical wiring contract, not the flight radio application. */
#include <zephyr/kernel.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>

#define PIN(node, prop, port, pin)                                                                 \
	BUILD_ASSERT(DT_SAME_NODE(DT_GPIO_CTLR(node, prop), DT_NODELABEL(port)));                  \
	BUILD_ASSERT(DT_GPIO_PIN(node, prop) == pin)
#define USER DT_PATH(zephyr_user)

BUILD_ASSERT(IS_ENABLED(CONFIG_BOARD_BAC_MICROMOD_STM32F405));
BUILD_ASSERT(DT_PROP(DT_NODELABEL(clk_hse), clock_frequency) == 20000000);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(pll), div_m) == 10);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(pll), mul_n) == 168);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(pll), div_p) == 2);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(pll), div_q) == 7);
BUILD_ASSERT(CONFIG_SYS_CLOCK_HW_CYCLES_PER_SEC == 168000000);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(usart1), current_speed) == 115200);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(rcc), apb1_prescaler) == 4);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(rcc), apb2_prescaler) == 2);
BUILD_ASSERT(DT_SAME_NODE(DT_PHANDLE_BY_IDX(DT_NODELABEL(spi1), pinctrl_0, 0),
			  DT_NODELABEL(spi1_sck_pa5)));
BUILD_ASSERT(DT_SAME_NODE(DT_PHANDLE_BY_IDX(DT_NODELABEL(spi1), pinctrl_0, 1),
			  DT_NODELABEL(spi1_miso_pa6)));
BUILD_ASSERT(DT_SAME_NODE(DT_PHANDLE_BY_IDX(DT_NODELABEL(spi1), pinctrl_0, 2),
			  DT_NODELABEL(spi1_mosi_pa7)));
BUILD_ASSERT(IS_ENABLED(CONFIG_GPIO_HOGS));
BUILD_ASSERT(DT_PROP(DT_NODELABEL(radio_power_off), output_low));
BUILD_ASSERT(DT_PROP_BY_IDX(DT_NODELABEL(radio_power_off), gpios, 0) == 1);
BUILD_ASSERT(DT_SAME_NODE(DT_PARENT(DT_NODELABEL(radio_power_off)), DT_NODELABEL(gpioc)));
PIN(USER, radio_power_gpios, gpioc, 1);
PIN(USER, carrier_io_reset_gpios, gpiob, 0);
BUILD_ASSERT(!DT_NODE_HAS_STATUS(DT_NODELABEL(can1), okay));
BUILD_ASSERT(!DT_NODE_HAS_STATUS(DT_NODELABEL(carrier_io), okay));
BUILD_ASSERT(!DT_NODE_HAS_STATUS(DT_NODELABEL(i2c1), okay));
BUILD_ASSERT(!DT_NODE_HAS_STATUS(DT_NODELABEL(i2c2), okay));
BUILD_ASSERT(!DT_NODE_HAS_STATUS(DT_NODELABEL(adc1), okay));
BUILD_ASSERT(DT_PROP_BY_IDX(DT_NODELABEL(radio_power_off), gpios, 1) == GPIO_ACTIVE_HIGH);
BUILD_ASSERT(DT_PROP_BY_IDX(DT_NODELABEL(can_a_standby), gpios, 1) == GPIO_ACTIVE_HIGH);
BUILD_ASSERT(DT_PROP_BY_IDX(DT_NODELABEL(can_b_standby), gpios, 1) == GPIO_ACTIVE_HIGH);
BUILD_ASSERT(DT_REG_ADDR(DT_NODELABEL(carrier_io)) == 0x70);
BUILD_ASSERT(DT_PROP(DT_NODELABEL(can_a_standby), output_high));
BUILD_ASSERT(DT_PROP(DT_NODELABEL(can_b_standby), output_high));
BUILD_ASSERT(DT_PROP_BY_IDX(DT_NODELABEL(can_a_standby), gpios, 0) == 2);
BUILD_ASSERT(DT_SAME_NODE(DT_PARENT(DT_NODELABEL(can_a_standby)), DT_NODELABEL(gpioc)));
BUILD_ASSERT(DT_PROP_BY_IDX(DT_NODELABEL(can_b_standby), gpios, 0) == 1);
BUILD_ASSERT(DT_SAME_NODE(DT_PARENT(DT_NODELABEL(can_b_standby)), DT_NODELABEL(gpioa)));

#if defined(CONFIG_SHIELD_BAC_LR2021_V1R1)
#define RADIO DT_ALIAS(lora0)
BUILD_ASSERT(!DT_NODE_HAS_STATUS(RADIO, okay));
BUILD_ASSERT(!DT_NODE_HAS_STATUS(DT_NODELABEL(spi1), okay));
BUILD_ASSERT(!IS_ENABLED(CONFIG_ROCI_LR2021));
BUILD_ASSERT(DT_SAME_NODE(DT_BUS(RADIO), DT_NODELABEL(spi1)));
BUILD_ASSERT(DT_REG_ADDR(RADIO) == 0);
BUILD_ASSERT(DT_PROP(RADIO, spi_max_frequency) <= 8000000);
BUILD_ASSERT(DT_PROP(RADIO, irq_dio) == 8);
PIN(DT_NODELABEL(spi1), cs_gpios, gpioc, 4);
PIN(RADIO, reset_gpios, gpioc, 9);
PIN(RADIO, busy_gpios, gpioc, 0);
PIN(RADIO, irq_gpios, gpioc, 6);
BUILD_ASSERT(DT_GPIO_FLAGS(RADIO, reset_gpios) & GPIO_ACTIVE_LOW);
BUILD_ASSERT(DT_GPIO_FLAGS(DT_NODELABEL(spi1), cs_gpios) & GPIO_ACTIVE_LOW);
BUILD_ASSERT(DT_SAME_NODE(DT_GPIO_CTLR(USER, rf_en_gpios), DT_NODELABEL(carrier_io)));
BUILD_ASSERT(DT_GPIO_PIN(USER, rf_en_gpios) == 4);
BUILD_ASSERT(DT_GPIO_FLAGS(USER, rf_en_gpios) == GPIO_ACTIVE_HIGH);
PIN(USER, radio_dio7_gpios, gpiod, 2);
PIN(USER, radio_dio9_gpios, gpioc, 8);
BUILD_ASSERT(DT_IO_CHANNELS_INPUT(USER) == 15);
BUILD_ASSERT(DT_SAME_NODE(DT_IO_CHANNELS_CTLR(USER), DT_NODELABEL(adc1)));
#endif

int main(void)
{
	printk("BAC F405 wiring compile fixture; radio power held off; no CAN or RF test\n");
	return 0;
}
