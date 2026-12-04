/* SPDX-License-Identifier: Apache-2.0 */
/* Include the worker to terminate its private threads after this scheduling test.
 * Radio calls are fakes; the real CSP socket setup and link/RPC core run normally.
 */
#include "../../../app/src/services/roci_forward.c"
#include <zephyr/ztest.h>

static K_SEM_DEFINE(rx_entered, 0, 1);
static K_SEM_DEFINE(rx_release, 0, 1);
static uint32_t sends;
static int permission_result, send_result;
static k_timeout_t observed_window;

int roci_radio_check_tx_permission(void)
{
	return permission_result;
}

int roci_radio_send(const uint8_t *data, size_t length)
{
	ARG_UNUSED(data);
	zassert_true(length > 0);
	sends++;
	/* Longer than the 500 ms retry interval: RX still needs a turn. */
	k_sleep(K_MSEC(600));
	return send_result;
}

int roci_radio_receive(uint8_t *data, size_t capacity, k_timeout_t timeout)
{
	ARG_UNUSED(data);
	ARG_UNUSED(capacity);
	observed_window = timeout;
	k_sem_give(&rx_entered);
	(void)k_sem_take(&rx_release, K_FOREVER);
	return -ETIMEDOUT;
}

ZTEST(forward_runtime, test_slow_transmit_still_receives_before_retry)
{
	permission_result = -EACCES;
	csp_init();
	zassert_ok(roci_forward_start());
	int initial = k_sem_take(&rx_entered, K_SECONDS(2));
	uint32_t inhibited_sends = sends;
	int results[2] = {-EAGAIN, -EAGAIN};
	uint32_t counts[2] = {0};

	/* Change backend outcomes only while the worker is blocked inside RX. */
	for (size_t i = 0; initial == 0 && i < ARRAY_SIZE(results); i++) {
		permission_result = 0;
		send_result = i == 0U ? 0 : -EIO;
		k_sem_give(&rx_release);
		results[i] = k_sem_take(&rx_entered, K_SECONDS(2));
		counts[i] = sends;
		if (results[i] != 0) {
			break;
		}
	}
	/* Always clean up before asserting the result, including on the old bug. */
	k_thread_abort(&air_thread);
	k_thread_abort(&client_thread);
	zassert_ok(initial);
	zassert_equal(inhibited_sends, 0, "TX attempted while permission was denied");
	for (size_t i = 0; i < ARRAY_SIZE(results); i++) {
		zassert_ok(results[i], "No RX opportunity after a slow TX");
		zassert_equal(counts[i], i + 1U, "Retried before entering RX");
	}
	zassert_true(K_TIMEOUT_EQ(observed_window, K_MSEC(1200)),
		     "The configurable RX window was ignored");
	struct roci_forward_status snapshot;

	zassert_ok(roci_forward_get_status(&snapshot));
	zassert_equal(snapshot.radio_errors, 1, "Failed TX must remain visible");
}
ZTEST_SUITE(forward_runtime, NULL, NULL, NULL, NULL, NULL);
