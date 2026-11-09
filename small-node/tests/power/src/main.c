/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>
#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/ztest.h>

#include <bac/msg_defs.h>

#include "sensors/ads1115.h"
#include "services/power.h"

#define SPEC(label) GPIO_DT_SPEC_GET(DT_NODELABEL(label), gpios)

static const struct gpio_dt_spec vreg1_en = SPEC(vreg1_en);
static const struct gpio_dt_spec vreg2_en = SPEC(vreg2_en);
static const struct gpio_dt_spec bkp_en = SPEC(bkp_3v3_en);
static const struct gpio_dt_spec vreg1_pg = SPEC(vreg1_pgood);
static const struct gpio_dt_spec vreg2_pg = SPEC(vreg2_pgood);
static const struct gpio_dt_spec chg_stb = SPEC(chg_stb);
static const struct gpio_dt_spec chg_stat = SPEC(chg_stat);
static const struct gpio_dt_spec lsw_dia_en = SPEC(lsw_dia_en);
static const struct gpio_dt_spec vin_stat = SPEC(usb_mux_stat);

/* Physical pin level, ignoring GPIO_ACTIVE_LOW. */
static int phys(const struct gpio_dt_spec *spec)
{
	return gpio_emul_output_get(spec->port, spec->pin);
}

static void drive_input(const struct gpio_dt_spec *spec, int value)
{
	zassert_ok(gpio_emul_input_set(spec->port, spec->pin, value),
		   "failed to drive input pin %u", spec->pin);
}

static void power_before(void *fixture)
{
	ARG_UNUSED(fixture);

	/* gpio_emul only drives pins configured as inputs. */
	zassert_ok(gpio_pin_configure_dt(&vreg1_pg, GPIO_INPUT));
	zassert_ok(gpio_pin_configure_dt(&vreg2_pg, GPIO_INPUT));
	zassert_ok(gpio_pin_configure_dt(&chg_stat, GPIO_INPUT));
	zassert_ok(gpio_pin_configure_dt(&vin_stat, GPIO_INPUT));

	zassert_ok(gpio_pin_configure_dt(&vreg1_en, GPIO_OUTPUT_INACTIVE));
	zassert_ok(gpio_pin_configure_dt(&vreg2_en, GPIO_OUTPUT_INACTIVE));
	zassert_ok(gpio_pin_configure_dt(&bkp_en, GPIO_OUTPUT_INACTIVE));
	zassert_ok(gpio_pin_configure_dt(&chg_stb, GPIO_OUTPUT_INACTIVE));
	zassert_ok(gpio_pin_configure_dt(&lsw_dia_en, GPIO_OUTPUT_INACTIVE));

	drive_input(&vreg1_pg, 1);
	drive_input(&vreg2_pg, 1);
	drive_input(&chg_stat, 1);
}

ZTEST_SUITE(roci_power, NULL, NULL, power_before, NULL, NULL);

ZTEST(roci_power, test_rail_to_pin_mapping)
{
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
	zassert_equal(phys(&vreg1_en), 1, "5V_MAIN must drive VREG_1_EN");
	zassert_equal(phys(&vreg2_en), 0, "5V_MAIN must not touch VREG_2_EN");
	zassert_equal(phys(&bkp_en), 0, "5V_MAIN must not touch 3V3_BKP_EN");

	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_MAIN, true));
	zassert_equal(phys(&vreg2_en), 1, "3V3_MAIN must drive VREG_2_EN");

	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_BKP, true));
	zassert_equal(phys(&bkp_en), 1, "3V3_BKP must drive 3V3_BKP_EN");

	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, false));
	zassert_equal(phys(&vreg1_en), 0, "clearing 5V_MAIN must clear VREG_1_EN");
	zassert_equal(phys(&vreg2_en), 1, "clearing 5V_MAIN must leave 3V3_MAIN alone");
}

ZTEST(roci_power, test_vbat_rail_is_refused)
{
	zassert_equal(bac_power_set_rail(BAC_RAIL_VBAT, false), -EINVAL,
		      "VBAT has no enable line and must be refused");
	zassert_equal(bac_power_set_rail(BAC_RAIL_VBAT, true), -EINVAL);
}

ZTEST(roci_power, test_charger_standby_polarity)
{
	zassert_ok(bac_power_set_charger(true));
	zassert_equal(phys(&chg_stb), 0, "enabling the charger drives STB low");

	zassert_ok(bac_power_set_charger(false));
	zassert_equal(phys(&chg_stb), 1, "standby drives STB high");
}

ZTEST(roci_power, test_charging_sense_is_inverted)
{
	drive_input(&chg_stat, 0);
	zassert_true(bac_power_charging(), "STAT low means charging");

	drive_input(&chg_stat, 1);
	zassert_false(bac_power_charging(), "STAT high means not charging");
}

ZTEST(roci_power, test_input_source_follows_vin_stat)
{
	drive_input(&vin_stat, 1);
	zassert_true(roci_power_input_usb(), "VIN_STAT high means the mux runs from USB");

	drive_input(&vin_stat, 0);
	zassert_false(roci_power_input_usb(), "VIN_STAT low means the mux runs from VPV");
}

ZTEST(roci_power, test_rails_up_leaves_vin_stat_readable)
{
	zassert_ok(bac_power_rails_up());

	drive_input(&vin_stat, 1);
	zassert_true(roci_power_input_usb());
	drive_input(&vin_stat, 0);
	zassert_false(roci_power_input_usb());
}

