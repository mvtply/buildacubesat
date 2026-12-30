/* SPDX-License-Identifier: Apache-2.0 */
#include "services/roci_radio.h"
#include <errno.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/lora.h>
#include <zephyr/ztest.h>

static int input_error;
static gpio_port_value_t input;
static uint32_t sends;
static struct gpio_driver_data gpio_data;
static const struct gpio_driver_config gpio_config = {.port_pin_mask = BIT(1)};

static int configure(const struct device *dev, gpio_pin_t pin, gpio_flags_t flags)
{
	ARG_UNUSED(dev);
	zassert_equal(pin, 1);
	zassert_true((flags & GPIO_INPUT) != 0U);
	zassert_false((flags & GPIO_OUTPUT) != 0U);
	return 0;
}

static int read_input(const struct device *dev, gpio_port_value_t *value)
{
	ARG_UNUSED(dev);
	if (input_error != 0) {
		return input_error;
	}
	*value = input;
	return 0;
}

static const struct gpio_driver_api gpio_api = {
	.pin_configure = configure,
	.port_get_raw = read_input,
};
DEVICE_DT_DEFINE(DT_NODELABEL(fault_gpio), NULL, NULL, &gpio_data, &gpio_config, PRE_KERNEL_1,
		 CONFIG_GPIO_INIT_PRIORITY, &gpio_api);

static int radio_config(const struct device *dev, struct lora_modem_config *config)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(config);
	return 0;
}

static int send(const struct device *dev, uint8_t *data, uint32_t length)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(data);
	ARG_UNUSED(length);
	sends++;
	return 0;
}

static const struct lora_driver_api radio_api = {.config = radio_config, .send = send};
DEVICE_DT_DEFINE(DT_NODELABEL(test_lora), NULL, NULL, NULL, NULL, POST_KERNEL,
		 CONFIG_LORA_INIT_PRIORITY, &radio_api);

ZTEST(input_fault, test_read_error_and_recovery)
{
	const uint8_t payload = 0x42;
	struct roci_radio_status status;

	zassert_ok(roci_radio_init());
	/* No release observed yet: live and latch builds must both fail closed. */
	input_error = -EIO;
	zassert_equal(roci_radio_check_tx_permission(), -EIO);
	zassert_equal(roci_radio_send(&payload, 1), -EIO);
	zassert_ok(roci_radio_get_status(&status));
	zassert_equal(status.rf_en, -EIO);
	zassert_false(status.tx_allowed);
	zassert_false(status.rf_en_latched);
	zassert_equal(sends, 0);
	input_error = -EWOULDBLOCK;
	zassert_equal(roci_radio_send(&payload, 1), -EWOULDBLOCK);
	zassert_equal(sends, 0);
	/* A working high input authorizes TX; restoring a read fault tests policy. */
	input_error = 0;
	input = BIT(1);
	zassert_ok(roci_radio_send(&payload, 1));
	zassert_equal(sends, 1);
	input_error = -EIO;
	if (IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH)) {
		zassert_ok(roci_radio_send(&payload, 1));
		zassert_equal(sends, 2);
	} else {
		zassert_equal(roci_radio_send(&payload, 1), -EIO);
		zassert_equal(sends, 1);
	}
	zassert_ok(roci_radio_get_status(&status));
	zassert_equal(status.rf_en, -EIO);
	zassert_equal(status.tx_allowed, IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH));
	zassert_equal(status.rf_en_latched, IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH));
}
ZTEST_SUITE(input_fault, NULL, NULL, NULL, NULL, NULL);
