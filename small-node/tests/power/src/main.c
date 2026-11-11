/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>
#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/adc.h>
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
static const struct gpio_dt_spec lsw_sel = SPEC(lsw_sel);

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
	zassert_ok(gpio_pin_configure_dt(&lsw_sel, GPIO_OUTPUT_INACTIVE));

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

/* v2r3.1: ±2.048 V through R207/R208 90k/16k, the old raw * 6625 / 16000. */
ZTEST(roci_power, test_ads1115_battery_conversion_v2r3_1)
{
	zassert_equal(roci_ads1115_divider_mV(0, 2048, 106000, 16000), 0);
	zassert_equal(roci_ads1115_divider_mV(16000, 2048, 106000, 16000), 6625);
	zassert_equal(roci_ads1115_divider_mV(17872, 2048, 106000, 16000), 7400);
	zassert_equal(roci_ads1115_divider_mV(INT16_MAX, 2048, 106000, 16000), 13567,
		      "positive full scale, truncated");
	zassert_equal(roci_ads1115_divider_mV(INT16_MIN, 2048, 106000, 16000), -13568,
		      "negative full scale is exact");
}

/* v2r4: ±1.024 V through R207/R208 100k/5k1; 2S 8.4 V and 4S 16.8 V both fit. */
ZTEST(roci_power, test_ads1115_battery_conversion_v2r4)
{
	zassert_equal(roci_ads1115_divider_mV(13044, 1024, 105100, 5100), 8400);
	zassert_equal(roci_ads1115_divider_mV(26087, 1024, 105100, 5100), 16799);
	zassert_equal(roci_ads1115_divider_mV(INT16_MAX, 1024, 105100, 5100), 21101);
	zassert_equal(roci_ads1115_divider_mV(INT16_MIN, 1024, 105100, 5100), -21102);
}

ZTEST(roci_power, test_ads1115_microvolt_conversion)
{
	zassert_equal(bac_ads1115_raw_to_uV(0, 2048), 0);
	zassert_equal(bac_ads1115_raw_to_uV(2, 2048), 125, "LSB is 62.5 uV at ±2.048 V");
	zassert_equal(bac_ads1115_raw_to_uV(-2, 2048), -125);
	zassert_equal(bac_ads1115_raw_to_uV(2, 1024), 62, "LSB is 31.25 uV at ±1.024 V");
	zassert_equal(bac_ads1115_raw_to_uV(INT16_MAX, 2048), 2047937);
}

ZTEST(roci_power, test_ads1115_fsr_to_gain)
{
	static const struct {
		uint16_t fsr_mV;
		enum adc_gain gain;
	} map[] = {
		{6144, ADC_GAIN_1_3}, {4096, ADC_GAIN_1_2}, {2048, ADC_GAIN_1},
		{1024, ADC_GAIN_2},   {512, ADC_GAIN_4},    {256, ADC_GAIN_8},
	};
	enum adc_gain gain;

	for (size_t i = 0; i < ARRAY_SIZE(map); i++) {
		gain = ADC_GAIN_128;
		zassert_ok(roci_ads1115_fsr_gain(map[i].fsr_mV, &gain), "%u mV", map[i].fsr_mV);
		zassert_equal(gain, map[i].gain, "%u mV", map[i].fsr_mV);
	}
	gain = ADC_GAIN_128;
	zassert_equal(roci_ads1115_fsr_gain(3000, &gain), -EINVAL);
	zassert_equal(gain, ADC_GAIN_128, "an unsupported range leaves the gain alone");
	zassert_equal(roci_ads1115_fsr_gain(0, &gain), -EINVAL);
}

ZTEST(roci_power, test_null_and_range_guards)
{
	int16_t raw = 0;
	int32_t uV = 0;
	bool sat = false;

	zassert_equal(bac_ads1115_read_raw(BAC_ADS1115_AIN0, 2048, NULL), -EINVAL,
		      "a null output pointer must be refused");
	zassert_equal(bac_ads1115_read_raw(BAC_ADS1115_AIN_COUNT, 2048, &raw), -EINVAL,
		      "a channel past the end must be refused");
	zassert_equal(bac_ads1115_read_raw(BAC_ADS1115_AIN0, 3000, &raw), -EINVAL,
		      "an unsupported range must be refused");
	zassert_equal(bac_ads1115_read_battery_mV(NULL), -EINVAL);
	zassert_equal(roci_ads1115_read_lsw_uV(NULL, &sat), -EINVAL);
	zassert_equal(roci_ads1115_read_lsw_uV(&uV, NULL), -EINVAL);
}

ZTEST(roci_power, test_absent_sensor_reports_failure)
{
	int16_t raw = 0x5A5A;
	int32_t mV = 0x5A5A;
	int32_t uV = 0x5A5A;
	bool sat = false;

	zassert_not_equal(bac_ads1115_read_raw(BAC_ADS1115_AIN0, 2048, &raw), 0,
			  "an absent ADS1115 must not report success");
	zassert_equal(raw, 0x5A5A, "a failed read must not write the output");

	zassert_not_equal(bac_ads1115_read_battery_mV(&mV), 0);
	zassert_equal(mV, 0x5A5A, "a failed read must not write the output");

	zassert_not_equal(roci_ads1115_read_lsw_uV(&uV, &sat), 0);
	zassert_equal(uV, 0x5A5A, "a failed read must not write the output");
	zassert_false(sat);

	zassert_not_equal(bac_ads1115_init(), 0);
}

