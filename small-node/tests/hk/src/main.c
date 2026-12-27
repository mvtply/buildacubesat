/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>
#include <string.h>

#include <zephyr/ztest.h>

#include <csp/csp.h>

#include <bac/msg_defs.h>

#include "csp_setup.h"
#include "sensors/ads1115.h"
#include "sensors/ina219.h"
#include "sensors/tmp1075.h"
#include "services/fdir.h"
#include "services/hk.h"

#define ALL_STALE                                                                                  \
	(BAC_HK_STALE_TEMP | BAC_HK_STALE_VBUS | BAC_HK_STALE_CHARGER | BAC_HK_STALE_3V3 |         \
	 BAC_HK_STALE_5V)

/* The FDIR subsystem and error codes of hk.c. */
#define SS_HK_SENSOR 0x20
enum {
	ERR_TMP1075 = 1,
	ERR_INA219_CHG,
	ERR_INA219_3V3,
	ERR_INA219_5V,
	ERR_ADS1115,
	ERR_COUNT
};

static int alerts[ERR_COUNT];
static int alert_errno[ERR_COUNT];

/* The first packet after a boot where no sensor started. */
static struct bac_mcu_hk_pkt at_boot;
static int alerts_at_boot[ERR_COUNT];

static int32_t temp_mC;
static int temp_ret;
static int32_t battery_mV;
static int battery_ret;
static struct bac_ina219_reading rails[BAC_INA219_RAIL_COUNT];
static int rails_ret[BAC_INA219_RAIL_COUNT];

#if defined(CONFIG_BAC_SENSOR_TMP1075)
int bac_tmp1075_read_mC(int32_t *out_mC)
{
	*out_mC = temp_mC;
	return temp_ret;
}
#endif

#if defined(CONFIG_BAC_SENSOR_ADS1115)
int bac_ads1115_read_battery_mV(int32_t *out_mV)
{
	*out_mV = battery_mV;
	return battery_ret;
}
#endif

#if defined(CONFIG_BAC_SENSOR_INA219)
int bac_ina219_read(enum bac_ina219_rail rail, struct bac_ina219_reading *out)
{
	*out = rails[rail];
	return rails_ret[rail];
}
#endif

void bac_fdir_send(enum bac_fdir_severity severity, uint8_t subsystem, uint16_t error_code,
		   uint32_t context)
{
	zassert_equal(severity, BAC_FDIR_WARNING);
	zassert_equal(subsystem, SS_HK_SENSOR);
	zassert_between_inclusive(error_code, ERR_TMP1075, ERR_ADS1115);
	alerts[error_code]++;
	alert_errno[error_code] = (int)context;
}

