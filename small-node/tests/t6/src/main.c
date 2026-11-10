/* SPDX-License-Identifier: Apache-2.0 */

#include <stdint.h>
#include <string.h>

#include <zephyr/drivers/can.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/ztest.h>

#include <csp/csp.h>
#include <csp/csp_iflist.h>
#include <csp/interfaces/csp_if_can.h>

#include "csp_setup.h"
#include "roci_t6.h"

#define TARGET_US ((int64_t)CONFIG_ROCI_TEST_T6_TARGET_MS * 1000)

static const struct device *const can1_dev = DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus));
static const struct device *const can2_dev = DEVICE_DT_GET(DT_ALIAS(can_redundant));
static const struct gpio_dt_spec stb = GPIO_DT_SPEC_GET(DT_NODELABEL(can1_phy), standby_gpios);

static csp_iface_t *can1;
static csp_iface_t *can2;

/* What CAN1 and the EPS node do once STB goes high. */
enum bus_script {
	BUS_SILENT,
	BUS_OFF_ONLY,
	BUS_FAILOVER,
	BUS_SWITCH,
	BUS_SLOW_SWITCH,
	BUS_SWITCH_BACK,
};

static struct k_thread bus_thread;
static K_THREAD_STACK_DEFINE(bus_stack, 2048);
static enum bus_script script;
static atomic_t stb_went_high;

static int stb_level(void)
{
	return gpio_emul_output_get(stb.port, stb.pin);
}

static void route_to(csp_iface_t *to, csp_iface_t *from)
{
	from->is_default = 0U;
	to->is_default = 1U;
}

static void can1_state(enum can_state state)
{
	roci_t6_can1_state(can1_dev, state, (struct can_bus_err_cnt){0}, NULL);
}

static void bus_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	while (stb_level() == 0) {
		k_sleep(K_MSEC(1));
	}
	atomic_set(&stb_went_high, 1);
	if (script == BUS_SILENT) {
		return;
	}
	can1_state(CAN_STATE_ERROR_PASSIVE);
	can1_state(CAN_STATE_BUS_OFF);
	can1_state(CAN_STATE_ERROR_ACTIVE);
	can1_state(CAN_STATE_BUS_OFF);
	switch (script) {
	case BUS_FAILOVER:
		bac_csp_failover();
		break;
	case BUS_SWITCH:
		route_to(can2, can1);
		break;
	case BUS_SLOW_SWITCH:
		k_sleep(K_MSEC(150));
		route_to(can2, can1);
		break;
	case BUS_SWITCH_BACK:
		route_to(can2, can1);
		k_sleep(K_MSEC(50));
		route_to(can1, can2);
		break;
	default:
		break;
	}
}

static enum roci_t6_verdict run(enum bus_script what, struct roci_t6_timeline *tl)
{
	script = what;
	k_thread_create(&bus_thread, bus_stack, K_THREAD_STACK_SIZEOF(bus_stack), bus_task, NULL,
			NULL, NULL, K_PRIO_PREEMPT(1), 0, K_NO_WAIT);

	const enum roci_t6_verdict verdict = roci_t6_run(tl);

	zassert_ok(k_thread_join(&bus_thread, K_SECONDS(1)));
	return verdict;
}

static struct roci_t6_timeline timeline(int64_t bus_off, int64_t sw, int64_t ack, int64_t left)
{
	return (struct roci_t6_timeline){
		.bus_off_us = bus_off, .switch_us = sw, .ack_us = ack, .left_us = left};
}

static void *t6_setup(void)
{
	uint32_t tx = 1U;
	uint32_t rx = 1U;
	uint32_t err = 1U;

	bac_csp_get_stats(&tx, &rx, &err);
	zassert_true(tx == 0U && rx == 0U && err == 0U, "no interface yet, so no counters");
	zassert_ok(bac_csp_init());
	zassert_true(bac_csp_redundant_ready());
	can1 = csp_iflist_get_by_name(CSP_IF_CAN_DEFAULT_NAME);
	can2 = csp_iflist_get_by_name("CAN2");
	zassert_not_null(can1);
	zassert_not_null(can2);
	zassert_ok(gpio_pin_configure_dt(&stb, GPIO_OUTPUT_INACTIVE));
	return NULL;
}

static void t6_before(void *fixture)
{
	ARG_UNUSED(fixture);
	route_to(can1, can2);
	zassert_ok(gpio_pin_set_dt(&stb, 0));
	atomic_set(&stb_went_high, 0);
}

ZTEST_SUITE(roci_t6, NULL, t6_setup, t6_before, NULL, NULL);

ZTEST(roci_t6, test_failover_within_target_passes)
{
	struct roci_t6_timeline tl;

	zassert_equal(run(BUS_FAILOVER, &tl), ROCI_T6_PASS);
	zassert_true(atomic_get(&stb_went_high) != 0);
	zassert_equal(stb_level(), 0, "STB is released at the end");
	zassert_equal(tl.bus_off_count, 2U, "only BUS_OFF entries count");
	zassert_true(tl.bus_off_us <= tl.switch_us);
	zassert_true(tl.switch_us <= tl.ack_us);
	zassert_true(tl.ack_us <= TARGET_US);
	zassert_equal(tl.left_us, ROCI_T6_NEVER);
	zassert_equal(can2->is_default, 1U, "the route stays on CAN2");
	zassert_equal(can1->is_default, 0U);

	uint32_t tx = 0U;
	uint32_t rx = 0U;
	uint32_t err = 0U;

	bac_csp_failover();
	zassert_equal(can2->is_default, 1U, "a second failover changes nothing");
	bac_csp_get_stats(&tx, &rx, &err);
	zassert_equal(tx, can2->tx, "the counters follow the redundant bus after the failover");
	bac_csp_get_stats(NULL, &rx, &err);
}

