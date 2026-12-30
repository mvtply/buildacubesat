/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_SENSORS_ADS1115_H
#define BAC_SENSORS_ADS1115_H

#include <errno.h>
#include <stdbool.h>
#include <stdint.h>

#include <zephyr/drivers/adc.h>

/** EPS ADS1115 (U202, I2C1 @ 0x48); inputs, ranges and divider per revision in zephyr,user. */

/** Single-ended inputs; the value is the driver's ``input_positive``. */
enum bac_ads1115_channel {
	BAC_ADS1115_AIN0 = 0, /**< AIN0 vs GND */
	BAC_ADS1115_AIN1 = 1, /**< AIN1 vs GND */
	BAC_ADS1115_AIN2 = 2, /**< AIN2 vs GND */
	BAC_ADS1115_AIN3 = 3, /**< AIN3 vs GND */
	BAC_ADS1115_AIN_COUNT
};

/**
 * Zephyr gain for an ADS1115 full-scale range: 6144, 4096, 2048, 1024, 512 or 256 mV.
 * @return 0 with *gain set, or -EINVAL for any other range.
 */
int roci_ads1115_fsr_gain(uint16_t fsr_mV, enum adc_gain *gain);

/** @return microvolts at the pin for a raw count at full-scale range fsr_mV. */
int32_t bac_ads1115_raw_to_uV(int16_t raw, uint16_t fsr_mV);

/** @return mV above a divider of total full_ohm with out_ohm across the pin, raw at fsr_mV. */
int32_t roci_ads1115_divider_mV(int16_t raw, uint16_t fsr_mV, uint32_t full_ohm, uint32_t out_ohm);

#ifdef CONFIG_BAC_SENSOR_ADS1115

/**
 * Select the BAT_VSNS input once at boot.
 * @return 0, -ENODEV if the device is not ready, or the adc_channel_setup() error.
 */
int bac_ads1115_init(void);

/**
 * One single-ended conversion; the pin select and the conversion hold one mutex.
 * @return 0, -EINVAL (NULL, pin past AIN3, bad range), -ENODEV, -EBUSY or the driver error.
 */
int bac_ads1115_read_raw(enum bac_ads1115_channel ch, uint16_t fsr_mV, int16_t *out_raw);

/** Battery voltage in mV from BAT_VSNS. @return as bac_ads1115_read_raw(). */
int bac_ads1115_read_battery_mV(int32_t *out_mV);

/** Load-switch SNS in µV from LSW_VSNS, *saturated at positive full scale. @return as read_raw. */
int roci_ads1115_read_lsw_uV(int32_t *out_uV, bool *saturated);

#else /* !CONFIG_BAC_SENSOR_ADS1115 */

static inline int bac_ads1115_init(void)
{
	return 0;
}

static inline int bac_ads1115_read_raw(enum bac_ads1115_channel ch, uint16_t fsr_mV,
				       int16_t *out_raw)
{
	(void)ch;
	(void)fsr_mV;
	(void)out_raw;
	return -ENODEV;
}

static inline int bac_ads1115_read_battery_mV(int32_t *out_mV)
{
	(void)out_mV;
	return -ENODEV;
}

static inline int roci_ads1115_read_lsw_uV(int32_t *out_uV, bool *saturated)
{
	(void)out_uV;
	(void)saturated;
	return -ENODEV;
}

#endif /* CONFIG_BAC_SENSOR_ADS1115 */

#endif /* BAC_SENSORS_ADS1115_H */
