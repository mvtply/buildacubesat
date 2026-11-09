/* SPDX-License-Identifier: Apache-2.0 */

#include "ads1115.h"

#include <errno.h>
#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/adc.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/__assert.h>
#include <zephyr/sys/util.h>

LOG_MODULE_REGISTER(ads1115, CONFIG_LOG_DEFAULT_LEVEL);

/* cppcheck-suppress syntaxError ; DT_NODELABEL is a Zephyr build-time macro
 * (resolved by the devicetree generator), opaque to cppcheck. The Zephyr
 * compile path validates this reference during build. */
#if !DT_NODE_EXISTS(DT_NODELABEL(ads1115))
#error "CONFIG_BAC_SENSOR_ADS1115 requires an `ads1115` node label in the board devicetree"
#endif

#define EPS_ADC_INPUTS DT_PATH(zephyr_user)
#define BAT_AIN        DT_PROP(EPS_ADC_INPUTS, bat_vsns_ain)
#define BAT_FSR_MV     DT_PROP(EPS_ADC_INPUTS, bat_vsns_fsr_mv)
#define BAT_FULL_OHM   DT_PROP_BY_IDX(EPS_ADC_INPUTS, bat_vsns_divider_ohms, 0)
#define BAT_OUT_OHM    DT_PROP_BY_IDX(EPS_ADC_INPUTS, bat_vsns_divider_ohms, 1)
#define LSW_AIN        DT_PROP(EPS_ADC_INPUTS, lsw_vsns_ain)
#define LSW_FSR_MV     DT_PROP(EPS_ADC_INPUTS, lsw_vsns_fsr_mv)

#define FSR_SUPPORTED(mv)                                                                          \
	((mv) == 6144 || (mv) == 4096 || (mv) == 2048 || (mv) == 1024 || (mv) == 512 || (mv) == 256)

BUILD_ASSERT(BAT_AIN < BAC_ADS1115_AIN_COUNT && LSW_AIN < BAC_ADS1115_AIN_COUNT &&
		     BAT_AIN != LSW_AIN,
	     "zephyr,user: bat-vsns-ain and lsw-vsns-ain must be two different pins, 0 to 3");
BUILD_ASSERT(FSR_SUPPORTED(BAT_FSR_MV) && FSR_SUPPORTED(LSW_FSR_MV),
	     "zephyr,user: unsupported ADS1115 full-scale range");
BUILD_ASSERT(BAT_FULL_OHM > BAT_OUT_OHM && BAT_OUT_OHM > 0,
	     "zephyr,user: bat-vsns-divider-ohms is <total bottom>");

static const struct device *const ads1115_dev = DEVICE_DT_GET(DT_NODELABEL(ads1115));

/*
 * Zephyr's ti,ads1x1x driver models the ADS111x as a single-channel ADC and
 * enforces three constraints this wrapper has to match exactly (see
 * zephyr/drivers/adc/adc_ads1x1x.c):
 *
 *   1. adc_channel_setup() rejects any channel_id other than 0.
 *   2. adc_read() rejects any sequence whose channels mask is not BIT(0).
 *   3. In single-ended mode the expected sequence resolution is the chip
 *      width minus the sign bit, so 15 on the 16-bit ADS1115.
 *
 * The AIN pin is therefore not a channel id: it is selected through
 * adc_channel_cfg::input_positive, which the driver Kconfig enables with
 * `select ADC_CONFIGURABLE_INPUTS`. That makes a single-ended read a
 * two-step stateful operation: point the internal multiplexer at the pin,
 * then convert.
 *
 * The driver rescales each conversion by `1 << (16 - chip_resolution)`, which
 * is a no-op on the ADS1115, so the value returned here is still the full
 * signed 16-bit register content.
 */
#define ADS1115_DRIVER_CHANNEL 0
#define ADS1115_SEQ_RESOLUTION 15

/* Counts per full-scale range (signed 16 bit). */
#define ADS1115_FULL_SCALE_COUNTS 32768

/*
 * Serialises the multiplexer-select and convert pair. Three threads read this
 * device (the HK responder, the HK publisher and the rail monitor), so without
 * the lock one of them could convert on a pin another thread had just
 * selected. The Zephyr ADC layer serialises the bus transaction but not our
 * two-call sequence.
 */
K_MUTEX_DEFINE(ads1115_lock);

/* How long a read waits for the lock before giving up with -EBUSY. */
#define ADS1115_LOCK_TIMEOUT_MS 50

int roci_ads1115_fsr_gain(uint16_t fsr_mV, enum adc_gain *gain)
{
	switch (fsr_mV) {
	case 6144:
		*gain = ADC_GAIN_1_3;
		return 0;
	case 4096:
		*gain = ADC_GAIN_1_2;
		return 0;
	case 2048:
		*gain = ADC_GAIN_1;
		return 0;
	case 1024:
		*gain = ADC_GAIN_2;
		return 0;
	case 512:
		*gain = ADC_GAIN_4;
		return 0;
	case 256:
		*gain = ADC_GAIN_8;
		return 0;
	default:
		return -EINVAL;
	}
}

