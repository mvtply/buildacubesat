/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_radio.h"

#include <errno.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <string.h>

#if defined(CONFIG_ROCI_RADIO_LORA_BACKEND)
#include <zephyr/drivers/lora.h>
#define RADIO_NODE DT_ALIAS(lora0)
BUILD_ASSERT(DT_NODE_HAS_STATUS(RADIO_NODE, okay), "LoRa backend requires an enabled lora0 alias");
static const struct device *const radio = DEVICE_DT_GET(RADIO_NODE);
static K_SEM_DEFINE(backend_lock, 1, 1);
static struct roci_radio_status counters;
#if defined(CONFIG_ROCI_LR2021)
#include <roci/lr2021.h>
/* cppcheck-suppress syntaxError ; resolved by Zephyr's devicetree generator. */
#if DT_NODE_HAS_COMPAT(RADIO_NODE, bac_lr2021)
BUILD_ASSERT(CONFIG_ROCI_LORA_TX_POWER == DT_PROP(RADIO_NODE, tx_power_dbm),
	     "ROCI_LORA_TX_POWER must match lora0 tx-power-dbm");
#endif
#endif

static bool backend_available(void)
{
#if defined(CONFIG_ROCI_LR2021)
	if (DT_NODE_HAS_COMPAT(RADIO_NODE, bac_lr2021)) {
		return roci_lr2021_available(radio);
	}
#endif
	return device_is_ready(radio);
}

static int configure_backend(bool transmit)
{
	struct lora_modem_config config = {
		.frequency = CONFIG_ROCI_LORA_FREQUENCY,
		.bandwidth = BW_125_KHZ,
		.datarate = CONFIG_ROCI_LORA_SF,
		.coding_rate = CR_4_5,
		.preamble_len = 8,
		.tx_power = CONFIG_ROCI_LORA_TX_POWER,
		.tx = transmit,
	};

	return backend_available() ? lora_config(radio, &config) : -ENODEV;
}

#if defined(CONFIG_ROCI_LR2021)
static int tx_guard(void *context)
{
	ARG_UNUSED(context);
	return roci_radio_check_tx_permission();
}
#endif

static void count_result(int ret, bool transmit)
{
	counters.last_error = ret < 0 ? ret : 0;
	if (ret < 0) {
		counters.errors++;
	} else if (transmit) {
		counters.tx_packets++;
	} else {
		counters.rx_packets++;
	}
}
#endif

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
#if defined(CONFIG_ROCI_RADIO_LORA_BACKEND)
	if (!backend_available()) {
		return -ENODEV;
	}
#if defined(CONFIG_ROCI_LR2021)
	if (DT_NODE_HAS_COMPAT(RADIO_NODE, bac_lr2021)) {
		return roci_lr2021_set_tx_guard(radio, tx_guard, NULL);
	}
#endif
	return 0;
#else
	return -ENODEV;
#endif
}

int roci_radio_check_tx_permission(void)
{
	if (k_is_in_isr()) {
		return -EWOULDBLOCK;
	}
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
	memset(status, 0, sizeof(*status));
#if defined(CONFIG_ROCI_RADIO_LORA_BACKEND)
	if (k_is_in_isr()) {
		return -EWOULDBLOCK;
	}
	if (k_sem_take(&backend_lock, K_NO_WAIT) != 0) {
		return -EBUSY;
	}
	*status = counters;
	status->available = backend_available();
	k_sem_give(&backend_lock);
#else
	status->available = false;
#endif
	status->tx_allowed = false;
	status->rf_en = roci_radio_read_rf_en();
	status->tx_allowed = status->available && status->rf_en > 0;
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
#if defined(CONFIG_ROCI_RADIO_LORA_BACKEND)
	if (k_sem_take(&backend_lock, K_NO_WAIT) != 0) {
		return -EBUSY;
	}
	ret = configure_backend(true);
	if (ret == 0) {
		ret = lora_send(radio, (uint8_t *)data, (uint32_t)length);
	}
	count_result(ret, true);
	k_sem_give(&backend_lock);
	return ret;
#else
	return -ENODEV;
#endif
}

int roci_radio_receive(uint8_t *data, size_t capacity, k_timeout_t timeout)
{
	if (data == NULL || capacity == 0U) {
		return -EINVAL;
	}
#if defined(CONFIG_ROCI_RADIO_LORA_BACKEND)
	uint8_t packet[255];
	int16_t rssi = 0;
	int8_t snr = 0;
	int ret;

	if (k_is_in_isr()) {
		return -EWOULDBLOCK;
	}
	if (k_sem_take(&backend_lock, K_NO_WAIT) != 0) {
		return -EBUSY;
	}
	ret = configure_backend(false);
	if (ret == 0) {
		ret = lora_recv(radio, packet, (uint8_t)MIN(capacity, sizeof(packet)), timeout,
				&rssi, &snr);
	}
	if (ret >= 0) {
		memcpy(data, packet, (size_t)ret);
		counters.last_rssi = rssi;
		counters.last_snr = snr;
	}
	count_result(ret, false);
	k_sem_give(&backend_lock);
	return ret;
#else
	ARG_UNUSED(timeout);
	return -ENODEV;
#endif
}