ZTEST(roci_power, test_load_switch_diagnostics)
{
	zassert_ok(bac_power_set_lsw_diag(true));
	zassert_equal(phys(&lsw_dia_en), 1);

	zassert_ok(bac_power_set_lsw_diag(false));
	zassert_equal(phys(&lsw_dia_en), 0);
}

ZTEST(roci_power, test_rail_state_bitfield)
{
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_MAIN, false));
	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_BKP, true));
	zassert_ok(bac_power_set_charger(true));
	drive_input(&vreg1_pg, 1);
	drive_input(&vreg2_pg, 0);
	drive_input(&chg_stat, 0);

	const uint8_t st = bac_power_rail_state();

	zassert_true(st & BAC_PWR_ST_VREG1_EN, "VREG1 was commanded on");
	zassert_false(st & BAC_PWR_ST_VREG2_EN, "VREG2 was commanded off");
	zassert_true(st & BAC_PWR_ST_BKP_EN, "BKP was commanded on");
	zassert_true(st & BAC_PWR_ST_VREG1_PGOOD, "VREG1 PGOOD is high");
	zassert_false(st & BAC_PWR_ST_VREG2_PGOOD, "VREG2 PGOOD is low");
	zassert_true(st & BAC_PWR_ST_CHG_EN, "charger was enabled");
	zassert_true(st & BAC_PWR_ST_CHARGING, "STAT low means charging");

	drive_input(&vreg1_pg, 0);
	zassert_true(bac_power_rail_state() & BAC_PWR_ST_VREG1_EN,
		     "losing PGOOD must not clear the commanded enable bit");
	zassert_false(bac_power_rail_state() & BAC_PWR_ST_VREG1_PGOOD,
		      "losing PGOOD must clear the PGOOD bit");
}

ZTEST(roci_power, test_rails_up_with_pgood)
{
	drive_input(&vreg1_pg, 1);
	drive_input(&vreg2_pg, 1);

	zassert_ok(bac_power_rails_up(), "both PGOOD high must bring the rails up");

	zassert_equal(phys(&vreg1_en), 1, "VREG_1 enabled");
	zassert_equal(phys(&vreg2_en), 1, "VREG_2 enabled");
	zassert_equal(phys(&bkp_en), 1, "3V3_BKP must be left asserted");

	const uint8_t st = bac_power_rail_state();

	zassert_true(st & BAC_PWR_ST_VREG1_EN);
	zassert_true(st & BAC_PWR_ST_VREG2_EN);
	zassert_true(st & BAC_PWR_ST_BKP_EN);
}

ZTEST(roci_power, test_rails_up_times_out_without_pgood)
{
	drive_input(&vreg1_pg, 0);
	drive_input(&vreg2_pg, 1);

	zassert_equal(bac_power_rails_up(), -ETIMEDOUT,
		      "a regulator that never asserts PGOOD must be reported");

	zassert_equal(phys(&vreg1_en), 1, "the rail stays commanded on after a timeout");

	const uint8_t st = bac_power_rail_state();

	zassert_true(st & BAC_PWR_ST_VREG1_EN, "the commanded bit reflects the request");
	zassert_false(st & BAC_PWR_ST_VREG1_PGOOD, "and PGOOD reflects reality");
	zassert_true(st & BAC_PWR_ST_VREG2_PGOOD, "the healthy rail is unaffected");
}

/* 6625/16000: 62.5 uV LSB through the 90k/16k divider. */
ZTEST(roci_power, test_ads1115_battery_conversion)
{
	zassert_equal(bac_ads1115_raw_to_battery_mV(0), 0);
	zassert_equal(bac_ads1115_raw_to_battery_mV(16000), 6625,
		      "one full divider ratio worth of counts");
	zassert_equal(bac_ads1115_raw_to_battery_mV(INT16_MAX), 13567,
		      "positive full scale, truncated");
	zassert_equal(bac_ads1115_raw_to_battery_mV(INT16_MIN), -13568,
		      "negative full scale is exact");

	zassert_equal(bac_ads1115_raw_to_battery_mV(17872), 7400);
}

ZTEST(roci_power, test_ads1115_microvolt_conversion)
{
	zassert_equal(bac_ads1115_raw_to_uV(0), 0);
	zassert_equal(bac_ads1115_raw_to_uV(2), 125, "LSB is 62.5 uV");
	zassert_equal(bac_ads1115_raw_to_uV(-2), -125);
}

ZTEST(roci_power, test_null_and_range_guards)
{
	int16_t raw = 0;

	zassert_equal(bac_ads1115_read_raw(BAC_ADS1115_AIN0, NULL), -EINVAL,
		      "a null output pointer must be refused");
	zassert_equal(bac_ads1115_read_battery_mV(NULL), -EINVAL);
	zassert_equal(bac_ads1115_read_raw(BAC_ADS1115_AIN_COUNT, &raw), -EINVAL,
		      "a channel past the end must be refused");
}

ZTEST(roci_power, test_absent_sensor_reports_failure)
{
	int16_t raw = 0x5A5A;
	int32_t mV = 0x5A5A;

	zassert_not_equal(bac_ads1115_read_raw(BAC_ADS1115_AIN0, &raw), 0,
			  "an absent ADS1115 must not report success");
	zassert_equal(raw, 0x5A5A, "a failed read must not write the output");

	zassert_not_equal(bac_ads1115_read_battery_mV(&mV), 0);
	zassert_equal(mV, 0x5A5A, "a failed read must not write the output");
}