/* Point the internal multiplexer at one single-ended input. Callers hold ads1115_lock. */
static int ads1115_select(enum bac_ads1115_channel ch, enum adc_gain gain)
{
	const struct adc_channel_cfg cfg = {
		.gain = gain,
		.reference = ADC_REF_INTERNAL,
		.acquisition_time = ADC_ACQ_TIME_DEFAULT,
		.channel_id = ADS1115_DRIVER_CHANNEL,
		.differential = 0,
		.input_positive = (uint8_t)ch,
	};

	return adc_channel_setup(ads1115_dev, &cfg);
}

int bac_ads1115_init(void)
{
	enum adc_gain gain = ADC_GAIN_1;
	int ret;

	if (!device_is_ready(ads1115_dev)) {
		LOG_ERR("ADS1115 device not ready");
		return -ENODEV;
	}

	(void)roci_ads1115_fsr_gain(BAT_FSR_MV, &gain);
	k_mutex_lock(&ads1115_lock, K_FOREVER);
	ret = ads1115_select((enum bac_ads1115_channel)BAT_AIN, gain);
	k_mutex_unlock(&ads1115_lock);
	if (ret != 0) {
		LOG_ERR("ADS1115 channel setup failed: %d", ret);
		return ret;
	}

	LOG_INF("ADS1115 ready: BAT_VSNS AIN%d ±%d mV, LSW_VSNS AIN%d ±%d mV", BAT_AIN, BAT_FSR_MV,
		LSW_AIN, LSW_FSR_MV);
	return 0;
}

int bac_ads1115_read_raw(enum bac_ads1115_channel ch, uint16_t fsr_mV, int16_t *out_raw)
{
	enum adc_gain gain = ADC_GAIN_1;
	int16_t sample = 0;
	int ret;

	if (out_raw == NULL || ch >= BAC_ADS1115_AIN_COUNT ||
	    roci_ads1115_fsr_gain(fsr_mV, &gain) != 0) {
		return -EINVAL;
	}
	if (!device_is_ready(ads1115_dev)) {
		return -ENODEV;
	}

	struct adc_sequence seq = {
		.channels = BIT(ADS1115_DRIVER_CHANNEL),
		.buffer = &sample,
		.buffer_size = sizeof(sample),
		.resolution = ADS1115_SEQ_RESOLUTION,
	};

	if (k_mutex_lock(&ads1115_lock, K_MSEC(ADS1115_LOCK_TIMEOUT_MS)) != 0) {
		LOG_WRN("ADS1115 busy, AIN%u read skipped", (unsigned)ch);
		return -EBUSY;
	}
	ret = ads1115_select(ch, gain);
	if (ret == 0) {
		ret = adc_read(ads1115_dev, &seq);
	}
	k_mutex_unlock(&ads1115_lock);

	if (ret != 0) {
		LOG_WRN("ADS1115 read AIN%u failed: %d", (unsigned)ch, ret);
		return ret;
	}

	*out_raw = sample;
	return 0;
}

int32_t bac_ads1115_raw_to_uV(int16_t raw, uint16_t fsr_mV)
{
	return (int32_t)(((int64_t)raw * fsr_mV * 1000) / ADS1115_FULL_SCALE_COUNTS);
}

int32_t roci_ads1115_divider_mV(int16_t raw, uint16_t fsr_mV, uint32_t full_ohm, uint32_t out_ohm)
{
	__ASSERT_NO_MSG(out_ohm > 0U);
	return (int32_t)(((int64_t)raw * fsr_mV * full_ohm) /
			 ((int64_t)ADS1115_FULL_SCALE_COUNTS * out_ohm));
}

int bac_ads1115_read_battery_mV(int32_t *out_mV)
{
	int16_t raw = 0;
	int ret;

	if (out_mV == NULL) {
		return -EINVAL;
	}
	ret = bac_ads1115_read_raw((enum bac_ads1115_channel)BAT_AIN, BAT_FSR_MV, &raw);
	if (ret == 0) {
		*out_mV = roci_ads1115_divider_mV(raw, BAT_FSR_MV, BAT_FULL_OHM, BAT_OUT_OHM);
	}
	return ret;
}

int roci_ads1115_read_lsw_uV(int32_t *out_uV, bool *saturated)
{
	int16_t raw = 0;
	int ret;

	if (out_uV == NULL || saturated == NULL) {
		return -EINVAL;
	}
	ret = bac_ads1115_read_raw((enum bac_ads1115_channel)LSW_AIN, LSW_FSR_MV, &raw);
	if (ret == 0) {
		*out_uV = bac_ads1115_raw_to_uV(raw, LSW_FSR_MV);
		*saturated = raw == INT16_MAX;
	}
	return ret;
}
