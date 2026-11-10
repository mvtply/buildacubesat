/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_t6.h"

#include <zephyr/kernel.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/util.h>

#include <csp/csp.h>
#include <csp/csp_iflist.h>
#include <csp/interfaces/csp_if_can.h>

LOG_MODULE_REGISTER(roci_t6, CONFIG_LOG_DEFAULT_LEVEL);

#define T6_PROBE_MS    10
#define T6_SAMPLE_MS   1
#define T6_BASELINE_MS (10 * T6_PROBE_MS)
#define T6_WINDOW_US   ((int64_t)CONFIG_ROCI_TEST_T6_WINDOW_MS * 1000)
#define T6_TARGET_US   ((int64_t)CONFIG_ROCI_TEST_T6_TARGET_MS * 1000)

static const struct device *const can1_dev = DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus));
static const struct gpio_dt_spec can1_stb = GPIO_DT_SPEC_GET(DT_NODELABEL(can1_phy), standby_gpios);

static atomic_t probing;
static atomic_t bus_off_count;
static int64_t bus_off_ticks;

static const char *const verdict_str[] = {
	[ROCI_T6_PASS] = "PASS",
	[ROCI_T6_NOT_READY] = "CAN1 is not the route, CAN2 is not open, or STB could not be set",
	[ROCI_T6_NO_BASELINE] = "no packet acknowledged on CAN1 before the fault",
	[ROCI_T6_NO_BUS_OFF] = "CAN1 never reached BUS_OFF",
	[ROCI_T6_NO_SWITCH] = "the route never moved to CAN2",
	[ROCI_T6_NO_ACK] = "no packet acknowledged on CAN2",
	[ROCI_T6_ROUTE_LEFT] = "the route left CAN2",
	[ROCI_T6_SLOW] = "first packet on CAN2 later than the target",
};

void roci_t6_timeline_init(struct roci_t6_timeline *tl)
{
	*tl = (struct roci_t6_timeline){
		.bus_off_us = ROCI_T6_NEVER,
		.switch_us = ROCI_T6_NEVER,
		.ack_us = ROCI_T6_NEVER,
		.left_us = ROCI_T6_NEVER,
	};
}

void roci_t6_sample(struct roci_t6_timeline *tl, int64_t now_us, bool on_can2, bool can2_acked)
{
	if (on_can2 && tl->switch_us == ROCI_T6_NEVER) {
		tl->switch_us = now_us;
	}
	if (!on_can2 && tl->switch_us != ROCI_T6_NEVER && tl->left_us == ROCI_T6_NEVER) {
		tl->left_us = now_us;
	}
	if (can2_acked && tl->ack_us == ROCI_T6_NEVER) {
		tl->ack_us = now_us;
	}
}

enum roci_t6_verdict roci_t6_judge(const struct roci_t6_timeline *tl, int64_t target_us)
{
	if (tl->bus_off_us == ROCI_T6_NEVER) {
		return ROCI_T6_NO_BUS_OFF;
	}
	if (tl->switch_us == ROCI_T6_NEVER) {
		return ROCI_T6_NO_SWITCH;
	}
	if (tl->ack_us == ROCI_T6_NEVER) {
		return ROCI_T6_NO_ACK;
	}
	if (tl->left_us != ROCI_T6_NEVER) {
		return ROCI_T6_ROUTE_LEFT;
	}
	return (tl->ack_us > target_us) ? ROCI_T6_SLOW : ROCI_T6_PASS;
}

const char *roci_t6_verdict_str(enum roci_t6_verdict verdict)
{
	__ASSERT_NO_MSG((size_t)verdict < ARRAY_SIZE(verdict_str));
	return verdict_str[verdict];
}

void roci_t6_can1_state(const struct device *dev, enum can_state state,
			struct can_bus_err_cnt err_cnt, void *user_data)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(err_cnt);
	ARG_UNUSED(user_data);

	if (state != CAN_STATE_BUS_OFF) {
		return;
	}
	if (atomic_get(&bus_off_count) == 0) {
		bus_off_ticks = k_uptime_ticks();
	}
	(void)atomic_inc(&bus_off_count);
}

static void probe_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	while (true) {
		if (atomic_get(&probing) != 0) {
			csp_ping_noreply(CONFIG_BAC_PEER_ADDRESS);
		}
		k_sleep(K_MSEC(T6_PROBE_MS));
	}
}

