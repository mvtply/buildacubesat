/* SPDX-License-Identifier: Apache-2.0 */
#include "services/roci_radio.h"
#include <zephyr/drivers/lora.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/ztest.h>
#include <errno.h>
#include <string.h>

static const struct gpio_dt_spec rf = GPIO_DT_SPEC_GET(DT_PATH(zephyr_user), rf_en_gpios);
static int config_result, send_result, recv_result;
static uint32_t send_calls, recv_calls;
static uint8_t rx_capacity;
static bool configured_tx, check_busy, block_receive, lose_backend;
static K_SEM_DEFINE(receive_entered, 0, 1);
static K_SEM_DEFINE(receive_release, 0, 1);
static K_THREAD_STACK_DEFINE(receive_stack, 2048);
static struct k_thread receive_thread;
static int thread_result;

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
	zassert_false(K_TIMEOUT_EQ(timeout, K_FOREVER));
	recv_calls++;
	zassert_false(configured_tx);
	rx_capacity = size;
	if (block_receive) {
		k_sem_give(&receive_entered);
		zassert_ok(k_sem_take(&receive_release, K_SECONDS(1)));
	}
	if (check_busy) {
		struct roci_radio_status status;
		const uint8_t payload = 0x42;

		zassert_equal(roci_radio_send(&payload, 1), -EBUSY);
		zassert_ok(roci_radio_get_status(&status));
		zassert_true(status.available);
	}
	if (lose_backend) {
		dev->state->init_res = EIO;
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
	/* Before any release is observed, even the latch build must fail closed. */
	zassert_ok(gpio_emul_input_set(rf.port, rf.pin, 0));
	zassert_equal(roci_radio_check_tx_permission(), -EACCES);
	zassert_ok(gpio_emul_input_set(rf.port, rf.pin, 1));
	zassert_ok(roci_radio_check_tx_permission());
	zassert_ok(gpio_emul_input_set(rf.port, rf.pin, 0));
	zassert_equal(roci_radio_check_tx_permission(),
		      IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) ? 0 : -EACCES);
	printk("RF_EN startup sequence: low -> high -> low PASS\n");
	return NULL;
}

static void before(void *fixture)
{
	ARG_UNUSED(fixture);
	zassert_ok(gpio_emul_input_set(rf.port, rf.pin, 1));
	config_result = send_result = 0;
	recv_result = 3;
	send_calls = recv_calls = 0;
	check_busy = block_receive = lose_backend = false;
	DEVICE_DT_GET(DT_NODELABEL(test_lora))->state->init_res = 0;
	k_sem_reset(&receive_entered);
	k_sem_reset(&receive_release);
}

ZTEST(backend, test_available_and_live_permission)
{
	struct roci_radio_status status;
	const uint8_t payload = 0x42;

	zassert_ok(roci_radio_get_status(&status));
	zassert_true(status.available);
	zassert_true(status.tx_allowed);
	zassert_ok(gpio_emul_input_set(rf.port, rf.pin, 0));
	if (IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH)) {
		zassert_ok(roci_radio_send(&payload, 1));
		zassert_equal(send_calls, 1);
		zassert_ok(roci_radio_get_status(&status));
		zassert_true(status.tx_allowed);
		zassert_true(status.rf_en_latched);
		zassert_equal(status.rf_en, 0);
	} else {
		zassert_equal(roci_radio_send(&payload, 1), -EACCES);
		zassert_equal(send_calls, 0);
		zassert_ok(roci_radio_get_status(&status));
		zassert_false(status.tx_allowed);
		zassert_false(status.rf_en_latched);
	}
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
	zassert_equal(b.errors, a.errors);
	zassert_equal(b.last_error, a.last_error);
	zassert_equal(b.rx_timeouts, a.rx_timeouts + 1);
}

ZTEST(backend, test_rx_timeout_with_unavailable_backend_is_error)
{
	uint8_t buffer[8];
	struct roci_radio_status a, b;

	lose_backend = true;
	recv_result = -ETIMEDOUT;
	zassert_ok(roci_radio_get_status(&a));
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_MSEC(1)), -ETIMEDOUT);
	zassert_ok(roci_radio_get_status(&b));
	zassert_false(b.available);
	zassert_equal(b.errors, a.errors + 1);
	zassert_equal(b.rx_timeouts, a.rx_timeouts);
	zassert_equal(b.last_error, -ETIMEDOUT);
}

