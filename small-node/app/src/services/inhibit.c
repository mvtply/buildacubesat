/* SPDX-License-Identifier: Apache-2.0 */

#include "inhibit.h"

#include <errno.h>
#include <stdbool.h>
#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include <bac/msg_defs.h>

LOG_MODULE_REGISTER(inhibit, CONFIG_LOG_DEFAULT_LEVEL);

struct inhibit_line {
	const struct gpio_dt_spec spec;
	const int32_t inhibit_s;
	const uint8_t high_bit;
	const uint8_t forced_bit;
	const char *const name;
	bool forced_low;
	bool high;
};

static struct inhibit_line rf = {
	.spec = GPIO_DT_SPEC_GET(DT_NODELABEL(rf_en), gpios),
	.inhibit_s = CONFIG_BAC_RF_INHIBIT_S,
	.high_bit = BAC_INHIBIT_ST_RF_EN,
	.forced_bit = BAC_INHIBIT_ST_RF_FORCED_LOW,
	.name = "RF_EN",
};

static struct inhibit_line hdrm = {
	.spec = GPIO_DT_SPEC_GET(DT_NODELABEL(hdrm_en), gpios),
	.inhibit_s = CONFIG_ROCI_HDRM_INHIBIT_S,
	.high_bit = BAC_INHIBIT_ST_HDRM_EN,
	.forced_bit = BAC_INHIBIT_ST_HDRM_FORCED_LOW,
	.name = "HDRM_EN",
};

static K_MUTEX_DEFINE(lock);

static void release_handler(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(rf_work, release_handler);
static K_WORK_DELAYABLE_DEFINE(hdrm_work, release_handler);

static int lines_low(void)
{
	const int ret_rf = gpio_pin_configure_dt(&rf.spec, GPIO_OUTPUT_INACTIVE);
	const int ret_hdrm = gpio_pin_configure_dt(&hdrm.spec, GPIO_OUTPUT_INACTIVE);

	return (ret_rf != 0) ? ret_rf : ret_hdrm;
}

/* after the GPIO ports: PRE_KERNEL_1 on the STM32, POST_KERNEL 40 on native_sim */
SYS_INIT(lines_low, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEVICE);

static uint32_t left_s(const struct inhibit_line *line)
{
	const int64_t up_s = k_uptime_get() / MSEC_PER_SEC;

	return (up_s >= line->inhibit_s) ? 0U : (uint32_t)(line->inhibit_s - up_s);
}

/* lock held */
static void apply(struct inhibit_line *line)
{
	const bool high = !line->forced_low && (left_s(line) == 0U);

	if (high == line->high) {
		return;
	}

	const int ret = gpio_pin_set_dt(&line->spec, high ? 1 : 0);

	if (ret != 0) {
		LOG_ERR("%s set %s failed: %d", line->name, high ? "high" : "low", ret);
		return;
	}
	line->high = high;
	LOG_INF("%s %s", line->name, high ? "high" : "low");
}

static void release_handler(struct k_work *work)
{
	ARG_UNUSED(work);

	(void)k_mutex_lock(&lock, K_FOREVER);
	apply(&rf);
	apply(&hdrm);
	(void)k_mutex_unlock(&lock);
}

static void schedule(struct k_work_delayable *work, const struct inhibit_line *line)
{
	const int64_t left_ms = (int64_t)line->inhibit_s * MSEC_PER_SEC - k_uptime_get();

	LOG_INF("%s low until %d s of uptime", line->name, line->inhibit_s);
	(void)k_work_schedule(work, K_MSEC(left_ms > 0 ? left_ms : 0));
}

void bac_inhibit_start(void)
{
	if (IS_ENABLED(CONFIG_BAC_BENCH_IMAGE)) {
		LOG_WRN("bench image: RF_EN inhibit %d s, HDRM_EN inhibit %d s",
			CONFIG_BAC_RF_INHIBIT_S, CONFIG_ROCI_HDRM_INHIBIT_S);
	}
	schedule(&rf_work, &rf);
	schedule(&hdrm_work, &hdrm);
}

static int line_set(struct inhibit_line *line, bool enable)
{
	int ret = 0;

	(void)k_mutex_lock(&lock, K_FOREVER);
	if (!enable) {
		line->forced_low = true;
		LOG_INF("%s forced low by command", line->name);
	} else if (left_s(line) > 0U) {
		ret = -EACCES;
		LOG_INF("%s lift refused, %u s of inhibit left", line->name, left_s(line));
	} else {
		line->forced_low = false;
		LOG_INF("%s force lifted", line->name);
	}
	apply(line);
	(void)k_mutex_unlock(&lock);
	return ret;
}

int bac_rf_en_set(bool enable)
{
	return line_set(&rf, enable);
}

int roci_hdrm_en_set(bool enable)
{
	return line_set(&hdrm, enable);
}

static uint8_t line_bits(const struct inhibit_line *line)
{
	return (uint8_t)((line->high ? line->high_bit : 0U) |
			 (line->forced_low ? line->forced_bit : 0U));
}

uint8_t bac_inhibit_state(void)
{
	(void)k_mutex_lock(&lock, K_FOREVER);
	const uint8_t state = (uint8_t)(line_bits(&rf) | line_bits(&hdrm));
	(void)k_mutex_unlock(&lock);
	return state;
}

uint32_t bac_rf_inhibit_left_s(void)
{
	return left_s(&rf);
}

uint32_t roci_hdrm_inhibit_left_s(void)
{
	return left_s(&hdrm);
}