/* 0.2 V/A through the 1 kΩ R206 of the test devicetree: 10 A is 2.0 V. */
ZTEST(roci_power, test_lsw_sns_conversion)
{
	int32_t mA = -1;

	zassert_ok(roci_power_lsw_sns_to_mA(2000000, false, &mA));
	zassert_equal(mA, 10000);
	zassert_ok(roci_power_lsw_sns_to_mA(200, false, &mA));
	zassert_equal(mA, 1);
	zassert_ok(roci_power_lsw_sns_to_mA(0, false, &mA));
	zassert_equal(mA, 0);
}

ZTEST(roci_power, test_lsw_full_scale_is_a_fault)
{
	int32_t mA = 1234;

	zassert_equal(roci_power_lsw_sns_to_mA(2047937, true, &mA), -EIO,
		      "a saturated SNS is a fault, not 10 A and more");
	zassert_equal(mA, 1234, "a fault must not write the output");
	zassert_equal(roci_power_lsw_sns_to_mA(2047937, true, &mA), -EIO, "still a fault");

	zassert_ok(roci_power_lsw_sns_to_mA(400000, false, &mA), "the fault clears");
	zassert_equal(mA, 2000);
}

ZTEST(roci_power, test_lsw_read_sets_current_sense)
{
	int32_t mA = 1234;

	zassert_equal(roci_power_read_lsw_mA(NULL), -EINVAL);

	zassert_ok(bac_power_set_lsw_diag(false));
	zassert_equal(roci_power_read_lsw_mA(&mA), -ENODATA,
		      "no reading while diagnostics are off by command");
	zassert_equal(phys(&lsw_dia_en), 0, "the read must not override the command");

	zassert_ok(gpio_pin_configure_dt(&lsw_sel, GPIO_OUTPUT_ACTIVE));
	zassert_ok(bac_power_set_lsw_diag(true));
	zassert_not_equal(roci_power_read_lsw_mA(&mA), 0, "the ADS1115 is absent in this suite");
	zassert_equal(mA, 1234, "a failed read must not write the output");
	zassert_equal(phys(&lsw_sel), 0, "SEL1 low selects the current sense");
	zassert_equal(phys(&lsw_dia_en), 1, "DIA_EN high enables SNS");
}

ZTEST(roci_power, test_pgood_blanked_after_an_enable_edge)
{
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, false));
	zassert_false(roci_power_pgood_valid(BAC_RAIL_5V_MAIN), "a rail that is off has no PGOOD");

	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
	zassert_false(roci_power_pgood_valid(BAC_RAIL_5V_MAIN), "blanked right after the edge");

	k_sleep(K_MSEC(CONFIG_ROCI_RAIL_PGOOD_BLANK_MS));
	zassert_true(roci_power_pgood_valid(BAC_RAIL_5V_MAIN), "valid once the blanking is over");

	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
	zassert_true(roci_power_pgood_valid(BAC_RAIL_5V_MAIN),
		     "re-asserting an enable that is already high is no edge");

	zassert_false(roci_power_pgood_valid(BAC_RAIL_3V3_BKP), "3V3_BKP has no PGOOD line");
	zassert_false(roci_power_pgood_valid(BAC_RAIL_VBAT));
}

ZTEST(roci_power, test_pgood_blanked_after_power_up)
{
	zassert_ok(bac_power_rails_up());
	zassert_false(roci_power_pgood_valid(BAC_RAIL_5V_MAIN), "blanked right after power-up");
	zassert_false(roci_power_pgood_valid(BAC_RAIL_3V3_MAIN), "blanked right after power-up");
	k_sleep(K_MSEC(CONFIG_ROCI_RAIL_PGOOD_BLANK_MS));
	zassert_true(roci_power_pgood_valid(BAC_RAIL_5V_MAIN));
	zassert_true(roci_power_pgood_valid(BAC_RAIL_3V3_MAIN));
}

ZTEST(roci_power, test_pgood_high_without_output_is_a_missing_module)
{
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, false));
	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_MAIN, false));
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, true));
	zassert_ok(bac_power_set_rail(BAC_RAIL_3V3_MAIN, true));
	drive_input(&vreg1_pg, 1);
	drive_input(&vreg2_pg, 1);

	zassert_false(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 0), "PGOOD is still blanked");
	k_sleep(K_MSEC(CONFIG_ROCI_RAIL_PGOOD_BLANK_MS));

	zassert_false(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 4950));
	zassert_false(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 120),
		      "one low reading may be the INA219 still averaging a recovery");
	zassert_true(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 120),
		     "PGOOD high, no output, twice");
	zassert_true(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 120), "still missing");
	zassert_false(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 2500),
		      "half the nominal counts as present");
	zassert_false(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 120),
		      "a present reading starts the count again");
	zassert_false(roci_power_check_rail_output(BAC_RAIL_3V3_MAIN, 1649));
	zassert_true(roci_power_check_rail_output(BAC_RAIL_3V3_MAIN, 1649));
	zassert_false(roci_power_check_rail_output(BAC_RAIL_3V3_MAIN, 3290));

	drive_input(&vreg1_pg, 0);
	zassert_false(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 0),
		      "PGOOD low is a rail fault for the monitor, not a missing module");
	zassert_ok(bac_power_set_rail(BAC_RAIL_5V_MAIN, false));
	drive_input(&vreg1_pg, 1);
	zassert_false(roci_power_check_rail_output(BAC_RAIL_5V_MAIN, 0), "a rail that is off");
	zassert_false(roci_power_check_rail_output(BAC_RAIL_3V3_BKP, 0), "3V3_BKP has no PGOOD");
}
