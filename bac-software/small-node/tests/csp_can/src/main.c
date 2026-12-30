/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#include <zephyr/device.h>
#include <zephyr/drivers/can.h>
#include <zephyr/drivers/can/can_fake.h>
#include <zephyr/fff.h>
#include <zephyr/irq_offload.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/util.h>
#include <zephyr/ztest.h>

#include <csp/csp.h>
#include <csp/csp_iflist.h>
#include <csp/interfaces/csp_if_can.h>

#include <bac/csp_ports.h>

#include "csp_setup.h"

DEFINE_FFF_GLOBALS;

#define BOUND_MS    CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS
/* A relative Zephyr timeout ends up to one tick late. */
#define LATE_MS     k_ticks_to_ms_ceil32(1)
#define UNICAST_DST 5
#define MAX_FRAMES  32

static const struct device *const can_dev = DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus));

/* The frames the fake controller holds, each until the test completes it. */
static struct {
	can_tx_callback_t callback;
	void *user_data;
	bool completed;
} frames[MAX_FRAMES];
static atomic_t frame_count;

static int sync_status;

struct completion {
	size_t frame;
	int status;
};

K_THREAD_STACK_DEFINE(sender_stack, 2048);
static struct k_thread sender_thread;
static int sender_ret;
static atomic_t sender_done;

static int core_clock(const struct device *dev, uint32_t *rate)
{
	ARG_UNUSED(dev);
	*rate = MHZ(80);
	return 0;
}

static int hold_frame(const struct device *dev, const struct can_frame *frame, k_timeout_t timeout,
		      can_tx_callback_t callback, void *user_data)
{
	const atomic_val_t i = atomic_inc(&frame_count);

	ARG_UNUSED(dev);
	ARG_UNUSED(frame);
	ARG_UNUSED(timeout);
	if (i >= MAX_FRAMES) {
		return -ENOSPC;
	}
	frames[i].callback = callback;
	frames[i].user_data = user_data;
	frames[i].completed = false;
	return 0;
}

static int send_at_once(const struct device *dev, const struct can_frame *frame,
			k_timeout_t timeout, can_tx_callback_t callback, void *user_data)
{
	ARG_UNUSED(frame);
	ARG_UNUSED(timeout);
	callback(dev, sync_status, user_data);
	return 0;
}

static void complete_isr(const void *arg)
{
	const struct completion *c = arg;

	frames[c->frame].callback(can_dev, c->status, frames[c->frame].user_data);
}

/* Completes a held frame from interrupt context, as the controller's TX interrupt does. */
static void complete(size_t frame, int status)
{
	const struct completion c = {.frame = frame, .status = status};

	zassert_true(frame < (size_t)atomic_get(&frame_count));
	zassert_false(frames[frame].completed);
	frames[frame].completed = true;
	irq_offload(complete_isr, &c);
}

static int tx(void)
{
	static const uint8_t data[2] = {0x5AU, 0xA5U};
	const csp_iface_t *iface = csp_iflist_get_by_name(CSP_IF_CAN_DEFAULT_NAME);
	const csp_can_interface_data_t *ifdata = iface->interface_data;

	return ifdata->tx_func(iface->driver_data, 0x1234U, data, sizeof(data));
}

static void sender(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);
	sender_ret = tx();
	atomic_set(&sender_done, 1);
}

static void start_sender(void)
{
	atomic_clear(&sender_done);
	k_thread_create(&sender_thread, sender_stack, K_THREAD_STACK_SIZEOF(sender_stack), sender,
			NULL, NULL, NULL, K_PRIO_PREEMPT(1), 0, K_NO_WAIT);
}

static void wait_for_frames(atomic_val_t count)
{
	for (int ms = 0; ms < BOUND_MS && atomic_get(&frame_count) < count; ms++) {
		k_sleep(K_MSEC(1));
	}
	zassert_equal(atomic_get(&frame_count), count);
}

static void *csp_can_setup(void)
{
	fake_can_get_core_clock_fake.custom_fake = core_clock;
	zassert_ok(bac_csp_init());
	return NULL;
}

static void csp_can_before(void *fixture)
{
	ARG_UNUSED(fixture);
	fake_can_send_fake.custom_fake = hold_frame;
}

static void csp_can_after(void *fixture)
{
	ARG_UNUSED(fixture);
	/* can_stop() fails the frames still in the mailboxes with -ENETDOWN. */
	for (size_t i = 0; i < (size_t)atomic_get(&frame_count); i++) {
		if (!frames[i].completed) {
			complete(i, -ENETDOWN);
		}
	}
	atomic_clear(&frame_count);
}

