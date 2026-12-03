/* SPDX-License-Identifier: Apache-2.0 */

#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/ztest.h>

#include <csp/csp.h>

#include <bac/csp_ports.h>
#include <bac/msg_defs.h>

#include "csp_setup.h"
#include "sensors/ads1115.h"
#include "sensors/ina219.h"
#include "sensors/tmp1075.h"
#include "services/fdir.h"
#include "services/pwr_alert.h"

#define DEPTH    CONFIG_ROCI_FDIR_QUEUE_DEPTH
#define MAX_SENT (2 * DEPTH + 4)

BUILD_ASSERT(DEPTH < 5, "the hold test raises five alerts behind the one the sender holds");

static K_SEM_DEFINE(entered, 0, 1);
static K_SEM_DEFINE(release, 0, 1);
static atomic_t holding;
static atomic_t sent_count;
static struct bac_pwr_alert sent[MAX_SENT];
static uint8_t sent_port[MAX_SENT];
static uint16_t sent_length[MAX_SENT];

static struct bac_ina219_reading rails[BAC_INA219_RAIL_COUNT];
static int32_t battery_mV;
static int32_t ldo_mC;
static int read_result;

int bac_ina219_read(enum bac_ina219_rail which, struct bac_ina219_reading *out)
{
	*out = rails[which];
	return read_result;
}

int bac_ads1115_read_battery_mV(int32_t *out_mV)
{
	*out_mV = battery_mV;
	return read_result;
}

int bac_tmp1075_read_mC(int32_t *out_mC)
{
	*out_mC = ldo_mC;
	return read_result;
}

/* The bus of the test: while `holding`, a send waits until the test releases it. */
void roci_csp_send(csp_conn_t *conn, csp_packet_t *packet)
{
	k_sem_give(&entered);
	if (atomic_get(&holding) != 0) {
		(void)k_sem_take(&release, K_FOREVER);
	}

	const atomic_val_t n = atomic_inc(&sent_count);

	if (n < (atomic_val_t)MAX_SENT) {
		/* csp_connect() keeps the peer's port as the sport of its replies. */
		sent_port[n] = (uint8_t)csp_conn_sport(conn);
		sent_length[n] = packet->length;
		(void)memcpy(&sent[n], packet->data, MIN(packet->length, sizeof(sent[0])));
	}
	csp_buffer_free(packet);
}

static bool wait_sent(atomic_val_t count)
{
	for (int i = 0; i < 200; i++) {
		if (atomic_get(&sent_count) >= count) {
			return true;
		}
		k_msleep(5);
	}
	return false;
}

static void nominal(void)
{
	rails[BAC_INA219_RAIL_3V3] = (struct bac_ina219_reading){.bus_mV = 3300, .current_mA = 500};
	rails[BAC_INA219_RAIL_5V] = (struct bac_ina219_reading){.bus_mV = 5000, .current_mA = 500};
	battery_mV = 7800;
	ldo_mC = 40000;
	read_result = 0;
}

static void *suite_setup(void)
{
	csp_init();
	roci_fdir_start();
	return NULL;
}

static void before_each(void *fixture)
{
	ARG_UNUSED(fixture);
	nominal();
	/* Nominal readings clear every condition, so each test starts re-armed. */
	bac_pwr_alert_check();
	atomic_set(&holding, 0);
	atomic_set(&sent_count, 0);
	k_sem_reset(&entered);
	k_sem_reset(&release);
}

static void expect(int at, enum bac_pwr_alert_type type, enum bac_pwr_rail rail)
{
	zassert_equal(sent_port[at], BAC_PORT_PWR_ALERT, "alert %d port", at);
	zassert_equal(sent_length[at], sizeof(struct bac_pwr_alert), "alert %d length", at);
	zassert_equal(sent[at].alert_type, type, "alert %d type", at);
	zassert_equal(sent[at].rail_id, rail, "alert %d rail", at);
}

ZTEST(roci_pwr_alert, test_nominal_readings_send_nothing)
{
	bac_pwr_alert_check();
	k_msleep(50);
	zassert_equal(atomic_get(&sent_count), 0);
}

ZTEST(roci_pwr_alert, test_crossing_alerts_once_until_it_clears)
{
	const uint32_t raised_s = k_uptime_get_32() / 1000U;

	rails[BAC_INA219_RAIL_3V3].bus_mV = CONFIG_BAC_PWR_3V3_UV_MV - 100;
	bac_pwr_alert_check();
	bac_pwr_alert_check();
	zassert_true(wait_sent(1), "the crossing must reach the bus");
	k_msleep(50);
	zassert_equal(atomic_get(&sent_count), 1, "a condition that holds alerts once");
	expect(0, BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_3V3_MAIN);
	zassert_equal(sent[0].measured, CONFIG_BAC_PWR_3V3_UV_MV - 100);
	zassert_equal(sent[0].threshold, CONFIG_BAC_PWR_3V3_UV_MV);
	zassert_true(sent[0].timestamp_s >= raised_s, "timestamped when raised");

	nominal();
	bac_pwr_alert_check();
	rails[BAC_INA219_RAIL_3V3].bus_mV = CONFIG_BAC_PWR_3V3_UV_MV - 100;
	bac_pwr_alert_check();
	zassert_true(wait_sent(2), "once cleared, the next crossing alerts again");
	expect(1, BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_3V3_MAIN);
}

