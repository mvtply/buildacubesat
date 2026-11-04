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

static const struct gpio_dt_spec rf_en = GPIO_DT_SPEC_GET(DT_NODELABEL(rf_en), gpios);
static const struct gpio_dt_spec hdrm_en = GPIO_DT_SPEC_GET(DT_NODELABEL(hdrm_en), gpios);

static K_MUTEX_DEFINE(lock);
static bool forced_low;
static bool rf_high;

static void release_handler(struct k_work *work);
static K_WORK_DELAYABLE_DEFINE(release_work, release_handler);

static int lines_low(void)
{
	const int rf = gpio_pin_configure_dt(&rf_en, GPIO_OUTPUT_INACTIVE);
	const int hdrm = gpio_pin_configure_dt(&hdrm_en, GPIO_OUTPUT_INACTIVE);

	return (rf != 0) ? rf : hdrm;
}

/* after the GPIO ports: PRE_KERNEL_1 on the STM32, POST_KERNEL 40 on native_sim */
SYS_INIT(lines_low, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEVICE);

static uint32_t left_s(void)
{
	const int64_t up_s = k_uptime_get() / MSEC_PER_SEC;

	return (up_s >= CONFIG_BAC_RF_INHIBIT_S) ? 0U : (uint32_t)(CONFIG_BAC_RF_INHIBIT_S - up_s);
}

uint32_t bac_rf_inhibit_left_s(void)
{
	return left_s();
}

/* lock held */
static void apply(void)
{
	const bool high = !forced_low && (left_s() == 0U);

	if (high != rf_high) {
		(void)gpio_pin_set_dt(&rf_en, high ? 1 : 0);
		rf_high = high;
		LOG_INF("RF_EN %s", high ? "high" : "low");
	}
}

static void release_handler(struct k_work *work)
{
	ARG_UNUSED(work);

	(void)k_mutex_lock(&lock, K_FOREVER);
	apply();
	(void)k_mutex_unlock(&lock);
}

void bac_inhibit_start(void)
{
	const int64_t left_ms = (int64_t)CONFIG_BAC_RF_INHIBIT_S * MSEC_PER_SEC - k_uptime_get();

	if (IS_ENABLED(CONFIG_BAC_BENCH_IMAGE)) {
		LOG_WRN("bench image: RF_EN inhibit %d s", CONFIG_BAC_RF_INHIBIT_S);
	}
	LOG_INF("RF_EN low until %d s of uptime", CONFIG_BAC_RF_INHIBIT_S);
	(void)k_work_schedule(&release_work, K_MSEC(left_ms > 0 ? left_ms : 0));
}

int bac_rf_en_set(bool enable)
{
	int ret = 0;

	(void)k_mutex_lock(&lock, K_FOREVER);
	if (!enable) {
		forced_low = true;
	} else if (left_s() > 0U) {
		ret = -EACCES;
	} else {
		forced_low = false;
	}
	apply();
	(void)k_mutex_unlock(&lock);
	return ret;
}

uint8_t bac_inhibit_state(void)
{
	uint8_t state = 0U;

	(void)k_mutex_lock(&lock, K_FOREVER);
	if (rf_high) {
		state |= BAC_INHIBIT_ST_RF_EN;
	}
	if (forced_low) {
		state |= BAC_INHIBIT_ST_RF_FORCED_LOW;
	}
	(void)k_mutex_unlock(&lock);
	return state;
}
