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
static bool backend_available = true, fail_send_backend, fail_rx_backend;
static unsigned receives;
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
	if (fail_send_backend) {
		backend_available = false;
	}
	return send_result;
}

int roci_radio_receive(uint8_t *data, size_t capacity, k_timeout_t timeout)
{
	ARG_UNUSED(data);
	ARG_UNUSED(capacity);
	receives++;
	observed_window = timeout;
	k_sem_give(&rx_entered);
	(void)k_sem_take(&rx_release, K_FOREVER);
	if (fail_rx_backend) {
		backend_available = false;
		return -EIO;
	}
	return -ETIMEDOUT;
}

int roci_radio_get_status(struct roci_radio_status *snapshot)
{
	memset(snapshot, 0, sizeof(*snapshot));
	snapshot->available = backend_available;
	return 0;
}

static void check_unavailable_backend(bool during_tx)
{
	k_sem_reset(&rx_entered);
	k_sem_reset(&rx_release);
	zassert_ok(roci_link_init(&link, 1));
	link.ready = true;
	link.peer = 2;
	uint8_t payload = 42;

	zassert_ok(roci_link_submit(&link, &payload, 1));
	memset(&status, 0, sizeof(status));
	memset(&host, 0, sizeof(host));
	backend_available = true;
	fail_send_backend = during_tx;
	fail_rx_backend = !during_tx;
	permission_result = during_tx ? 0 : -EACCES;
	send_result = -EIO;
	unsigned before_rx = receives;

	k_thread_create(&air_thread, air_stack, K_THREAD_STACK_SIZEOF(air_stack), air_task, NULL,
			NULL, NULL, 8, 0, K_NO_WAIT);
	if (!during_tx) {
		zassert_ok(k_sem_take(&rx_entered, K_SECONDS(2)));
		k_sem_give(&rx_release);
	}
	int joined = k_thread_join(&air_thread, K_SECONDS(2));

	if (joined != 0) {
		k_thread_abort(&air_thread);
	}
	zassert_ok(joined, "Unavailable radio must terminate its forwarding session");
	unsigned after_tx = sends, after_rx = receives;

	k_sleep(K_MSEC(10));
	zassert_equal(sends, after_tx, "TX retries continued against an unavailable driver");
	zassert_equal(receives, after_rx, "RX retries continued against an unavailable driver");
	zassert_equal(receives - before_rx, during_tx ? 0 : 1, "RX attempted after fatal TX");
	struct roci_forward_status snapshot;

	zassert_ok(roci_forward_get_status(&snapshot));
	zassert_false(snapshot.ready);
	zassert_equal(snapshot.error, -ENODEV);
	zassert_equal(snapshot.queued, 1, "Pending data was silently discarded");
	zassert_equal(snapshot.delivered, 0, "Failure was falsely reported as delivery");
	zassert_equal(snapshot.radio_errors, 1, "Radio errors grew after the worker stopped");
	uint8_t request[5] = {0}, response[ROCI_FORWARD_RESPONSE_MAX];

	zassert_equal(roci_forward_rpc(&host, &link, request, sizeof(request), response,
				       sizeof(response)),
		      7);
	zassert_equal((int16_t)((uint16_t)response[5] | (uint16_t)response[6] << 8), -ENODEV,
		      "The still-running CSP client must see the failed session");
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
	check_unavailable_backend(true);
	check_unavailable_backend(false);
	k_thread_abort(&client_thread);
}
ZTEST_SUITE(forward_runtime, NULL, NULL, NULL, NULL, NULL);
