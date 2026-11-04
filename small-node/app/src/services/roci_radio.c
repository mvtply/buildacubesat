/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_radio.h"

#include <errno.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>

#define RF_EN_NODE             DT_PATH(zephyr_user)
#define ROCI_RADIO_MAX_PAYLOAD 255U

/* cppcheck-suppress syntaxError ; Zephyr devicetree macros are resolved by the
 * build generator, not cppcheck. Both property variants are built and tested. */
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
static const struct gpio_dt_spec rf_en = GPIO_DT_SPEC_GET(RF_EN_NODE, rf_en_gpios);
static bool rf_en_ready;
#endif

static int roci_radio_read_rf_en(void)
{
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
	if (!rf_en_ready) {
		return -ENODEV;
	}
	return gpio_pin_get_dt(&rf_en);
#else
	/* Missing wiring is unknown, never permission to transmit. */
	return -ENODEV;
#endif
}

int roci_radio_init(void)
{
#if DT_NODE_HAS_PROP(RF_EN_NODE, rf_en_gpios)
	int ret;

	if (!gpio_is_ready_dt(&rf_en)) {
		return -ENODEV;
	}
	ret = gpio_pin_configure_dt(&rf_en, GPIO_INPUT);
	if (ret != 0) {
		return ret;
	}
	rf_en_ready = true;
#endif
	return -ENODEV;
}

int roci_radio_check_tx_permission(void)
{
	int state = roci_radio_read_rf_en();

	if (state < 0) {
		return state;
	}
	return state == 0 ? -EACCES : 0;
}

int roci_radio_get_status(struct roci_radio_status *status)
{
	if (status == NULL) {
		return -EINVAL;
	}
	status->available = false;
	status->tx_allowed = false;
	status->rf_en = roci_radio_read_rf_en();
	return 0;
}

int roci_radio_send(const uint8_t *data, size_t length)
{
	int ret;

	if (data == NULL || length == 0U) {
		return -EINVAL;
	}
	if (length > ROCI_RADIO_MAX_PAYLOAD) {
		return -EMSGSIZE;
	}
	ret = roci_radio_check_tx_permission();
	if (ret != 0) {
		return ret;
	}
	/* A high RF_EN cannot turn an absent backend into a successful TX. */
	return -ENODEV;
}

int roci_radio_receive(uint8_t *data, size_t capacity, k_timeout_t timeout)
{
	ARG_UNUSED(timeout);
	if (data == NULL || capacity == 0U) {
		return -EINVAL;
	}
	return -ENODEV;
}
