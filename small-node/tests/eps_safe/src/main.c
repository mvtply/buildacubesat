/* SPDX-License-Identifier: Apache-2.0 */

#include <stdbool.h>
#include <stdint.h>

#include <zephyr/drivers/can.h>
#include <zephyr/drivers/can/can_fake.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/fff.h>
#include <zephyr/irq_offload.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/ztest.h>

#include <bac/msg_defs.h>

#include "csp_setup.h"
#include "eps_node.h"
#include "services/command.h"
#include "services/fdir.h"
#include "services/heartbeat.h"
#include "services/hk.h"
#include "services/param.h"
#include "services/power.h"
#include "services/sync.h"

DEFINE_FFF_GLOBALS;

#define SPEC(label) GPIO_DT_SPEC_GET(DT_NODELABEL(label), gpios)

/* Only as the OBC does the CM5 keep the 5V rail in SAFE, and A_PAYLOAD_EN in every mode. */
#define CM5_IS_OBC (IS_ENABLED(CONFIG_ROCI_CM5_AS_PAYLOAD) ? 0 : 1)

#define POLL_MS    CONFIG_BAC_RAIL_MONITOR_INTERVAL_MS
#define RETRIES    CONFIG_BAC_RAIL_RECOVERY_RETRIES
/* Two polls of the monitor, and more than it takes to give a rail up. */
#define SEEN_MS    (2 * POLL_MS)
#define GIVE_UP_MS ((RETRIES + 3) * POLL_MS)

/* The FDIR codes and rail ids of eps_node.c. */
#define SS_EPS_RAIL   0x10
#define ERR_RAIL_LOST 0x0001
#define SS_EPS_CAN    0x11
#define ERR_BUS_OFF   0x0002
#define ALERT_5V      1U
#define ALERT_3V3     2U

struct regulator {
	struct gpio_dt_spec en;
	struct gpio_dt_spec pgood;
	bool healthy;
};

static struct regulator reg_5v = {SPEC(vreg1_en), SPEC(vreg1_pgood), true};
static struct regulator reg_3v3 = {SPEC(vreg2_en), SPEC(vreg2_pgood), true};
static const struct gpio_dt_spec eps_ok = SPEC(eps_ok);
static const struct gpio_dt_spec payload_en =
	GPIO_DT_SPEC_GET(DT_PATH(zephyr_user), a_payload_en_gpios);

static K_THREAD_STACK_DEFINE(node_stack, 4096);
static struct k_thread node_thread;

static struct {
	enum bac_fdir_severity severity;
	uint8_t subsystem;
	uint16_t error_code;
	uint32_t rail;
	int64_t at_ms;
} last_alert;

static can_state_change_callback_t can1_callback;
static atomic_t failovers;
static unsigned int polls_before_failover;
static atomic_t alerts;
static int64_t lost_at_ms;

void bac_fdir_send(enum bac_fdir_severity severity, uint8_t subsystem, uint16_t error_code,
		   uint32_t context)
{
	last_alert.severity = severity;
	last_alert.subsystem = subsystem;
	last_alert.error_code = error_code;
	last_alert.rail = context;
	last_alert.at_ms = k_uptime_get();
	atomic_inc(&alerts);
}

bool bac_csp_redundant_ready(void)
{
	return true;
}

void bac_csp_failover(void)
{
	if (atomic_inc(&failovers) == 0) {
		polls_before_failover = fake_can_get_state_fake.call_count;
	}
}

void bac_heartbeat_tx_start(void)
{
}

void bac_hk_server_start(void)
{
}

void bac_hk_publish_start(void)
{
}

void bac_cmd_server_start(void)
{
}

void bac_sync_server_start(void)
{
}

void bac_param_server_start(void)
{
}

static void keep_callback(const struct device *dev, can_state_change_callback_t cb, void *user_data)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(user_data);
	can1_callback = cb;
}

static int read_error_active(const struct device *dev, enum can_state *state,
			     struct can_bus_err_cnt *err_cnt)
{
	ARG_UNUSED(dev);
	*state = CAN_STATE_ERROR_ACTIVE;
	*err_cnt = (struct can_bus_err_cnt){0};
	return 0;
}

static int level(const struct gpio_dt_spec *spec)
{
	return gpio_emul_output_get(spec->port, spec->pin);
}

static void regulate(const struct regulator *reg)
{
	zassert_ok(gpio_emul_input_set(reg->pgood.port, reg->pgood.pin,
				       reg->healthy && level(&reg->en) == 1));
}

static void run_ms(int32_t ms)
{
	const int64_t end = k_uptime_get() + ms;

	while (k_uptime_get() < end) {
		regulate(&reg_5v);
		regulate(&reg_3v3);
		k_sleep(K_MSEC(1));
	}
}

static void lose(struct regulator *reg)
{
	reg->healthy = false;
	regulate(reg);
	lost_at_ms = k_uptime_get();
}