ZTEST(roci_pwr_alert, test_value_hovering_at_threshold_alerts_once)
{
	battery_mV = CONFIG_BAC_PWR_BAT_UV_MV - 6;
	bac_pwr_alert_check();
	battery_mV = CONFIG_BAC_PWR_BAT_UV_MV + CONFIG_BAC_PWR_HYST_MV - 1;
	bac_pwr_alert_check();
	battery_mV = CONFIG_BAC_PWR_BAT_UV_MV - 6;
	bac_pwr_alert_check();
	zassert_true(wait_sent(1));
	k_msleep(50);
	zassert_equal(atomic_get(&sent_count), 1,
		      "a crossing inside the hysteresis band re-alerted");
	expect(0, BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_VBAT);

	battery_mV = CONFIG_BAC_PWR_BAT_UV_MV + CONFIG_BAC_PWR_HYST_MV;
	bac_pwr_alert_check();
	battery_mV = CONFIG_BAC_PWR_BAT_UV_MV - 6;
	bac_pwr_alert_check();
	zassert_true(wait_sent(2), "past the hysteresis band the next crossing alerts again");
	expect(1, BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_VBAT);
}

ZTEST(roci_pwr_alert, test_alerts_above_a_limit_rearm_below_the_band)
{
	rails[BAC_INA219_RAIL_5V].current_mA = CONFIG_BAC_PWR_5V_OC_MA + 1;
	ldo_mC = CONFIG_BAC_PWR_OT_MC + 1;
	bac_pwr_alert_check();
	rails[BAC_INA219_RAIL_5V].current_mA = CONFIG_BAC_PWR_5V_OC_MA - CONFIG_BAC_PWR_HYST_MA + 1;
	ldo_mC = CONFIG_BAC_PWR_OT_MC - CONFIG_BAC_PWR_HYST_MC + 1;
	bac_pwr_alert_check();
	rails[BAC_INA219_RAIL_5V].current_mA = CONFIG_BAC_PWR_5V_OC_MA + 1;
	ldo_mC = CONFIG_BAC_PWR_OT_MC + 1;
	bac_pwr_alert_check();
	zassert_true(wait_sent(2));
	k_msleep(50);
	zassert_equal(atomic_get(&sent_count), 2,
		      "a crossing inside the hysteresis band re-alerted");
	expect(0, BAC_PWR_OVER_CURRENT, BAC_RAIL_5V_MAIN);
	zassert_equal(sent[0].threshold, CONFIG_BAC_PWR_5V_OC_MA);
	expect(1, BAC_PWR_OVER_TEMP, BAC_RAIL_3V3_BKP);

	rails[BAC_INA219_RAIL_5V].current_mA = CONFIG_BAC_PWR_5V_OC_MA - CONFIG_BAC_PWR_HYST_MA;
	ldo_mC = CONFIG_BAC_PWR_OT_MC - CONFIG_BAC_PWR_HYST_MC;
	bac_pwr_alert_check();
	rails[BAC_INA219_RAIL_5V].current_mA = CONFIG_BAC_PWR_5V_OC_MA + 1;
	ldo_mC = CONFIG_BAC_PWR_OT_MC + 1;
	bac_pwr_alert_check();
	zassert_true(wait_sent(4), "below the hysteresis band the next crossing alerts again");
	expect(2, BAC_PWR_OVER_CURRENT, BAC_RAIL_5V_MAIN);
	expect(3, BAC_PWR_OVER_TEMP, BAC_RAIL_3V3_BKP);
}

ZTEST(roci_pwr_alert, test_clipped_current_counts_as_over_current)
{
	const int32_t range_mA = BAC_INA219_RANGE_MA(DT_NODELABEL(ina219_3v3));

	zassert_true(CONFIG_BAC_PWR_3V3_OC_MA >= range_mA,
		     "the threshold under test is past full scale");
	rails[BAC_INA219_RAIL_3V3].current_mA = (int16_t)(range_mA - 1);
	bac_pwr_alert_check();
	zassert_true(wait_sent(1), "a clipped reading must raise the alert");
	expect(0, BAC_PWR_OVER_CURRENT, BAC_RAIL_3V3_MAIN);
	zassert_equal(sent[0].measured, range_mA - 1);
	zassert_equal(sent[0].threshold, BAC_INA219_CLIP_MA(DT_NODELABEL(ina219_3v3)));
	zassert_equal(sent[0].threshold, 3960, "v2r4: 1% under the 4000 mA of 80 mV over 20 mOhm");
}

