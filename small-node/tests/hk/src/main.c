/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>

#include <zephyr/ztest.h>

#include <csp/csp.h>

#include <bac/msg_defs.h>

#include "csp_setup.h"
#include "sensors/ads1115.h"
#include "sensors/ina219.h"
#include "sensors/tmp1075.h"
#include "services/hk.h"

static int32_t temp_mC;
static int temp_ret;
static int32_t battery_mV;
static int battery_ret;
static struct bac_ina219_reading rails[BAC_INA219_RAIL_COUNT];
static int rails_ret;

int bac_tmp1075_read_mC(int32_t *out_mC)
{
	*out_mC = temp_mC;
	return temp_ret;
}

int bac_ads1115_read_battery_mV(int32_t *out_mV)
{
	*out_mV = battery_mV;
	return battery_ret;
}

int bac_ina219_read(enum bac_ina219_rail rail, struct bac_ina219_reading *out)
{
	*out = rails[rail];
	return rails_ret;
}

void bac_csp_get_stats(uint32_t *tx, uint32_t *rx, uint32_t *err)
{
	*tx = 0U;
	*rx = 0U;
	*err = 0U;
}

void roci_csp_send(csp_conn_t *conn, csp_packet_t *packet)
{
	csp_buffer_free(packet);
}

static void nominal(void)
{
	temp_mC = 25000;
	temp_ret = 0;
	battery_mV = 7600;
	battery_ret = 0;
	rails[BAC_INA219_RAIL_CHG] =
		(struct bac_ina219_reading){.current_mA = 350, .power_mW = 2660};
	rails_ret = 0;
}

static void before_each(void *fixture)
{
	struct bac_mcu_hk_pkt pkt;

	ARG_UNUSED(fixture);
	nominal();
	bac_hk_fill(&pkt, 0U);
}

ZTEST(roci_hk, test_temperature_in_tenths_of_a_degree)
{
	struct bac_mcu_hk_pkt pkt;

	temp_mC = 75000;
	bac_hk_fill(&pkt, 1U);
	zassert_equal(pkt.mcu_temp_dC, 750);

	temp_mC = -11937;
	bac_hk_fill(&pkt, 2U);
	zassert_equal(pkt.mcu_temp_dC, -119);

	temp_mC = 127937;
	bac_hk_fill(&pkt, 3U);
	zassert_equal(pkt.mcu_temp_dC, 1279, "the top of the TMP1075 range");
}

ZTEST(roci_hk, test_readings_reach_their_fields)
{
	struct bac_mcu_hk_pkt pkt;

	bac_hk_fill(&pkt, 7U);
	zassert_equal(pkt.seq, 7U);
	zassert_equal(pkt.mcu_temp_dC, 250);
	zassert_equal(pkt.vbus_mV, 7600U);
	zassert_equal(pkt.ibus_mA, 350);
	zassert_equal(pkt.power_mW, 2660U);
}

ZTEST(roci_hk, test_failed_reads_repeat_the_last_reading_and_flag_it)
{
	struct bac_mcu_hk_pkt pkt;

	temp_ret = -EIO;
	battery_ret = -EBUSY;
	rails_ret = -EIO;
	temp_mC = 99000;
	battery_mV = 1;
	rails[BAC_INA219_RAIL_CHG] = (struct bac_ina219_reading){.current_mA = 1, .power_mW = 1};
	bac_hk_fill(&pkt, 1U);
	zassert_equal(pkt.mcu_temp_dC, 250);
	zassert_equal(pkt.vbus_mV, 7600U);
	zassert_equal(pkt.ibus_mA, 350);
	zassert_equal(pkt.power_mW, 2660U);
	zassert_equal(pkt.sensor_stale,
		      BAC_HK_STALE_TEMP | BAC_HK_STALE_VBUS | BAC_HK_STALE_CHARGER);

	nominal();
	battery_mV = 7400;
	bac_hk_fill(&pkt, 2U);
	zassert_equal(pkt.sensor_stale, 0U);
	zassert_equal(pkt.vbus_mV, 7400U);
}

ZTEST(roci_hk, test_one_failed_read_flags_only_its_field)
{
	struct bac_mcu_hk_pkt pkt;

	battery_mV = 7300;
	bac_hk_fill(&pkt, 1U);
	battery_ret = -EIO;
	temp_mC = 30000;
	bac_hk_fill(&pkt, 2U);
	zassert_equal(pkt.sensor_stale, BAC_HK_STALE_VBUS);
	zassert_equal(pkt.vbus_mV, 7300U);
	zassert_equal(pkt.mcu_temp_dC, 300);
}

ZTEST(roci_hk, test_disabled_sensors_report_placeholders_unflagged)
{
	struct bac_mcu_hk_pkt pkt;

	temp_ret = -ENODEV;
	battery_ret = -ENODEV;
	rails_ret = -ENODEV;
	bac_hk_fill(&pkt, 1U);
	zassert_equal(pkt.sensor_stale, 0U);
	zassert_equal(pkt.mcu_temp_dC, 123);
	zassert_equal(pkt.vbus_mV, 7400U);
}

ZTEST_SUITE(roci_hk, NULL, NULL, before_each, NULL, NULL);