static void run_until_5v_cut(void)
{
	for (int ms = 0; ms < GIVE_UP_MS && level(&reg_5v.en) == 1; ms++) {
		run_ms(1);
	}
}

static void expect(enum bac_node_state mode, int on_5v, int ok)
{
	zassert_equal(bac_eps_get_mode(), mode, "mode %d", (int)bac_eps_get_mode());
	zassert_equal(level(&reg_5v.en), on_5v, "VREG_1_EN %d", level(&reg_5v.en));
	zassert_equal(level(&reg_3v3.en), 1, "SAFE never cuts 3V3");
	zassert_equal(level(&eps_ok), ok, "EPS_OK %d", level(&eps_ok));
	zassert_equal(level(&payload_en), CM5_IS_OBC, "A_PAYLOAD_EN %d", level(&payload_en));
}

/* One retry per poll, then it gives up. A poll in the blanking after an enable does not count. */
static void expect_alerts(int count, uint32_t last_rail)
{
	const int64_t took_ms = last_alert.at_ms - lost_at_ms;

	zassert_equal(atomic_get(&alerts), count, "%d alerts", (int)atomic_get(&alerts));
	zassert_equal(last_alert.severity, BAC_FDIR_ERROR);
	zassert_equal(last_alert.subsystem, SS_EPS_RAIL);
	zassert_equal(last_alert.error_code, ERR_RAIL_LOST);
	zassert_equal(last_alert.rail, last_rail);
	zassert_between_inclusive(took_ms, RETRIES * POLL_MS,
				  (RETRIES + 1) * POLL_MS + CONFIG_ROCI_RAIL_PGOOD_BLANK_MS,
				  "gave up after %d ms", (int)took_ms);
}

static void node_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);
	bac_eps_node_run();
}

static void *safe_setup(void)
{
	/* gpio_emul only drives pins configured as inputs. */
	zassert_ok(gpio_pin_configure_dt(&reg_5v.pgood, GPIO_INPUT));
	zassert_ok(gpio_pin_configure_dt(&reg_3v3.pgood, GPIO_INPUT));
	zassert_ok(gpio_pin_configure_dt(&reg_5v.en, GPIO_OUTPUT_INACTIVE));
	zassert_ok(gpio_pin_configure_dt(&reg_3v3.en, GPIO_OUTPUT_INACTIVE));
	/* gpio_emul is not ready yet when eps_boot_outputs_init() sets this level. */
	zassert_ok(gpio_pin_configure_dt(&payload_en,
					 CM5_IS_OBC ? GPIO_OUTPUT_ACTIVE : GPIO_OUTPUT_INACTIVE));
	k_thread_create(&node_thread, node_stack, K_THREAD_STACK_SIZEOF(node_stack), node_task,
			NULL, NULL, NULL, K_PRIO_PREEMPT(5), 0, K_NO_WAIT);
	return NULL;
}

static void safe_before(void *fixture)
{
	ARG_UNUSED(fixture);
	/* can_fake.c clears its fakes before each test. */
	fake_can_set_state_change_callback_fake.custom_fake = keep_callback;
	fake_can_get_state_fake.custom_fake = read_error_active;
	reg_5v.healthy = true;
	reg_3v3.healthy = true;
	run_ms(SEEN_MS);
	bac_eps_set_mode(BAC_STATE_NOMINAL);
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
	run_ms(GIVE_UP_MS);
	atomic_clear(&alerts);
	atomic_clear(&failovers);
	expect(BAC_STATE_NOMINAL, 1, 1);
}

ZTEST_SUITE(roci_eps_safe, NULL, safe_setup, safe_before, NULL, NULL);

/* main() runs T6 after the node. */
ZTEST(roci_eps_safe, test_node_returns)
{
	zassert_ok(k_thread_join(&node_thread, K_NO_WAIT));
}

ZTEST(roci_eps_safe, test_by_command)
{
	bac_eps_set_mode(BAC_STATE_SAFE);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 1);

	bac_eps_set_mode(BAC_STATE_NOMINAL);
	run_ms(SEEN_MS);
	expect(BAC_STATE_NOMINAL, 1, 1);
	zassert_equal(atomic_get(&alerts), 0);
}

ZTEST(roci_eps_safe, test_short_loss)
{
	lose(&reg_3v3);
	run_ms(SEEN_MS);
	expect(BAC_STATE_NOMINAL, 1, 0);
	reg_3v3.healthy = true;
	run_ms(SEEN_MS);
	expect(BAC_STATE_NOMINAL, 1, 1);
	zassert_equal(atomic_get(&alerts), 0);

	/* The next loss gets all its retries again. */
	lose(&reg_3v3);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 0);
	expect_alerts(1, ALERT_3V3);
}

ZTEST(roci_eps_safe, test_3v3_lost)
{
	lose(&reg_3v3);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 0);

	reg_3v3.healthy = true;
	run_ms(SEEN_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 1);
	expect_alerts(1, ALERT_3V3);
}