ZTEST(backend, test_active_receive_rejects_overlapping_service_calls)
{
	uint8_t buffer[8];

	check_busy = true;
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_MSEC(10)), 3);
}

ZTEST(backend, test_forever_rejected_without_backend_call)
{
	uint8_t buffer[8] = {0xA5};

	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_FOREVER), -EINVAL);
	zassert_equal(recv_calls, 0);
	zassert_equal(buffer[0], 0xA5);
}

ZTEST(backend, test_rx_error_is_not_a_timeout)
{
	uint8_t buffer[8];
	struct roci_radio_status a, b;

	recv_result = -EIO;
	zassert_ok(roci_radio_get_status(&a));
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_MSEC(10)), -EIO);
	zassert_ok(roci_radio_get_status(&b));
	zassert_equal(b.errors, a.errors + 1);
	zassert_equal(b.rx_timeouts, a.rx_timeouts);
	zassert_equal(b.last_error, -EIO);
}

ZTEST(backend, test_nonblocking_empty_rx_is_not_an_error)
{
	uint8_t buffer[8];
	struct roci_radio_status a, b;

	recv_result = -EAGAIN;
	zassert_ok(roci_radio_get_status(&a));
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_NO_WAIT), -EAGAIN);
	zassert_ok(roci_radio_get_status(&b));
	zassert_equal(b.errors, a.errors);
	zassert_equal(b.rx_timeouts, a.rx_timeouts + 1);
}

ZTEST(backend, test_tx_timeout_remains_an_error)
{
	const uint8_t payload = 0x42;
	struct roci_radio_status a, b;

	send_result = -ETIMEDOUT;
	zassert_ok(roci_radio_get_status(&a));
	zassert_equal(roci_radio_send(&payload, 1), -ETIMEDOUT);
	zassert_ok(roci_radio_get_status(&b));
	zassert_equal(b.errors, a.errors + 1);
	zassert_equal(b.rx_timeouts, a.rx_timeouts);
	zassert_equal(b.last_error, -ETIMEDOUT);
}

ZTEST(backend, test_rx_configuration_timeout_is_an_error)
{
	uint8_t buffer[8];
	struct roci_radio_status a, b;

	config_result = -ETIMEDOUT;
	zassert_ok(roci_radio_get_status(&a));
	zassert_equal(roci_radio_receive(buffer, sizeof(buffer), K_MSEC(10)), -ETIMEDOUT);
	zassert_equal(recv_calls, 0);
	zassert_ok(roci_radio_get_status(&b));
	zassert_equal(b.errors, a.errors + 1);
	zassert_equal(b.rx_timeouts, a.rx_timeouts);
}

static void receive_on_thread(void *a, void *b, void *c)
{
	uint8_t buffer[8];

	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	thread_result = roci_radio_receive(buffer, sizeof(buffer), K_MSEC(100));
}

ZTEST(backend, test_status_readable_from_another_thread_during_rx)
{
	const uint8_t payload = 0x42;
	struct roci_radio_status status;

	block_receive = true;
	k_tid_t tid = k_thread_create(&receive_thread, receive_stack,
				      K_THREAD_STACK_SIZEOF(receive_stack), receive_on_thread, NULL,
				      NULL, NULL, K_PRIO_PREEMPT(1), 0, K_NO_WAIT);
	zassert_ok(k_sem_take(&receive_entered, K_SECONDS(1)));
	int status_result = roci_radio_get_status(&status);
	int send_ret = roci_radio_send(&payload, 1);

	/* Release/join before asserting, so failures leave no background worker. */
	k_sem_give(&receive_release);
	zassert_ok(k_thread_join(tid, K_SECONDS(1)));
	zassert_ok(status_result);
	zassert_true(status.available);
	zassert_equal(send_ret, -EBUSY);
	zassert_equal(thread_result, 3);
	zassert_ok(roci_radio_send(&payload, 1));
}

ZTEST(backend, test_recovery_unsupported_by_generic_backend)
{
	zassert_equal(roci_radio_recover(), -ENOTSUP);
}

ZTEST_SUITE(backend, NULL, setup, before, NULL, NULL);