K_THREAD_DEFINE(roci_t6_probe, 1024, probe_task, NULL, NULL, NULL, 7, 0, 0);

static bool sent_since(const csp_iface_t *iface, uint32_t tx0)
{
	return iface->tx != tx0;
}

static int64_t us_since(int64_t t0)
{
	return (int64_t)k_ticks_to_us_floor64((uint64_t)(k_uptime_ticks() - t0));
}

static void observe(struct roci_t6_timeline *tl, const csp_iface_t *can1, const csp_iface_t *can2,
		    int64_t t0, uint32_t can2_tx0, int64_t until_us)
{
	for (int64_t now = us_since(t0); now < until_us; now = us_since(t0)) {
		roci_t6_sample(tl, now, (can2->is_default != 0U) && (can1->is_default == 0U),
			       sent_since(can2, can2_tx0));
		k_sleep(K_MSEC(T6_SAMPLE_MS));
	}
}

static void log_event(const char *what, int64_t us)
{
	if (us == ROCI_T6_NEVER) {
		LOG_INF("T6: %s never", what);
	} else {
		LOG_INF("T6: %s at +%u us", what, (uint32_t)us);
	}
}

static enum roci_t6_verdict report(enum roci_t6_verdict verdict)
{
	atomic_set(&probing, 0);
	if (verdict == ROCI_T6_PASS) {
		LOG_INF("T6 PASS");
	} else {
		LOG_ERR("T6 FAIL: %s", roci_t6_verdict_str(verdict));
	}
	return verdict;
}

enum roci_t6_verdict roci_t6_run(struct roci_t6_timeline *tl)
{
	const csp_iface_t *const can1 = csp_iflist_get_by_name(CSP_IF_CAN_DEFAULT_NAME);
	const csp_iface_t *const can2 = csp_iflist_get_by_name("CAN2");

	roci_t6_timeline_init(tl);
	k_sleep(K_SECONDS(CONFIG_ROCI_TEST_T6_SETTLE_S));
	LOG_INF("=== T6: CAN pair failover, target %d ms ===", CONFIG_ROCI_TEST_T6_TARGET_MS);
	if ((can1 == NULL) || (can2 == NULL) || (can1->is_default == 0U) ||
	    (can2->is_default != 0U)) {
		return report(ROCI_T6_NOT_READY);
	}

	const uint32_t can1_tx0 = can1->tx;

	atomic_set(&probing, 1);
	k_sleep(K_MSEC(T6_BASELINE_MS));
	if (!sent_since(can1, can1_tx0)) {
		return report(ROCI_T6_NO_BASELINE);
	}

	const uint32_t can2_tx0 = can2->tx;
	const int64_t t0 = k_uptime_ticks();

	atomic_set(&bus_off_count, 0);
	can_set_state_change_callback(can1_dev, roci_t6_can1_state, NULL);
	if (gpio_pin_set_dt(&can1_stb, 1) != 0) {
		can_set_state_change_callback(can1_dev, NULL, NULL);
		return report(ROCI_T6_NOT_READY);
	}
	LOG_INF("T6: CAN1 STB high at uptime %u ms", (uint32_t)k_ticks_to_ms_floor64((uint64_t)t0));
	observe(tl, can1, can2, t0, can2_tx0, T6_WINDOW_US);
	(void)gpio_pin_set_dt(&can1_stb, 0);
	LOG_INF("T6: CAN1 STB released at +%u us", (uint32_t)us_since(t0));
	observe(tl, can1, can2, t0, can2_tx0, 2 * T6_WINDOW_US);
	can_set_state_change_callback(can1_dev, NULL, NULL);

	tl->bus_off_count = (uint32_t)atomic_get(&bus_off_count);
	if (tl->bus_off_count != 0U) {
		tl->bus_off_us = (int64_t)k_ticks_to_us_floor64((uint64_t)(bus_off_ticks - t0));
	}
	log_event("CAN1 BUS_OFF", tl->bus_off_us);
	log_event("route on CAN2", tl->switch_us);
	log_event("first packet acknowledged on CAN2", tl->ack_us);
	log_event("route left CAN2", tl->left_us);
	LOG_INF("T6: CAN1 entered BUS_OFF %u times", tl->bus_off_count);
	return report(roci_t6_judge(tl, T6_TARGET_US));
}