ZTEST_SUITE(roci_csp_can, NULL, csp_can_setup, csp_can_before, csp_can_after, NULL);

ZTEST(roci_csp_can, test_a_frame_that_never_completes_fails_after_the_bound)
{
	const int64_t start = k_uptime_get();

	zassert_equal(tx(), CSP_ERR_TIMEDOUT);

	const int64_t waited = k_uptime_get() - start;

	zassert_true(waited >= BOUND_MS && waited <= BOUND_MS + LATE_MS, "waited %lld ms",
		     (long long)waited);
	zassert_equal(atomic_get(&frame_count), 1);
}

ZTEST(roci_csp_can, test_a_late_frame_does_not_wake_the_next_sender)
{
	zassert_equal(tx(), CSP_ERR_TIMEDOUT);

	start_sender();
	wait_for_frames(2);
	complete(0, 0);
	k_sleep(K_MSEC(BOUND_MS / 4));
	zassert_false(atomic_get(&sender_done), "the first frame, late, woke the second sender");

	complete(1, 0);
	zassert_ok(k_thread_join(&sender_thread, K_MSEC(BOUND_MS)));
	zassert_equal(sender_ret, 0);
}

ZTEST(roci_csp_can, test_the_status_of_a_completed_frame_comes_back)
{
	fake_can_send_fake.custom_fake = send_at_once;
	sync_status = 0;
	zassert_equal(tx(), 0);
	sync_status = -EIO;
	zassert_equal(tx(), -EIO);
}

ZTEST(roci_csp_can, test_a_refused_frame_fails_at_once_and_keeps_no_wait)
{
	const int64_t start = k_uptime_get();

	fake_can_send_fake.custom_fake = NULL;
	fake_can_send_fake.return_val = -EAGAIN;
	for (int i = 0; i < MAX_FRAMES; i++) {
		zassert_equal(tx(), -EAGAIN);
	}
	zassert_true(k_uptime_get() - start <= 1, "a refused frame waited");

	fake_can_send_fake.custom_fake = send_at_once;
	sync_status = 0;
	zassert_equal(tx(), 0, "a refused frame kept its wait");
}

ZTEST(roci_csp_can, test_with_every_wait_held_a_send_fails_after_the_bound)
{
	int held = 0;
	int ret = tx();

	while (ret == CSP_ERR_TIMEDOUT && held < MAX_FRAMES) {
		held++;
		ret = tx();
	}
	zassert_equal(ret, CSP_ERR_NOBUFS, "after %d frames given up on", held);
	zassert_true(held > 3, "%d waits, fewer than the three bxCAN mailboxes need", held);
	zassert_equal(atomic_get(&frame_count), held, "the refused send reached the controller");

	const int64_t start = k_uptime_get();

	zassert_equal(tx(), CSP_ERR_NOBUFS);
	zassert_true(k_uptime_get() - start >= BOUND_MS, "gave up before the bound");

	complete(0, 0);
	fake_can_send_fake.custom_fake = send_at_once;
	sync_status = 0;
	zassert_equal(tx(), 0, "a late frame did not give its wait back");
}

ZTEST(roci_csp_can, test_a_packet_on_a_silent_bus_is_dropped_and_counted)
{
	uint32_t tx_before;
	uint32_t rx_before;
	uint32_t err_before;
	uint32_t tx_after;
	uint32_t rx_after;
	uint32_t err_after;
	const int free_before = csp_buffer_remaining();
	csp_conn_t *conn = csp_connect(CSP_PRIO_NORM, UNICAST_DST, BAC_PORT_SYNC, 0, CSP_O_NONE);

	zassert_not_null(conn);

	csp_packet_t *pkt = csp_buffer_get(16);

	zassert_not_null(pkt);
	(void)memset(pkt->data, 0xA5, 16);
	pkt->length = 16U;
	bac_csp_get_stats(&tx_before, &rx_before, &err_before);

	const int64_t start = k_uptime_get();

	roci_csp_send(conn, pkt);

	const int64_t waited = k_uptime_get() - start;

	csp_close(conn);
	bac_csp_get_stats(&tx_after, &rx_after, &err_after);
	zassert_true(waited >= BOUND_MS && waited <= BOUND_MS + LATE_MS, "waited %lld ms",
		     (long long)waited);
	zassert_equal(atomic_get(&frame_count), 1, "the packet went past its first frame");
	zassert_equal(tx_after, tx_before);
	zassert_true(err_after > err_before, "the dropped packet was not counted");
	zassert_equal(csp_buffer_remaining(), free_before, "the dropped packet was not freed");
}