ZTEST(roci_t6, test_failover_later_than_target_fails)
{
	struct roci_t6_timeline tl;

	zassert_equal(run(BUS_SLOW_SWITCH, &tl), ROCI_T6_SLOW);
	zassert_true(tl.ack_us > TARGET_US);
	zassert_equal(tl.left_us, ROCI_T6_NEVER);
}

ZTEST(roci_t6, test_route_back_on_can1_fails)
{
	struct roci_t6_timeline tl;

	zassert_equal(run(BUS_SWITCH_BACK, &tl), ROCI_T6_ROUTE_LEFT);
	zassert_true(tl.left_us > tl.switch_us);
}

ZTEST(roci_t6, test_no_bus_off_fails)
{
	struct roci_t6_timeline tl;

	zassert_equal(run(BUS_SILENT, &tl), ROCI_T6_NO_BUS_OFF);
	zassert_true(atomic_get(&stb_went_high) != 0);
	zassert_equal(tl.bus_off_count, 0U);
	zassert_equal(tl.switch_us, ROCI_T6_NEVER);
}

ZTEST(roci_t6, test_bus_off_without_switch_fails)
{
	struct roci_t6_timeline tl;

	zassert_equal(run(BUS_OFF_ONLY, &tl), ROCI_T6_NO_SWITCH);
	zassert_equal(tl.bus_off_count, 2U);
	zassert_equal(can1->is_default, 1U);
}

ZTEST(roci_t6, test_no_ack_on_can2_fails)
{
	struct roci_t6_timeline tl;

	zassert_ok(can_stop(can2_dev));

	const enum roci_t6_verdict verdict = run(BUS_SWITCH, &tl);

	zassert_ok(can_start(can2_dev));
	zassert_equal(verdict, ROCI_T6_NO_ACK);
	zassert_true(tl.switch_us != ROCI_T6_NEVER);
}

ZTEST(roci_t6, test_no_baseline_on_can1_fails)
{
	struct roci_t6_timeline tl;

	zassert_ok(can_stop(can1_dev));

	const enum roci_t6_verdict verdict = roci_t6_run(&tl);

	zassert_ok(can_start(can1_dev));
	zassert_equal(verdict, ROCI_T6_NO_BASELINE);
	zassert_equal(stb_level(), 0, "no fault without a working CAN1");
}

ZTEST(roci_t6, test_route_not_on_can1_is_not_ready)
{
	struct roci_t6_timeline tl;

	route_to(can2, can1);
	zassert_equal(roci_t6_run(&tl), ROCI_T6_NOT_READY);
	zassert_equal(stb_level(), 0);
}

ZTEST(roci_t6, test_judge_reports_the_first_failed_check)
{
	const int64_t n = ROCI_T6_NEVER;
	const struct {
		struct roci_t6_timeline tl;
		enum roci_t6_verdict verdict;
	} cases[] = {
		{timeline(n, n, n, n), ROCI_T6_NO_BUS_OFF},
		{timeline(n, 5, 9, n), ROCI_T6_NO_BUS_OFF},
		{timeline(2, n, n, n), ROCI_T6_NO_SWITCH},
		{timeline(2, 5, n, n), ROCI_T6_NO_ACK},
		{timeline(2, 5, 9, 40), ROCI_T6_ROUTE_LEFT},
		{timeline(2, 5, TARGET_US + 1, 40), ROCI_T6_ROUTE_LEFT},
		{timeline(2, 5, TARGET_US, n), ROCI_T6_PASS},
		{timeline(2, 5, TARGET_US + 1, n), ROCI_T6_SLOW},
	};

	for (size_t i = 0; i < ARRAY_SIZE(cases); i++) {
		zassert_equal(roci_t6_judge(&cases[i].tl, TARGET_US), cases[i].verdict, "case %zu",
			      i);
	}
}

ZTEST(roci_t6, test_sample_keeps_the_first_time_of_each_event)
{
	struct roci_t6_timeline tl;

	roci_t6_timeline_init(&tl);
	roci_t6_sample(&tl, 1, false, false);
	zassert_equal(tl.left_us, ROCI_T6_NEVER, "CAN1 before any switch is not a departure");
	roci_t6_sample(&tl, 5, true, false);
	roci_t6_sample(&tl, 7, true, true);
	roci_t6_sample(&tl, 9, true, true);
	zassert_equal(tl.switch_us, 5);
	zassert_equal(tl.ack_us, 7);
	roci_t6_sample(&tl, 11, false, true);
	roci_t6_sample(&tl, 12, true, true);
	roci_t6_sample(&tl, 13, false, true);
	zassert_equal(tl.switch_us, 5);
	zassert_equal(tl.left_us, 11);
	zassert_equal(tl.ack_us, 7);
	zassert_equal(tl.bus_off_us, ROCI_T6_NEVER);
}

ZTEST(roci_t6, test_every_verdict_has_a_text)
{
	zassert_str_equal(roci_t6_verdict_str(ROCI_T6_PASS), "PASS");
	for (int v = ROCI_T6_NOT_READY; v <= ROCI_T6_SLOW; v++) {
		const char *text = roci_t6_verdict_str((enum roci_t6_verdict)v);

		zassert_not_null(text);
		zassert_true(strlen(text) > 0U);
	}
}
