/* SPDX-License-Identifier: Apache-2.0 */

#include "pwr_alert.h"

#include <stdbool.h>
#include <stdint.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include <bac/msg_defs.h>

#include "fdir.h"
#include "power.h"
#include "sensors/ads1115.h"
#include "sensors/ina219.h"
#include "sensors/tmp1075.h"

LOG_MODULE_REGISTER(pwr_alert, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * One bit per (rail, condition) tracked so each crossing alerts once and
 * re-arms on clear. Single-threaded access (always called from the rail
 * monitor), so a plain static is sufficient.
 */
enum {
	ALERT_3V3_UV,
	ALERT_3V3_OV,
	ALERT_3V3_OC,
	ALERT_5V_UV,
	ALERT_5V_OV,
	ALERT_5V_OC,
	ALERT_BAT_UV,
	ALERT_BAT_OV,
	ALERT_TEMP_OT,
	ALERT_COUNT
};
static uint16_t active_mask;

BUILD_ASSERT((CONFIG_BAC_PWR_OT_MC / 100) <= UINT16_MAX,
	     "CONFIG_BAC_PWR_OT_MC does not fit bac_pwr_alert.threshold");

#define OC_3V3_MA MIN(CONFIG_BAC_PWR_3V3_OC_MA, BAC_INA219_CLIP_MA(DT_NODELABEL(ina219_3v3)))
#define OC_5V_MA  MIN(CONFIG_BAC_PWR_5V_OC_MA, BAC_INA219_CLIP_MA(DT_NODELABEL(ina219_5v)))

BUILD_ASSERT(OC_3V3_MA > CONFIG_BAC_PWR_HYST_MA && OC_5V_MA > CONFIG_BAC_PWR_HYST_MA,
	     "an over-current alert must be able to re-arm");
BUILD_ASSERT(CONFIG_BAC_PWR_3V3_UV_MV + CONFIG_BAC_PWR_HYST_MV <
		     CONFIG_BAC_PWR_3V3_OV_MV - CONFIG_BAC_PWR_HYST_MV,
	     "3V3 under- and over-voltage bands overlap");
BUILD_ASSERT(CONFIG_BAC_PWR_5V_UV_MV + CONFIG_BAC_PWR_HYST_MV <
		     CONFIG_BAC_PWR_5V_OV_MV - CONFIG_BAC_PWR_HYST_MV,
	     "5V under- and over-voltage bands overlap");
BUILD_ASSERT(CONFIG_BAC_PWR_BAT_UV_MV + CONFIG_BAC_PWR_HYST_MV <
		     CONFIG_BAC_PWR_BAT_OV_MV - CONFIG_BAC_PWR_HYST_MV,
	     "battery under- and over-voltage bands overlap");

static void send_alert(enum bac_pwr_alert_type type, enum bac_pwr_rail rail, uint16_t measured,
		       uint16_t threshold)
{
	const struct bac_pwr_alert alert = {
		.alert_type = (uint8_t)type,
		.rail_id = (uint8_t)rail,
		.measured = measured,
		.threshold = threshold,
		.timestamp_s = k_uptime_get_32() / 1000U,
	};

	LOG_WRN("PWR alert type=%d rail=%d meas=%u thr=%u", (int)type, (int)rail, measured,
		threshold);
	roci_fdir_send_pwr_alert(&alert);
}

/* Edge-evaluate one condition: alert once on the OK->active transition, re-arm
 * once `clear` holds. For OT the measured/threshold fields carry deci-Celsius. */
static void eval(bool active, bool clear, int bit, enum bac_pwr_alert_type type,
		 enum bac_pwr_rail rail, uint16_t measured, uint16_t threshold)
{
	const uint16_t m = (uint16_t)(1U << bit);

	if (active) {
		if ((active_mask & m) == 0U) {
			active_mask |= m;
			send_alert(type, rail, measured, threshold);
		}
	} else if (clear) {
		active_mask &= (uint16_t)~m;
	}
}

void bac_pwr_alert_check(void)
{
	struct bac_ina219_reading r;
	int32_t v;

	if (bac_ina219_read(BAC_INA219_RAIL_3V3, &r) == 0) {
		(void)roci_power_check_rail_output(BAC_RAIL_3V3_MAIN, r.bus_mV);
		eval(r.bus_mV < CONFIG_BAC_PWR_3V3_UV_MV,
		     r.bus_mV >= CONFIG_BAC_PWR_3V3_UV_MV + CONFIG_BAC_PWR_HYST_MV, ALERT_3V3_UV,
		     BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_3V3_MAIN, r.bus_mV, CONFIG_BAC_PWR_3V3_UV_MV);
		eval(r.bus_mV > CONFIG_BAC_PWR_3V3_OV_MV,
		     r.bus_mV <= CONFIG_BAC_PWR_3V3_OV_MV - CONFIG_BAC_PWR_HYST_MV, ALERT_3V3_OV,
		     BAC_PWR_OVER_VOLTAGE, BAC_RAIL_3V3_MAIN, r.bus_mV, CONFIG_BAC_PWR_3V3_OV_MV);
		eval(r.current_mA > OC_3V3_MA, r.current_mA <= OC_3V3_MA - CONFIG_BAC_PWR_HYST_MA,
		     ALERT_3V3_OC, BAC_PWR_OVER_CURRENT, BAC_RAIL_3V3_MAIN, (uint16_t)r.current_mA,
		     OC_3V3_MA);
	}

	if (bac_ina219_read(BAC_INA219_RAIL_5V, &r) == 0) {
		(void)roci_power_check_rail_output(BAC_RAIL_5V_MAIN, r.bus_mV);
		eval(r.bus_mV < CONFIG_BAC_PWR_5V_UV_MV,
		     r.bus_mV >= CONFIG_BAC_PWR_5V_UV_MV + CONFIG_BAC_PWR_HYST_MV, ALERT_5V_UV,
		     BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_5V_MAIN, r.bus_mV, CONFIG_BAC_PWR_5V_UV_MV);
		eval(r.bus_mV > CONFIG_BAC_PWR_5V_OV_MV,
		     r.bus_mV <= CONFIG_BAC_PWR_5V_OV_MV - CONFIG_BAC_PWR_HYST_MV, ALERT_5V_OV,
		     BAC_PWR_OVER_VOLTAGE, BAC_RAIL_5V_MAIN, r.bus_mV, CONFIG_BAC_PWR_5V_OV_MV);
		eval(r.current_mA > OC_5V_MA, r.current_mA <= OC_5V_MA - CONFIG_BAC_PWR_HYST_MA,
		     ALERT_5V_OC, BAC_PWR_OVER_CURRENT, BAC_RAIL_5V_MAIN, (uint16_t)r.current_mA,
		     OC_5V_MA);
	}

	if (bac_ads1115_read_battery_mV(&v) == 0) {
		eval(v < CONFIG_BAC_PWR_BAT_UV_MV,
		     v >= CONFIG_BAC_PWR_BAT_UV_MV + CONFIG_BAC_PWR_HYST_MV, ALERT_BAT_UV,
		     BAC_PWR_UNDER_VOLTAGE, BAC_RAIL_VBAT, (uint16_t)v, CONFIG_BAC_PWR_BAT_UV_MV);
		eval(v > CONFIG_BAC_PWR_BAT_OV_MV,
		     v <= CONFIG_BAC_PWR_BAT_OV_MV - CONFIG_BAC_PWR_HYST_MV, ALERT_BAT_OV,
		     BAC_PWR_OVER_VOLTAGE, BAC_RAIL_VBAT, (uint16_t)v, CONFIG_BAC_PWR_BAT_OV_MV);
	}

	if (bac_tmp1075_read_mC(&v) == 0) {
		/* deci-Celsius in the alert fields so the value fits uint16_t. */
		eval(v > CONFIG_BAC_PWR_OT_MC, v <= CONFIG_BAC_PWR_OT_MC - CONFIG_BAC_PWR_HYST_MC,
		     ALERT_TEMP_OT, BAC_PWR_OVER_TEMP, BAC_RAIL_3V3_BKP, (uint16_t)(v / 100),
		     (uint16_t)(CONFIG_BAC_PWR_OT_MC / 100));
	}
}
