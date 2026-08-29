/* SPDX-License-Identifier: Apache-2.0 */

#include "ads1115.h"

#include <errno.h>
#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/adc.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/util.h>

LOG_MODULE_REGISTER(ads1115, CONFIG_LOG_DEFAULT_LEVEL);

/* cppcheck-suppress syntaxError ; DT_NODELABEL is a Zephyr build-time macro
 * (resolved by the devicetree generator), opaque to cppcheck. The Zephyr
 * compile path validates this reference during build. */
#if !DT_NODE_EXISTS(DT_NODELABEL(ads1115))
#error "CONFIG_BAC_SENSOR_ADS1115 requires an `ads1115` node label in the board devicetree"
#endif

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
 * signed 16-bit register content and the 62.5 uV LSB maths below is unchanged.
 */
#define ADS1115_DRIVER_CHANNEL 0
#define ADS1115_SEQ_RESOLUTION 15

/*
 * Serialises the multiplexer-select and convert pair. Three threads read this
 * device (the HK responder, the HK publisher and the rail monitor), so without
 * the lock one of them could convert on a pin another thread had just
 * selected. The Zephyr ADC layer serialises the bus transaction but not our
 * two-call sequence.
 *
 * The wait is bounded rather than K_FOREVER: the holder keeps the lock across
 * the conversion, which is a driver-side sleep plus an OS-bit poll with no
 * timeout of its own, about 8 ms at the default 128 SPS and longer if the part
 * is misbehaving on the bus. The rail monitor runs every 200 ms and must stay
 * responsive, so a caller that cannot get the lock in time gives up and the
 * field goes stale for one cycle instead of stalling the thread.
 */
#define ADS1115_LOCK_TIMEOUT_MS 50

K_MUTEX_DEFINE(ads1115_lock);

/* Point the internal multiplexer at one single-ended input. Callers hold
 * ads1115_lock. */
static int ads1115_select(enum bac_ads1115_channel ch)
{
	const struct adc_channel_cfg cfg = {
		.gain = ADC_GAIN_1,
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
	int ret;

	if (!device_is_ready(ads1115_dev)) {
		LOG_ERR("ADS1115 device not ready");
		return -ENODEV;
	}

	/* Select the battery input once so a mismatch with the driver contract
	 * surfaces at boot rather than at the first housekeeping cycle. Every
	 * read selects its own pin, so this is a probe and not a latch. Under
	 * the lock like any other access: init runs before the services start,
	 * but holding to one rule is cheaper than documenting an exception. */
	k_mutex_lock(&ads1115_lock, K_FOREVER);
	ret = ads1115_select((enum bac_ads1115_channel)CONFIG_BAC_ADS1115_BAT_CHANNEL);
	k_mutex_unlock(&ads1115_lock);
	if (ret != 0) {
		LOG_ERR("ADS1115 channel setup failed: %d", ret);
		return ret;
	}

	LOG_INF("ADS1115 ready: AIN0-AIN3 single-ended, ±2.048 V FSR, LSB=62.5 µV");
	return 0;
}

int bac_ads1115_read_raw(enum bac_ads1115_channel ch, int16_t *out_raw)
{
	int16_t sample = 0;
	int ret;

	if (out_raw == NULL) {
		return -EINVAL;
	}
	if (ch >= BAC_ADS1115_AIN_COUNT) {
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
	ret = ads1115_select(ch);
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

int32_t bac_ads1115_raw_to_uV(int16_t raw)
{
	/* LSB = 62.5 µV. Keep integer math: 62.5 = 125/2. */
	return ((int32_t)raw * 125) / 2;
}

int32_t bac_ads1115_raw_to_battery_mV(int16_t raw)
{
	/* V_BAT_mV = raw * LSB_uV  * (R_TOP + R_BOT) / (R_BOT * 1000)
	 *          = raw * 62.5    * (90k  + 16k)    / (16k   * 1000)
	 *          = raw * (125/2) * 106k            / 16000k
	 *          = raw * 6625    / 16000
	 *
	 * The numerator constant 6625 collapses 62.5 * 106 to one multiply,
	 * preserving sub-mV resolution with a single integer division. Max
	 * product |raw| * 6625 = 32767 * 6625 = 2.17e8, well inside int32.
	 *
	 * TODO(#25 plan step 3): swap 6625/16000 for the v2r4 ratio
	 * (100k / 5k1 → 105.1k / 5.1k) once the new boards are in hand.
	 */
	return ((int32_t)raw * 6625) / 16000;
}

int bac_ads1115_read_battery_mV(int32_t *out_mV)
{
	int16_t raw;
	int ret;

	if (out_mV == NULL) {
		return -EINVAL;
	}

	ret = bac_ads1115_read_raw((enum bac_ads1115_channel)CONFIG_BAC_ADS1115_BAT_CHANNEL, &raw);
	if (ret != 0) {
		return ret;
	}

	*out_mV = bac_ads1115_raw_to_battery_mV(raw);
	return 0;
}