ZTEST(roci_pwr_alert, test_5v_threshold_sits_under_full_scale)
{
	rails[BAC_INA219_RAIL_5V].current_mA = CONFIG_BAC_PWR_5V_OC_MA + 1;
	bac_pwr_alert_check();
	zassert_true(wait_sent(1));
	expect(0, BAC_PWR_OVER_CURRENT, BAC_RAIL_5V_MAIN);
	zassert_equal(sent[0].threshold, CONFIG_BAC_PWR_5V_OC_MA);
	zassert_true(CONFIG_BAC_PWR_5V_OC_MA < BAC_INA219_CLIP_MA(DT_NODELABEL(ina219_5v)));
}

ZTEST(roci_pwr_alert, test_failed_read_neither_clears_nor_alerts)
{
	ldo_mC = CONFIG_BAC_PWR_OT_MC + 5000;
	bac_pwr_alert_check();
	zassert_true(wait_sent(1));
	read_result = -EIO;
	bac_pwr_alert_check();
	read_result = 0;
	bac_pwr_alert_check();
	k_msleep(50);
	zassert_equal(atomic_get(&sent_count), 1, "an unreadable sensor must not re-arm the alert");
	expect(0, BAC_PWR_OVER_TEMP, BAC_RAIL_3V3_BKP);
	zassert_equal(sent[0].measured, (CONFIG_BAC_PWR_OT_MC + 5000) / 100, "deci-Celsius");
	zassert_equal(sent[0].threshold, CONFIG_BAC_PWR_OT_MC / 100);
}

ZTEST(roci_pwr_alert, test_check_returns_while_the_bus_holds)
{
	const uint16_t dropped = roci_fdir_dropped();

	atomic_set(&holding, 1);
	rails[BAC_INA219_RAIL_5V].bus_mV = CONFIG_BAC_PWR_5V_OV_MV + 100;
	bac_pwr_alert_check();
	zassert_ok(k_sem_take(&entered, K_SECONDS(1)), "the sender must take the first alert");

	/* Five more crossings while the sender waits on the bus; this thread owns the release. */
	rails[BAC_INA219_RAIL_3V3].bus_mV = CONFIG_BAC_PWR_3V3_OV_MV + 100;
	rails[BAC_INA219_RAIL_3V3].current_mA = CONFIG_BAC_PWR_3V3_OC_MA + 100;
	rails[BAC_INA219_RAIL_5V].current_mA = CONFIG_BAC_PWR_5V_OC_MA + 100;
	battery_mV = CONFIG_BAC_PWR_BAT_OV_MV + 100;
	ldo_mC = CONFIG_BAC_PWR_OT_MC + 1000;
	bac_pwr_alert_check();
	zassert_equal((uint16_t)(roci_fdir_dropped() - dropped), 5U - DEPTH,
		      "the queue keeps DEPTH alerts and drops the rest");

	atomic_set(&holding, 0);
	k_sem_give(&release);
	zassert_true(wait_sent(1 + DEPTH), "the queued alerts go out once the bus frees");
	expect(0, BAC_PWR_OVER_VOLTAGE, BAC_RAIL_5V_MAIN);
	expect(1, BAC_PWR_OVER_VOLTAGE, BAC_RAIL_3V3_MAIN);
	expect(2, BAC_PWR_OVER_CURRENT, BAC_RAIL_3V3_MAIN);
	expect(3, BAC_PWR_OVER_CURRENT, BAC_RAIL_5V_MAIN);
	expect(4, BAC_PWR_OVER_VOLTAGE, BAC_RAIL_VBAT);
}

ZTEST(roci_pwr_alert, test_fdir_and_power_alerts_keep_their_ports)
{
	bac_fdir_send(BAC_FDIR_WARNING, 0x05, 0x0042, 9U);
	battery_mV = CONFIG_BAC_PWR_BAT_UV_MV - 100;
	bac_pwr_alert_check();
	zassert_true(wait_sent(2));
	zassert_equal(sent_port[0], BAC_PORT_FDIR);
	zassert_equal(sent_length[0], sizeof(struct bac_fdir_alert));
	expect(1, BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_VBAT);
	zassert_equal(sent[1].measured, CONFIG_BAC_PWR_BAT_UV_MV - 100);
}

ZTEST_SUITE(roci_pwr_alert, NULL, suite_setup, before_each, NULL, NULL);