uint16_t roci_fdir_error_count(void)
{
	return 0U;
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

static void all_return(int ret)
{
	temp_ret = ret;
	battery_ret = ret;
	for (size_t i = 0; i < ARRAY_SIZE(rails_ret); i++) {
		rails_ret[i] = ret;
	}
}

static void nominal(void)
{
	all_return(0);
	temp_mC = 25000;
	battery_mV = 7600;
	rails[BAC_INA219_RAIL_CHG] =
		(struct bac_ina219_reading){.current_mA = 350, .power_mW = 2660};
}

static void *setup(void)
{
	all_return(-ENODEV);
	bac_hk_fill(&at_boot, 0U);
	(void)memcpy(alerts_at_boot, alerts, sizeof(alerts));
	return NULL;
}

static void before_each(void *fixture)
{
	struct bac_mcu_hk_pkt pkt;

	ARG_UNUSED(fixture);
	nominal();
	bac_hk_fill(&pkt, 0U);
	(void)memset(alerts, 0, sizeof(alerts));
}

ZTEST(roci_hk, test_fields_without_a_driver_are_zero)
{
	struct bac_mcu_hk_pkt pkt;

	bac_hk_fill(&pkt, 1U);
	zassert_equal(pkt.gnss_fix, BAC_GNSS_NO_FIX);
	zassert_equal(pkt.gnss_lat_udeg, 0);
	zassert_equal(pkt.gnss_lon_udeg, 0);
	zassert_equal(pkt.gnss_alt_mm, 0);
	zassert_equal(pkt.imu_temp_dC, 0);
	zassert_equal(pkt.imu_quat_w, 0);
	zassert_equal(pkt.imu_quat_x, 0);
	zassert_equal(pkt.imu_quat_y, 0);
	zassert_equal(pkt.imu_quat_z, 0);
	zassert_equal(pkt.fram_usage, 0U);
	zassert_equal(pkt.rtc_epoch, 0U, "no clock in this build");
}

ZTEST(roci_hk, test_sensors_that_never_started)
{
	const int expected = IS_ENABLED(CONFIG_BAC_SENSOR_TMP1075) ? 1 : 0;

	zassert_equal(at_boot.sensor_stale, ALL_STALE);
	zassert_equal(at_boot.mcu_temp_dC, 0);
	zassert_equal(at_boot.vbus_mV, 0U);
	zassert_equal(at_boot.ibus_mA, 0);
	zassert_equal(at_boot.power_mW, 0U);
	for (int code = ERR_TMP1075; code < ERR_COUNT; code++) {
		zassert_equal(alerts_at_boot[code], expected);
	}
}

ZTEST(roci_hk, test_one_alert_per_failure)
{
	const int errors[] = {-ENODEV, -EIO};
	struct bac_mcu_hk_pkt pkt;

	Z_TEST_SKIP_IFNDEF(CONFIG_BAC_SENSOR_TMP1075);
	for (int run = 0; run < (int)ARRAY_SIZE(errors); run++) {
		all_return(errors[run]);
		bac_hk_fill(&pkt, 1U);
		bac_hk_fill(&pkt, 2U);
		for (int code = ERR_TMP1075; code < ERR_COUNT; code++) {
			zassert_equal(alerts[code], run + 1);
			zassert_equal(alert_errno[code], errors[run]);
		}
		all_return(0);
		bac_hk_fill(&pkt, 3U);
	}
}

ZTEST(roci_hk, test_temperature_in_tenths_of_a_degree)
{
	struct bac_mcu_hk_pkt pkt;

	Z_TEST_SKIP_IFNDEF(CONFIG_BAC_SENSOR_TMP1075);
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

	Z_TEST_SKIP_IFNDEF(CONFIG_BAC_SENSOR_TMP1075);
	bac_hk_fill(&pkt, 7U);
	zassert_equal(pkt.seq, 7U);
	zassert_equal(pkt.mcu_temp_dC, 250);
	zassert_equal(pkt.vbus_mV, 7600U);
	zassert_equal(pkt.ibus_mA, 350);
	zassert_equal(pkt.power_mW, 2660U);
}

ZTEST(roci_hk, test_failed_reads_repeat_the_last_reading_and_flag_it)
{
	const int errors[] = {-EIO, -EBUSY, -ENODEV};
	struct bac_mcu_hk_pkt pkt;

	Z_TEST_SKIP_IFNDEF(CONFIG_BAC_SENSOR_TMP1075);
	temp_mC = 99000;
	battery_mV = 1;
	rails[BAC_INA219_RAIL_CHG] = (struct bac_ina219_reading){.current_mA = 1, .power_mW = 1};
	for (size_t i = 0; i < ARRAY_SIZE(errors); i++) {
		all_return(errors[i]);
		bac_hk_fill(&pkt, 1U);
		zassert_equal(pkt.mcu_temp_dC, 250);
		zassert_equal(pkt.vbus_mV, 7600U);
		zassert_equal(pkt.ibus_mA, 350);
		zassert_equal(pkt.power_mW, 2660U);
		zassert_equal(pkt.sensor_stale, ALL_STALE);
	}

	nominal();
	battery_mV = 7400;
	bac_hk_fill(&pkt, 2U);
	zassert_equal(pkt.sensor_stale, 0U);
	zassert_equal(pkt.vbus_mV, 7400U);
}

ZTEST(roci_hk, test_one_sensor_down_leaves_the_others_alone)
{
	const struct {
		int *ret;
		uint8_t stale;
	} sensors[] = {
		[ERR_TMP1075] = {&temp_ret, BAC_HK_STALE_TEMP},
		[ERR_INA219_CHG] = {&rails_ret[BAC_INA219_RAIL_CHG], BAC_HK_STALE_CHARGER},
		[ERR_INA219_3V3] = {&rails_ret[BAC_INA219_RAIL_3V3], BAC_HK_STALE_3V3},
		[ERR_INA219_5V] = {&rails_ret[BAC_INA219_RAIL_5V], BAC_HK_STALE_5V},
		[ERR_ADS1115] = {&battery_ret, BAC_HK_STALE_VBUS},
	};
	struct bac_mcu_hk_pkt pkt;

	Z_TEST_SKIP_IFNDEF(CONFIG_BAC_SENSOR_TMP1075);
	for (int down = ERR_TMP1075; down < ERR_COUNT; down++) {
		before_each(NULL);
		temp_mC = 30000;
		battery_mV = 7300;
		rails[BAC_INA219_RAIL_CHG].current_mA = 100;
		*sensors[down].ret = -ENODEV;
		bac_hk_fill(&pkt, 1U);
		bac_hk_fill(&pkt, 2U);
		zassert_equal(pkt.sensor_stale, sensors[down].stale);
		zassert_equal(pkt.mcu_temp_dC, (down == ERR_TMP1075) ? 250 : 300);
		zassert_equal(pkt.vbus_mV, (down == ERR_ADS1115) ? 7600U : 7300U);
		zassert_equal(pkt.ibus_mA, (down == ERR_INA219_CHG) ? 350 : 100);
		for (int code = ERR_TMP1075; code < ERR_COUNT; code++) {
			zassert_equal(alerts[code], (code == down) ? 1 : 0);
		}
	}
}

ZTEST_SUITE(roci_hk, NULL, setup, before_each, NULL, NULL);