ZTEST(roci_eps_safe, test_3v3_lost_in_safe)
{
	bac_eps_set_mode(BAC_STATE_SAFE);
	run_ms(SEEN_MS);

	lose(&reg_3v3);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 0);
	expect_alerts(1, ALERT_3V3);
}

ZTEST(roci_eps_safe, test_5v_lost)
{
	lose(&reg_5v);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, 0, 1);

	reg_5v.healthy = true;
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, 0, 1);
	expect_alerts(1, ALERT_5V);

	bac_eps_set_mode(BAC_STATE_NOMINAL);
	run_ms(SEEN_MS);
	expect(BAC_STATE_NOMINAL, 1, 1);
}

ZTEST(roci_eps_safe, test_5v_lost_in_safe)
{
	bac_eps_set_mode(BAC_STATE_SAFE);
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
	run_ms(SEEN_MS);
	expect(BAC_STATE_SAFE, 1, 1);

	lose(&reg_5v);
	run_ms(SEEN_MS);
	expect(BAC_STATE_SAFE, 1, 0);

	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, 0, 1);
	expect_alerts(1, ALERT_5V);
}

ZTEST(roci_eps_safe, test_5v_still_bad_at_exit)
{
	lose(&reg_5v);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, 0, 1);

	bac_eps_set_mode(BAC_STATE_NOMINAL);
	lost_at_ms = k_uptime_get();
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, 0, 1);
	expect_alerts(2, ALERT_5V);
}

ZTEST(roci_eps_safe, test_3v3_still_bad_at_exit)
{
	lose(&reg_3v3);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 0);

	bac_eps_set_mode(BAC_STATE_NOMINAL);
	lost_at_ms = k_uptime_get();
	run_ms(SEEN_MS);
	expect(BAC_STATE_NOMINAL, 1, 0);

	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 0);
	expect_alerts(2, ALERT_3V3);
}

/* SET_RAIL turns the cut rail on again before the monitor has seen it off. */
ZTEST(roci_eps_safe, test_5v_on_right_after_the_cut)
{
	lose(&reg_5v);
	/* The first cut comes in NOMINAL, the next two in SAFE. */
	for (int cut = 1; cut <= 3; cut++) {
		run_until_5v_cut();
		expect(BAC_STATE_SAFE, 0, 1);
		expect_alerts(cut, ALERT_5V);

		zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
		lost_at_ms = k_uptime_get();
	}
}

/* SET_RAIL turns a rail it gave up on off and on again. */
ZTEST(roci_eps_safe, test_3v3_off_and_on)
{
	lose(&reg_3v3);
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 0);

	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_MAIN, false));
	run_ms(SEEN_MS);
	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_MAIN, true));
	lost_at_ms = k_uptime_get();
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, CM5_IS_OBC, 0);
	expect_alerts(2, ALERT_3V3);
}

ZTEST(roci_eps_safe, test_both_lost)
{
	lose(&reg_5v);
	lose(&reg_3v3);
	run_until_5v_cut();
	expect(BAC_STATE_SAFE, 0, 0);
	expect_alerts(2, ALERT_3V3);

	bac_eps_set_mode(BAC_STATE_NOMINAL);
	lost_at_ms = k_uptime_get();
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_SAFE, 0, 0);
	expect_alerts(4, ALERT_3V3);
}

ZTEST(roci_eps_safe, test_5v_off_in_nominal)
{
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, false));
	run_ms(GIVE_UP_MS);
	expect(BAC_STATE_NOMINAL, 0, 0);
	zassert_equal(atomic_get(&alerts), 0);
}

static void can1_isr(const void *state)
{
	can1_callback(DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus)), *(const enum can_state *)state,
		      (struct can_bus_err_cnt){0}, NULL);
}

static void can1_goes(enum can_state state)
{
	zassert_not_null(can1_callback);
	irq_offload(can1_isr, &state);
}

/* The reads of the monitor return ERROR_ACTIVE all the time. */
ZTEST(roci_eps_safe, test_bus_off_between_two_polls)
{
	can1_goes(CAN_STATE_ERROR_PASSIVE);
	run_ms(SEEN_MS);
	zassert_equal(atomic_get(&failovers), 0);

	const unsigned int polls = fake_can_get_state_fake.call_count;

	can1_goes(CAN_STATE_BUS_OFF);
	run_ms(SEEN_MS);
	zassert_true(atomic_get(&failovers) > 0);
	zassert_equal(polls_before_failover, polls, "the failover waits for no poll");
	zassert_equal(atomic_get(&alerts), 1);
	zassert_equal(last_alert.severity, BAC_FDIR_ERROR);
	zassert_equal(last_alert.subsystem, SS_EPS_CAN);
	zassert_equal(last_alert.error_code, ERR_BUS_OFF);
}
