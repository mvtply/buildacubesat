/* SPDX-License-Identifier: Apache-2.0 */

#include "services/roci_radio.h"

#include <errno.h>
#include <string.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/ztest.h>

#define RF_EN_NODE DT_PATH(zephyr_user)

/* cppcheck-suppress syntaxError ; Zephyr devicetree macros are resolved by the
 * build generator, not cppcheck. Both property variants are built and tested. */
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
static const struct gpio_dt_spec rf_en = GPIO_DT_SPEC_GET(RF_EN_NODE, rf_en_gpios);
#endif

static void *radio_setup(void)
{
	/* An uninitialized input cannot authorize a transmission. */
	zassert_equal(roci_radio_check_tx_permission(), -ENODEV);
	zassert_equal(roci_radio_init(), -ENODEV);
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
	/* One sequence before any test: no dependence on ztest's execution order. */
	zassert_ok(gpio_emul_input_set(rf_en.port, rf_en.pin, 0));
	zassert_equal(roci_radio_check_tx_permission(), -EACCES);
	zassert_ok(gpio_emul_input_set(rf_en.port, rf_en.pin, 1));
	zassert_ok(roci_radio_check_tx_permission());
	zassert_ok(gpio_emul_input_set(rf_en.port, rf_en.pin, 0));
	zassert_equal(roci_radio_check_tx_permission(),
		      IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) ? 0 : -EACCES);
#endif
	return NULL;
}

static void radio_before(void *fixture)
{
	ARG_UNUSED(fixture);
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
	zassert_ok(gpio_emul_input_set(rf_en.port, rf_en.pin, 0));
#endif
}

ZTEST(radio, test_low_or_missing_input_denies_tx)
{
	const uint8_t payload[] = {0x42};
	struct roci_radio_status status;

	zassert_ok(roci_radio_get_status(&status));
	zassert_false(status.available);
	zassert_false(status.tx_allowed);
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
	gpio_flags_t flags;

	zassert_ok(gpio_pin_get_config_dt(&rf_en, &flags));
	zassert_true((flags & GPIO_INPUT) != 0U);
	zassert_false((flags & GPIO_OUTPUT) != 0U);
	zassert_equal(status.rf_en, 0);
	zassert_equal(roci_radio_check_tx_permission(),
		      IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) ? 0 : -EACCES);
	zassert_equal(roci_radio_send(payload, sizeof(payload)),
		      IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) ? -ENODEV : -EACCES);
#else
	zassert_equal(status.rf_en, -ENODEV);
	zassert_equal(roci_radio_check_tx_permission(), -ENODEV);
	zassert_equal(roci_radio_send(payload, sizeof(payload)), -ENODEV);
#endif
}

ZTEST(radio, test_high_input_does_not_create_a_backend)
{
	const uint8_t payload[] = {0x42};
	struct roci_radio_status status;

#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
	zassert_ok(gpio_emul_input_set(rf_en.port, rf_en.pin, 1));
	zassert_ok(roci_radio_check_tx_permission());
#endif
	zassert_equal(roci_radio_send(payload, sizeof(payload)), -ENODEV);
	zassert_ok(roci_radio_get_status(&status));
	zassert_false(status.available);
	zassert_false(status.tx_allowed);
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
	zassert_equal(status.rf_en, 1);
	/* The default checks live input; the optional latch remembers the release. */
	zassert_ok(gpio_emul_input_set(rf_en.port, rf_en.pin, 0));
	zassert_equal(roci_radio_check_tx_permission(),
		      IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) ? 0 : -EACCES);
	zassert_equal(roci_radio_send(payload, sizeof(payload)),
		      IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) ? -ENODEV : -EACCES);
#endif
}

ZTEST(radio, test_receive_does_not_fabricate_data)
{
	uint8_t buffer[] = {0x55, 0xaa};
	const uint8_t expected[] = {0x55, 0xaa};

	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_FOREVER), -ENODEV);
	zassert_mem_equal(buffer, expected, sizeof(buffer));
}

ZTEST(radio, test_large_receive_buffer_is_valid_and_unchanged)
{
	uint8_t buffer[256];
	uint8_t expected[sizeof(buffer)];

	memset(buffer, 0xa5, sizeof(buffer));
	memset(expected, 0xa5, sizeof(expected));
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_NO_WAIT), -ENODEV);
	zassert_mem_equal(buffer, expected, sizeof(buffer));
}

ZTEST(radio, test_invalid_arguments)
{
	uint8_t buffer = 0;

	zassert_equal(roci_radio_get_status(NULL), -EINVAL);
	zassert_equal(roci_radio_send(NULL, 1U), -EINVAL);
	zassert_equal(roci_radio_send(&buffer, 0U), -EINVAL);
	zassert_equal(roci_radio_send(&buffer, 256U), -EMSGSIZE);
	zassert_equal(roci_radio_receive(NULL, 1U, K_NO_WAIT), -EINVAL);
	zassert_equal(roci_radio_receive(&buffer, 0U, K_NO_WAIT), -EINVAL);
}

ZTEST_SUITE(radio, NULL, radio_setup, radio_before, NULL, NULL);
