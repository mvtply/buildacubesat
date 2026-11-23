/* SPDX-License-Identifier: Apache-2.0 */

#include "power.h"

#include <errno.h>

#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include <bac/pwr_rails.h>

#include "fdir.h"
#include "sensors/ads1115.h"

LOG_MODULE_REGISTER(power, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * FDIR subsystem / error codes for the power domain. BAC_FDIR_SS_EPS_RAIL
 * matches the id used by the rail-health monitor in eps_node.c so the SBC
 * bridge maps both to the same subsystem; the error code distinguishes a
 * power-up PGOOD timeout from the monitor's runtime PGOOD-lost edge.
 * `context` carries the rail id (1 = VREG_1, 2 = VREG_2).
 */
#define BAC_FDIR_SS_EPS_RAIL            0x10
#define BAC_FDIR_ERR_RAIL_PGOOD_TIMEOUT 0x0002
/* LSW_VSNS at full scale (TPS1HB08 fault); `context` is the SNS voltage in µV. */
#define BAC_FDIR_ERR_LSW_SNS_FAULT      0x0003
/* PGOOD high with the output under half its nominal: module missing or PGOOD stuck high. */
#define BAC_FDIR_ERR_RAIL_NO_OUTPUT     0x0004
/* Low readings in a row that report a missing module: the INA219 may lag a rail recovery. */
#define RAIL_NO_OUTPUT_READINGS         2

/*
 * Devicetree-bound rail GPIOs (see bac/eps_stm32f405.dts). All ACTIVE_HIGH:
 * driving the EN output active turns the rail on.
 *   vreg1_en (PC0)  -> VREG_1 = 5V_MAIN   (PGOOD on PC2)
 *   vreg2_en (PC3)  -> VREG_2 = 3V3_MAIN  (PGOOD on PC1)
 *   bkp_3v3_en (PB0)-> 3V3_BKP            (no PGOOD line)
 */
static const struct gpio_dt_spec vreg1_en = GPIO_DT_SPEC_GET(DT_NODELABEL(vreg1_en), gpios);
static const struct gpio_dt_spec vreg2_en = GPIO_DT_SPEC_GET(DT_NODELABEL(vreg2_en), gpios);
static const struct gpio_dt_spec bkp_en = GPIO_DT_SPEC_GET(DT_NODELABEL(bkp_3v3_en), gpios);
static const struct gpio_dt_spec vreg1_pg = GPIO_DT_SPEC_GET(DT_NODELABEL(vreg1_pgood), gpios);
static const struct gpio_dt_spec vreg2_pg = GPIO_DT_SPEC_GET(DT_NODELABEL(vreg2_pgood), gpios);

/*
 * Charger (BQ25306) and load-switch (TPS1HB08) control. chg_stb (PA1,
 * ACTIVE_HIGH) asserts charger standby when high; the module pulls it low so
 * the charger is enabled by default. chg_stat (PA0) is the open-drain STAT
 * line: low = charging, high (external pull-up) = idle/complete/fault, so the
 * "charging" sense is the inverse of the raw level. lsw_dia_en (PA2) enables
 * the load-switch SNS diagnostics; lsw_sel (PA3) selects the diagnostics
 * channel. The load switch's main on/off is gated by the deployment-switch
 * inhibit hardware, not by these pins.
 */
static const struct gpio_dt_spec chg_stb = GPIO_DT_SPEC_GET(DT_NODELABEL(chg_stb), gpios);
static const struct gpio_dt_spec chg_stat = GPIO_DT_SPEC_GET(DT_NODELABEL(chg_stat), gpios);
static const struct gpio_dt_spec lsw_dia_en = GPIO_DT_SPEC_GET(DT_NODELABEL(lsw_dia_en), gpios);
static const struct gpio_dt_spec lsw_sel = GPIO_DT_SPEC_GET(DT_NODELABEL(lsw_sel), gpios);
/* TPS2121 ST (PA10): high = power mux on USB, low = on VPV */
static const struct gpio_dt_spec vin_stat = GPIO_DT_SPEC_GET(DT_NODELABEL(usb_mux_stat), gpios);

/* TPS1HB08 SNS current ratio: 0.2 V/A through R206 1 kΩ on v2r4 (DS rev. E, pp. 40-41) */
#define TPS1HB08_K_SNS 5000
#define LSW_SENSE_OHM  DT_PROP(DT_PATH(zephyr_user), lsw_vsns_sense_ohms)
BUILD_ASSERT(LSW_SENSE_OHM > 0, "zephyr,user: lsw-vsns-sense-ohms must be positive");

/* Commanded LSW diagnostics state (DIA_EN), and the SNS fault latch for the FDIR edge. */
static atomic_t lsw_diag_on;
static atomic_t lsw_fault;
/* Holds DIA_EN and SEL1 steady from the pin setup through the LSW_VSNS conversion. */
K_MUTEX_DEFINE(lsw_lock);

/* Commanded charger-enable state (mirrors BAC_PWR_ST_CHG_EN). */
static atomic_t chg_en;

/* k_uptime_get_32() of the last enable edge of VREG_1 and VREG_2, for the PGOOD blanking. */
static atomic_t vreg_on_ms[2];
/* BAC_PWR_ST_*_EN bits of the rails latched as "PGOOD without output" for the FDIR edge. */
static atomic_t no_output_bits;
/* Readings in a row of VREG_1 and VREG_2 with PGOOD high and no output. */
static atomic_t low_readings[2];

static atomic_t *vreg_on_slot(enum bac_pwr_rail rail)
{
	switch (rail) {
	case BAC_RAIL_5V_MAIN:
		return &vreg_on_ms[0];
	case BAC_RAIL_3V3_MAIN:
		return &vreg_on_ms[1];
	default:
		return NULL;
	}
}

static void note_enable_edge(enum bac_pwr_rail rail)
{
	atomic_t *slot = vreg_on_slot(rail);

	if (slot != NULL) {
		atomic_set(slot, (atomic_val_t)k_uptime_get_32());
	}
}

/*
 * Commanded enable state (BAC_PWR_ST_*_EN bits), held in an atomic so the HK
 * builder can read it from its own thread.
 */
static atomic_t en_bits;

/*
 * Serializes the compound "drive EN/STB GPIO + update the bookkeeping bit"
 * operations. The rail/charger setters are called concurrently from the
 * telecommand thread, the rail-health monitor (recovery), and bac_eps_set_mode,
 * so the GPIO write and the en_bits/chg_en update must be one atomic section to
 * keep the physical pin and the reported state consistent. Priority-inheriting
 * (Zephyr k_mutex) so the high-priority monitor is not blocked unboundedly.
 */
K_MUTEX_DEFINE(rail_lock);

/* PGOOD poll granularity during the power-up wait. */
#define PGOOD_POLL_STEP_MS 5

static bool input_usb(void)
{
	return gpio_is_ready_dt(&vin_stat) && gpio_pin_get_dt(&vin_stat) > 0;
}

static int wait_pgood(const struct gpio_dt_spec *pg, const char *name, uint32_t rail_id)
{
	const int timeout = CONFIG_BAC_RAIL_PGOOD_TIMEOUT_MS;

	for (int waited = 0; waited <= timeout; waited += PGOOD_POLL_STEP_MS) {
		if (gpio_pin_get_dt(pg) > 0) {
			return 0;
		}
		k_sleep(K_MSEC(PGOOD_POLL_STEP_MS));
	}

	LOG_ERR("%s: PGOOD not asserted within %d ms", name, timeout);
	bac_fdir_send(BAC_FDIR_ERROR, BAC_FDIR_SS_EPS_RAIL, BAC_FDIR_ERR_RAIL_PGOOD_TIMEOUT,
		      rail_id);
	return -ETIMEDOUT;
}

int bac_power_rails_up(void)
{
	int ret = 0;

	if (!gpio_is_ready_dt(&vreg1_en) || !gpio_is_ready_dt(&vreg2_en) ||
	    !gpio_is_ready_dt(&bkp_en) || !gpio_is_ready_dt(&vreg1_pg) ||
	    !gpio_is_ready_dt(&vreg2_pg)) {
		LOG_ERR("power rail GPIOs not ready");
		return -ENODEV;
	}

	/* Start from a known state. The two switchable regulator rails start
	 * deasserted; 3V3_BKP is configured ACTIVE and is never driven inactive,
	 * because it may feed the MCU's own supply (the LDO bootstrap rail) and
	 * deasserting it even momentarily could brown out the running firmware. */
	(void)gpio_pin_configure_dt(&vreg1_en, GPIO_OUTPUT_INACTIVE);
	(void)gpio_pin_configure_dt(&vreg2_en, GPIO_OUTPUT_INACTIVE);
	(void)gpio_pin_configure_dt(&bkp_en, GPIO_OUTPUT_ACTIVE);
	(void)gpio_pin_configure_dt(&vreg1_pg, GPIO_INPUT);
	(void)gpio_pin_configure_dt(&vreg2_pg, GPIO_INPUT);
	atomic_clear(&en_bits);
	atomic_or(&en_bits, BAC_PWR_ST_BKP_EN);

	/* Then the two regulator rails, each confirmed by PGOOD before moving on. */

	(void)gpio_pin_set_dt(&vreg1_en, 1);
	atomic_or(&en_bits, BAC_PWR_ST_VREG1_EN);
	note_enable_edge(BAC_RAIL_5V_MAIN);
	if (wait_pgood(&vreg1_pg, "VREG_1 (5V)", 1U) != 0) {
		ret = -ETIMEDOUT;
	}

	(void)gpio_pin_set_dt(&vreg2_en, 1);
	atomic_or(&en_bits, BAC_PWR_ST_VREG2_EN);
	note_enable_edge(BAC_RAIL_3V3_MAIN);
	if (wait_pgood(&vreg2_pg, "VREG_2 (3V3)", 2U) != 0) {
		ret = -ETIMEDOUT;
	}

	/* Charger: configure STB (output) + STAT (input), leave charging
	 * enabled. Load switch: enable the SNS diagnostics path so the
	 * current/temperature sense is available. Both are best-effort and do
	 * not gate the rail power-up result. */
	if (gpio_is_ready_dt(&chg_stb) && gpio_is_ready_dt(&chg_stat)) {
		(void)gpio_pin_configure_dt(&chg_stb, GPIO_OUTPUT_INACTIVE);
		(void)gpio_pin_configure_dt(&chg_stat, GPIO_INPUT);
		(void)bac_power_set_charger(true);
	}
	if (gpio_is_ready_dt(&lsw_dia_en) && gpio_is_ready_dt(&lsw_sel)) {
		(void)gpio_pin_configure_dt(&lsw_sel, GPIO_OUTPUT_INACTIVE);
		(void)gpio_pin_configure_dt(&lsw_dia_en, GPIO_OUTPUT_INACTIVE);
		(void)bac_power_set_lsw_diag(true);
	}
	if (gpio_is_ready_dt(&vin_stat)) {
		(void)gpio_pin_configure_dt(&vin_stat, GPIO_INPUT);
	}

	LOG_INF("power-up sequence done (rail_state=0x%02x, input %s)", bac_power_rail_state(),
		input_usb() ? "USB" : "VPV");
	return ret;
}

bool roci_power_input_usb(void)
{
	return input_usb();
}

int bac_power_set_rail(enum bac_pwr_rail rail, bool on)
{
	const struct gpio_dt_spec *en;
	atomic_val_t bit;
	int ret;

	switch (rail) {
	case BAC_RAIL_5V_MAIN:
		en = &vreg1_en;
		break;
	case BAC_RAIL_3V3_MAIN:
		en = &vreg2_en;
		break;
	case BAC_RAIL_3V3_BKP:
		en = &bkp_en;
		break;
	default:
		/* VBAT is gated by the load switch, not a regulator EN line. */
		return -EINVAL;
	}
	bit = roci_pwr_rail_en_bit(rail);

	if (!gpio_is_ready_dt(en)) {
		return -ENODEV;
	}

	/* GPIO write + bit update as one critical section so the pin and the
	 * reported state never disagree under concurrent callers. */
	k_mutex_lock(&rail_lock, K_FOREVER);
	const bool rising = on && (atomic_get(&en_bits) & bit) == 0;

	ret = gpio_pin_set_dt(en, on ? 1 : 0);
	if (ret == 0) {
		if (on) {
			atomic_or(&en_bits, bit);
		} else {
			atomic_and(&en_bits, ~bit);
		}
		if (rising) {
			note_enable_edge(rail);
		}
	}
	k_mutex_unlock(&rail_lock);

	if (ret != 0) {
		LOG_ERR("rail %d set %s failed: %d", (int)rail, on ? "on" : "off", ret);
		return ret;
	}
	LOG_INF("rail %d -> %s", (int)rail, on ? "ON" : "OFF");
	return 0;
}

int bac_power_set_charger(bool enable)
{
	int ret;

	if (!gpio_is_ready_dt(&chg_stb)) {
		return -ENODEV;
	}

	/* STB high asserts standby; enable means drive STB low. */
	k_mutex_lock(&rail_lock, K_FOREVER);
	ret = gpio_pin_set_dt(&chg_stb, enable ? 0 : 1);
	if (ret == 0) {
		atomic_set(&chg_en, enable ? 1 : 0);
	}
	k_mutex_unlock(&rail_lock);

	if (ret != 0) {
		LOG_ERR("charger STB set failed: %d", ret);
		return ret;
	}
	LOG_INF("charger %s", enable ? "ENABLED" : "STANDBY");
	return 0;
}

bool bac_power_charging(void)
{
	if (!gpio_is_ready_dt(&chg_stat)) {
		return false;
	}
	/* STAT is open-drain: low (logical 0) means charging. */
	return gpio_pin_get_dt(&chg_stat) == 0;
}

int bac_power_set_lsw_diag(bool enable)
{
	int ret;

	if (!gpio_is_ready_dt(&lsw_dia_en)) {
		return -ENODEV;
	}

	k_mutex_lock(&lsw_lock, K_FOREVER);
	ret = gpio_pin_set_dt(&lsw_dia_en, enable ? 1 : 0);
	if (ret == 0) {
		atomic_set(&lsw_diag_on, enable ? 1 : 0);
	}
	k_mutex_unlock(&lsw_lock);
	if (ret != 0) {
		LOG_ERR("load-switch diag set failed: %d", ret);
		return ret;
	}

	LOG_INF("load-switch diagnostics %s", enable ? "on" : "off");
	return 0;
}

int roci_power_lsw_sns_to_mA(int32_t sns_uV, bool saturated, int32_t *out_mA)
{
	if (saturated) {
		if (atomic_set(&lsw_fault, 1) == 0) {
			LOG_WRN("load switch SNS at full scale: TPS1HB08 fault");
			bac_fdir_send(BAC_FDIR_WARNING, BAC_FDIR_SS_EPS_RAIL,
				      BAC_FDIR_ERR_LSW_SNS_FAULT, (uint32_t)sns_uV);
		}
		return -EIO;
	}
	if (atomic_set(&lsw_fault, 0) == 1) {
		LOG_INF("load switch SNS fault cleared");
	}
	*out_mA = (int32_t)(((int64_t)sns_uV * TPS1HB08_K_SNS) / ((int64_t)LSW_SENSE_OHM * 1000));
	return 0;
}

int roci_power_read_lsw_mA(int32_t *out_mA)
{
	int32_t sns_uV = 0;
	bool saturated = false;
	int ret;

	if (out_mA == NULL) {
		return -EINVAL;
	}
	if (atomic_get(&lsw_diag_on) == 0) {
		return -ENODATA;
	}

	/* SEL1 low: SNS carries the load current, not the temperature. */
	k_mutex_lock(&lsw_lock, K_FOREVER);
	ret = gpio_pin_set_dt(&lsw_sel, 0);
	if (ret == 0) {
		ret = gpio_pin_set_dt(&lsw_dia_en, 1);
	}
	if (ret == 0) {
		ret = roci_ads1115_read_lsw_uV(&sns_uV, &saturated);
	}
	k_mutex_unlock(&lsw_lock);
	return (ret != 0) ? ret : roci_power_lsw_sns_to_mA(sns_uV, saturated, out_mA);
}

static bool pgood_valid(enum bac_pwr_rail rail)
{
	const atomic_t *slot = vreg_on_slot(rail);

	if (slot == NULL || (atomic_get(&en_bits) & roci_pwr_rail_en_bit(rail)) == 0) {
		return false;
	}
	return (uint32_t)(k_uptime_get_32() - (uint32_t)atomic_get(slot)) >=
	       CONFIG_ROCI_RAIL_PGOOD_BLANK_MS;
}

bool roci_power_pgood_valid(enum bac_pwr_rail rail)
{
	return pgood_valid(rail);
}

bool roci_power_check_rail_output(enum bac_pwr_rail rail, uint16_t bus_mV)
{
	const struct gpio_dt_spec *pg;
	uint16_t nominal_mV;
	uint32_t rail_id;
	atomic_t *low;

	switch (rail) {
	case BAC_RAIL_5V_MAIN:
		pg = &vreg1_pg;
		nominal_mV = 5000U;
		rail_id = 1U;
		low = &low_readings[0];
		break;
	case BAC_RAIL_3V3_MAIN:
		pg = &vreg2_pg;
		nominal_mV = 3300U;
		rail_id = 2U;
		low = &low_readings[1];
		break;
	default:
		return false;
	}

	const atomic_val_t bit = roci_pwr_rail_en_bit(rail);
	const bool missing =
		pgood_valid(rail) && gpio_pin_get_dt(pg) > 0 && bus_mV < nominal_mV / 2U;

	if (!missing) {
		atomic_set(low, 0);
		atomic_and(&no_output_bits, ~bit);
		return false;
	}
	if (atomic_inc(low) + 1 < RAIL_NO_OUTPUT_READINGS) {
		return false;
	}
	if ((atomic_or(&no_output_bits, bit) & bit) == 0) {
		LOG_ERR("rail %d: PGOOD high at %u mV, regulator module missing or PGOOD stuck",
			(int)rail, bus_mV);
		bac_fdir_send(BAC_FDIR_ERROR, BAC_FDIR_SS_EPS_RAIL, BAC_FDIR_ERR_RAIL_NO_OUTPUT,
			      rail_id);
	}
	return true;
}

uint8_t bac_power_rail_state(void)
{
	uint8_t st = (uint8_t)atomic_get(&en_bits);

	if (gpio_is_ready_dt(&vreg1_pg) && gpio_pin_get_dt(&vreg1_pg) > 0) {
		st |= BAC_PWR_ST_VREG1_PGOOD;
	}
	if (gpio_is_ready_dt(&vreg2_pg) && gpio_pin_get_dt(&vreg2_pg) > 0) {
		st |= BAC_PWR_ST_VREG2_PGOOD;
	}
	if (atomic_get(&chg_en) != 0) {
		st |= BAC_PWR_ST_CHG_EN;
	}
	/* cppcheck-suppress knownConditionTrueFalse ; only the power.h stub is always false */
	if (bac_power_charging()) {
		st |= BAC_PWR_ST_CHARGING;
	}
	return st;
}
