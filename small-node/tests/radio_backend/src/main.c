/* SPDX-License-Identifier: Apache-2.0 */
#include "services/roci_radio.h"
#include <zephyr/drivers/lora.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/ztest.h>
#include <errno.h>
#include <string.h>

static const struct gpio_dt_spec rf = GPIO_DT_SPEC_GET(DT_PATH(zephyr_user), rf_en_gpios);
static int config_result, send_result, recv_result;
static uint32_t send_calls;
static uint8_t rx_capacity;
static bool configured_tx, check_busy;

static int fake_config(const struct device *dev, struct lora_modem_config *config)
{
	ARG_UNUSED(dev);
	configured_tx = config->tx;
	zassert_equal(config->frequency, CONFIG_ROCI_LORA_FREQUENCY);
	return config_result;
}

static int fake_send(const struct device *dev, uint8_t *bytes, uint32_t length)
{
	ARG_UNUSED(dev);
	zassert_true(configured_tx);
	zassert_equal(bytes[0], 0x42);
	zassert_equal(length, 1);
	send_calls++;
	return send_result;
}

static int fake_receive(const struct device *dev, uint8_t *bytes, uint8_t size, k_timeout_t timeout,
			int16_t *rssi, int8_t *snr)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(timeout);
	zassert_false(configured_tx);
	rx_capacity = size;
	if (check_busy) {
		struct roci_radio_status status;
		const uint8_t payload = 0x42;

		zassert_equal(roci_radio_send(&payload, 1), -EBUSY);
		zassert_equal(roci_radio_get_status(&status), -EBUSY);
	}
	/* Deliberately dirty the staging buffer, including on an error. */
	memset(bytes, 0x42, size);
	*rssi = -80;
	*snr = 9;
	return recv_result;
}

static const struct lora_driver_api fake_api = {
	.config = fake_config,
	.send = fake_send,
	.recv = fake_receive,
};
DEVICE_DT_DEFINE(DT_NODELABEL(test_lora), NULL, NULL, NULL, NULL, POST_KERNEL,
		 CONFIG_LORA_INIT_PRIORITY, &fake_api);

static void *setup(void)
{
	zassert_ok(roci_radio_init());
	return NULL;
}

static void before(void *fixture)
{
	ARG_UNUSED(fixture);
	zassert_ok(gpio_emul_input_set(rf.port, rf.pin, 1));
	config_result = send_result = 0;
	recv_result = 3;
	send_calls = 0;
	check_busy = false;
}

ZTEST(backend, test_available_and_live_permission)
{
	struct roci_radio_status status;
	const uint8_t payload = 0x42;

	zassert_ok(roci_radio_get_status(&status));
	zassert_true(status.available);
	zassert_true(status.tx_allowed);
	zassert_ok(gpio_emul_input_set(rf.port, rf.pin, 0));
	zassert_equal(roci_radio_send(&payload, 1), -EACCES);
	zassert_equal(send_calls, 0);
	zassert_ok(roci_radio_get_status(&status));
	zassert_false(status.tx_allowed);
}

ZTEST(backend, test_send_reaches_backend_and_counts_success)
{
	const uint8_t payload = 0x42;
	struct roci_radio_status a, b;

	zassert_ok(roci_radio_get_status(&a));
	zassert_ok(roci_radio_send(&payload, 1));
	zassert_equal(send_calls, 1);
	zassert_ok(roci_radio_get_status(&b));
	zassert_equal(b.tx_packets, a.tx_packets + 1);
}

ZTEST(backend, test_config_error_propagates_without_sending)
{
	const uint8_t payload = 0x42;
	struct roci_radio_status status;

	config_result = -EIO;
	zassert_equal(roci_radio_send(&payload, 1), -EIO);
	zassert_equal(send_calls, 0);
	zassert_ok(roci_radio_get_status(&status));
	zassert_equal(status.last_error, -EIO);
}

ZTEST(backend, test_large_receive_capacity_and_metrics)
{
	uint8_t buffer[300];
	struct roci_radio_status a, b;

	memset(buffer, 0xA5, sizeof(buffer));
	zassert_ok(roci_radio_get_status(&a));
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_MSEC(10)), 3);
	zassert_equal(rx_capacity, 255);
	zassert_equal(buffer[0], 0x42);
	zassert_equal(buffer[3], 0xA5);
	zassert_equal(buffer[299], 0xA5);
	zassert_ok(roci_radio_get_status(&b));
	zassert_equal(b.rx_packets, a.rx_packets + 1);
	zassert_equal(b.last_rssi, -80);
	zassert_equal(b.last_snr, 9);
}

ZTEST(backend, test_receive_error_preserves_caller_buffer)
{
	uint8_t buffer[8];
	uint8_t expected[8];
	struct roci_radio_status a, b;

	memset(buffer, 0xA5, sizeof(buffer));
	memcpy(expected, buffer, sizeof(buffer));
	recv_result = -ETIMEDOUT;
	zassert_ok(roci_radio_get_status(&a));
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_MSEC(1)), -ETIMEDOUT);
	zassert_mem_equal(buffer, expected, sizeof(buffer));
	zassert_ok(roci_radio_get_status(&b));
	zassert_equal(b.errors, a.errors + 1);
	zassert_equal(b.last_error, -ETIMEDOUT);
}

ZTEST(backend, test_active_receive_rejects_overlapping_service_calls)
{
	uint8_t buffer[8];

	check_busy = true;
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_MSEC(10)), 3);
}

ZTEST_SUITE(backend, NULL, setup, before, NULL, NULL);
