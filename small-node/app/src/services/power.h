/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_SERVICES_POWER_H
#define BAC_SERVICES_POWER_H

/**
 * EPS power-rail control.
 *
 * Drives the regulator-module enable lines (vreg1_en = VREG_1/5V,
 * vreg2_en = VREG_2/3V3) and the 3V3_BKP enable on the EPS Main Board v2,
 * and reads the PGOOD inputs back. This is what turns the EPS from a
 * passive monitor into an actuator: without it the EN pins sit at the
 * board default and the rails are not under firmware control.
 *
 * Maps the bacBus rail ids (enum bac_pwr_rail, msg_defs.h) onto the board
 * GPIOs:
 *   BAC_RAIL_5V_MAIN  -> vreg1_en  (+ vreg1_pgood)
 *   BAC_RAIL_3V3_MAIN -> vreg2_en  (+ vreg2_pgood)
 *   BAC_RAIL_3V3_BKP  -> bkp_3v3_en (no PGOOD line)
 * BAC_RAIL_VBAT is not a switchable regulator rail here (it is gated by the
 * load switch, handled separately) and returns -EINVAL.
 *
 * When CONFIG_BAC_POWER_RAILS is disabled the API degrades to no-op stubs
 * (same pattern as the sensor drivers), so callers such as the HK builder
 * need no #ifdef guards.
 */

#include <errno.h>
#include <stdbool.h>
#include <stdint.h>

#include <bac/msg_defs.h> /* enum bac_pwr_rail, BAC_PWR_ST_* state bits */

#if defined(CONFIG_BAC_POWER_RAILS)

/**
 * Configure the rail GPIOs and run the power-up sequence: enable 3V3_BKP,
 * then the two regulator rails, waiting up to CONFIG_BAC_RAIL_PGOOD_TIMEOUT_MS
 * for each PGOOD to assert. Logs and raises an FDIR alert on a PGOOD timeout.
 *
 * @return 0 if all rails reached PGOOD, -ETIMEDOUT if a rail did not (rails
 *         are still left enabled), -ENODEV if the GPIOs are not ready.
 */
int bac_power_rails_up(void);

/**
 * Enable or disable a single rail.
 * @return 0 on success, -EINVAL for a non-switchable rail, -ENODEV if the
 *         GPIO is not ready, or a negative GPIO error.
 */
int bac_power_set_rail(enum bac_pwr_rail rail, bool on);

/** @return the current pwr_rail_state bitfield (BAC_PWR_ST_*). */
uint8_t bac_power_rail_state(void);

/** @return true if the rail is on and past CONFIG_ROCI_RAIL_PGOOD_BLANK_MS since its enable edge.
 */
bool roci_power_pgood_valid(enum bac_pwr_rail rail);

/**
 * Cross-check a regulator rail against its INA219 bus voltage; one FDIR error per episode.
 * @return true from the second reading in a row of a valid PGOOD high and under half the nominal.
 */
bool roci_power_check_rail_output(enum bac_pwr_rail rail, uint16_t bus_mV);

/**
 * Enable or disable the battery charger (BQ25306 STB line). The charger is
 * enabled by default on the module (STB pulled low); driving STB high asserts
 * standby and stops charging.
 * @return 0 on success, -ENODEV if the GPIO is not ready.
 */
int bac_power_set_charger(bool enable);

/** @return true if the charger STAT line reads "charging" (open-drain low). */
bool bac_power_charging(void);

/**
 * Enable the load-switch (TPS1HB08) current/temperature diagnostics output.
 * The battery load switch itself is gated by the deployment-switch inhibit
 * hardware, not by firmware; this only drives the SNS diagnostics path.
 * @return 0 on success, -ENODEV if the GPIO is not ready.
 */
int bac_power_set_lsw_diag(bool enable);

/** @return true if the input power mux (TPS2121) runs the board from USB, false from VPV. */
bool roci_power_input_usb(void);

/**
 * Load-switch current from LSW_VSNS; saturated is a TPS1HB08 fault, one FDIR warning per fault.
 * @return 0 with *out_mA set, or -EIO.
 */
int roci_power_lsw_sns_to_mA(int32_t sns_uV, bool saturated, int32_t *out_mA);

/**
 * Load-switch current in mA: SEL1 low and DIA_EN high, then one LSW_VSNS conversion.
 * @return 0, -EINVAL, -ENODATA (diagnostics off by command), -EIO (fault) or the ADS1115 error.
 */
int roci_power_read_lsw_mA(int32_t *out_mA);

#else /* !CONFIG_BAC_POWER_RAILS — no-op stubs */

static inline int bac_power_rails_up(void)
{
	return -ENODEV;
}

static inline int bac_power_set_rail(enum bac_pwr_rail rail, bool on)
{
	(void)rail;
	(void)on;
	return -ENODEV;
}

static inline uint8_t bac_power_rail_state(void)
{
	return 0U;
}

static inline bool roci_power_pgood_valid(enum bac_pwr_rail rail)
{
	(void)rail;
	return false;
}

static inline bool roci_power_check_rail_output(enum bac_pwr_rail rail, uint16_t bus_mV)
{
	(void)rail;
	(void)bus_mV;
	return false;
}

static inline int bac_power_set_charger(bool enable)
{
	(void)enable;
	return -ENODEV;
}

static inline bool bac_power_charging(void)
{
	return false;
}

static inline int bac_power_set_lsw_diag(bool enable)
{
	(void)enable;
	return -ENODEV;
}

static inline bool roci_power_input_usb(void)
{
	return false;
}

static inline int roci_power_lsw_sns_to_mA(int32_t sns_uV, bool saturated, int32_t *out_mA)
{
	(void)sns_uV;
	(void)saturated;
	(void)out_mA;
	return -ENODEV;
}

static inline int roci_power_read_lsw_mA(int32_t *out_mA)
{
	(void)out_mA;
	return -ENODEV;
}

#endif /* CONFIG_BAC_POWER_RAILS */

#endif /* BAC_SERVICES_POWER_H */
