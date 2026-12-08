/* SPDX-License-Identifier: Apache-2.0 */

#include "ina219.h"

#include <errno.h>
#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(ina219, CONFIG_LOG_DEFAULT_LEVEL);

/* cppcheck-suppress syntaxError ; DT_NODELABEL is a Zephyr build-time macro
 * (resolved by the devicetree generator), opaque to cppcheck. The Zephyr
 * compile path validates these references during build. */
#if !DT_NODE_EXISTS(DT_NODELABEL(ina219_3v3)) || !DT_NODE_EXISTS(DT_NODELABEL(ina219_chg)) ||      \
	!DT_NODE_EXISTS(DT_NODELABEL(ina219_5v))
#error "CONFIG_BAC_SENSOR_INA219 requires ina219_3v3, ina219_chg and ina219_5v node labels in the board devicetree"
#endif

static const struct device *const rail_dev[BAC_INA219_RAIL_COUNT] = {
	[BAC_INA219_RAIL_3V3] = DEVICE_DT_GET(DT_NODELABEL(ina219_3v3)),
	[BAC_INA219_RAIL_CHG] = DEVICE_DT_GET(DT_NODELABEL(ina219_chg)),
	[BAC_INA219_RAIL_5V] = DEVICE_DT_GET(DT_NODELABEL(ina219_5v)),
};

/* the current register spans 32767 LSB of lsb-microamp x 10 uA */
#define RANGE_COVERED(node)                                                                        \
	((32767LL * DT_PROP(node, lsb_microamp)) / 100 >= BAC_INA219_RANGE_MA(node))

BUILD_ASSERT(RANGE_COVERED(DT_NODELABEL(ina219_3v3)),
	     "ina219_3v3: lsb-microamp too small for its pg range");
BUILD_ASSERT(RANGE_COVERED(DT_NODELABEL(ina219_chg)),
	     "ina219_chg: lsb-microamp too small for its pg range");
BUILD_ASSERT(RANGE_COVERED(DT_NODELABEL(ina219_5v)),
	     "ina219_5v: lsb-microamp too small for its pg range");

struct rail_range {
	const char *name;
	uint16_t shunt_mohm;
	uint16_t lsb_ua;
	int32_t range_ma;
};

#define RAIL_RANGE(label, text)                                                                    \
	{                                                                                          \
		.name = (text),                                                                    \
		.shunt_mohm = DT_PROP(DT_NODELABEL(label), shunt_milliohm),                        \
		.lsb_ua = 10 * DT_PROP(DT_NODELABEL(label), lsb_microamp),                         \
		.range_ma = BAC_INA219_RANGE_MA(DT_NODELABEL(label)),                              \
	}

static const struct rail_range rail_range[BAC_INA219_RAIL_COUNT] = {
	[BAC_INA219_RAIL_3V3] = RAIL_RANGE(ina219_3v3, "3V3"),
	[BAC_INA219_RAIL_CHG] = RAIL_RANGE(ina219_chg, "CHG"),
	[BAC_INA219_RAIL_5V] = RAIL_RANGE(ina219_5v, "5V"),
};

/* The driver polls CNVR after triggering a conversion, and a POWER read clears CNVR. */
K_MUTEX_DEFINE(ina219_3v3_lock);
K_MUTEX_DEFINE(ina219_chg_lock);
K_MUTEX_DEFINE(ina219_5v_lock);

static struct k_mutex *const rail_lock[BAC_INA219_RAIL_COUNT] = {
	[BAC_INA219_RAIL_3V3] = &ina219_3v3_lock,
	[BAC_INA219_RAIL_CHG] = &ina219_chg_lock,
	[BAC_INA219_RAIL_5V] = &ina219_5v_lock,
};

/* How long a read waits for the lock before giving up with -EBUSY. */
#define INA219_LOCK_TIMEOUT_MS 50

void bac_ina219_log_ranges(void)
{
	for (size_t i = 0; i < ARRAY_SIZE(rail_range); i++) {
		LOG_INF("INA219 %s: shunt %u mOhm, range %d mA, LSB %u uA", rail_range[i].name,
			(unsigned int)rail_range[i].shunt_mohm, (int)rail_range[i].range_ma,
			(unsigned int)rail_range[i].lsb_ua);
	}
}

static int fetch_rail(const struct device *dev, enum bac_ina219_rail rail,
		      struct sensor_value *v_bus, struct sensor_value *v_cur,
		      struct sensor_value *v_pwr)
{
	int ret = sensor_sample_fetch(dev);

	if (ret != 0) {
		LOG_WRN("rail %d: sensor_sample_fetch failed: %d", rail, ret);
		return ret;
	}

	ret = sensor_channel_get(dev, SENSOR_CHAN_VOLTAGE, v_bus);
	if (ret != 0) {
		LOG_WRN("rail %d: voltage channel_get failed: %d", rail, ret);
		return ret;
	}
	ret = sensor_channel_get(dev, SENSOR_CHAN_CURRENT, v_cur);
	if (ret != 0) {
		LOG_WRN("rail %d: current channel_get failed: %d", rail, ret);
		return ret;
	}
	ret = sensor_channel_get(dev, SENSOR_CHAN_POWER, v_pwr);
	if (ret != 0) {
		LOG_WRN("rail %d: power channel_get failed: %d", rail, ret);
	}
	return ret;
}

int bac_ina219_read(enum bac_ina219_rail rail, struct bac_ina219_reading *out)
{
	struct sensor_value v_bus, v_cur, v_pwr;
	int64_t mv, ma, mw;
	const struct device *dev;
	int ret;

	if (out == NULL) {
		return -EINVAL;
	}
	if (rail >= BAC_INA219_RAIL_COUNT) {
		return -EINVAL;
	}

	dev = rail_dev[rail];
	if (!device_is_ready(dev)) {
		return -ENODEV;
	}

	if (k_mutex_lock(rail_lock[rail], K_MSEC(INA219_LOCK_TIMEOUT_MS)) != 0) {
		LOG_WRN("rail %d: busy, read skipped", rail);
		return -EBUSY;
	}
	ret = fetch_rail(dev, rail, &v_bus, &v_cur, &v_pwr);
	k_mutex_unlock(rail_lock[rail]);
	if (ret != 0) {
		return ret;
	}

	mv = sensor_value_to_milli(&v_bus);
	ma = sensor_value_to_milli(&v_cur);
	mw = sensor_value_to_milli(&v_pwr);

	out->status_bits = 0;
	if (mv > UINT16_MAX) {
		out->status_bits |= BAC_INA219_OOR_VBUS_HI;
	}
	if (ma > INT16_MAX) {
		out->status_bits |= BAC_INA219_OOR_IBUS_HI;
	} else if (ma < INT16_MIN) {
		out->status_bits |= BAC_INA219_OOR_IBUS_LO;
	}
	if (mw > UINT16_MAX) {
		out->status_bits |= BAC_INA219_OOR_PWR_HI;
	}
	if (out->status_bits != 0) {
		LOG_WRN("rail %d: out-of-range mv=%lld ma=%lld mw=%lld flags=0x%02x", rail,
			(long long)mv, (long long)ma, (long long)mw, out->status_bits);
	}

	out->bus_mV = (uint16_t)(mv < 0 ? 0 : (mv > UINT16_MAX ? UINT16_MAX : mv));
	out->current_mA = (int16_t)(ma < INT16_MIN ? INT16_MIN : (ma > INT16_MAX ? INT16_MAX : ma));
	out->power_mW = (uint16_t)(mw < 0 ? 0 : (mw > UINT16_MAX ? UINT16_MAX : mw));

	return 0;
}
