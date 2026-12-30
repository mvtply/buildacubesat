/* SPDX-License-Identifier: Apache-2.0 */

#include "watchdog.h"

#include <zephyr/kernel.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/init.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#if defined(CONFIG_BAC_BENCH_IMAGE) && defined(CONFIG_SHELL)
#include <zephyr/shell/shell.h>
#endif

LOG_MODULE_REGISTER(watchdog, CONFIG_LOG_DEFAULT_LEVEL);

/* cppcheck-suppress syntaxError ; DT_NODELABEL is a Zephyr build-time macro
 * (resolved by the devicetree generator), opaque to cppcheck. The Zephyr
 * compile path validates this reference during build. */
#if !DT_NODE_EXISTS(DT_NODELABEL(wdi_ext))
#error "CONFIG_BAC_WATCHDOG_EXT requires a `wdi_ext` node label in the board devicetree"
#endif

static const struct gpio_dt_spec wdi_ext = GPIO_DT_SPEC_GET(DT_NODELABEL(wdi_ext), gpios);

/* One rising edge per 2.5 s: TPS3813 window 0.49 s to 6.3 s worst case (DS p. 6, p. 12) */
#define WDI_PERIOD_MS 2500U
/* An edge at least this long after the last: TPS3813 lower boundary 0.49 s (DS p. 6) */
#define WDI_LOWER_MS  500U

/* k_uptime_get_32() of the last rising edge, pulses sent, and the bench-only stop. */
static atomic_t last_edge_ms;
static atomic_t pulses;
static atomic_t parked;

/* Low, high, low: only the rising edge counts. */
static void pulse(void)
{
	if (gpio_pin_set_dt(&wdi_ext, 1) != 0 || gpio_pin_set_dt(&wdi_ext, 0) != 0) {
		LOG_ERR("WDI_EXT pulse failed, U802 resets the MCU within 6.3 s");
		return;
	}
	atomic_set(&last_edge_ms, (atomic_val_t)k_uptime_get_32());
	atomic_inc(&pulses);
}

/* The first edge before the RTC bring-up (APPLICATION), whose LSE wait takes up to 3 s. */
static int watchdog_init(void)
{
	if (!gpio_is_ready_dt(&wdi_ext) ||
	    gpio_pin_configure_dt(&wdi_ext, GPIO_OUTPUT_INACTIVE) != 0) {
		LOG_ERR("WDI_EXT unusable; the external watchdog is not fed");
		return 0;
	}
	pulse();
	LOG_INF("WDI_EXT first pulse; the health loop pulses every %u ms", WDI_PERIOD_MS);
	return 0;
}

SYS_INIT(watchdog_init, POST_KERNEL, CONFIG_KERNEL_INIT_PRIORITY_DEVICE);

void roci_watchdog_service(void)
{
	if (atomic_get(&parked) != 0) {
		return;
	}
	if ((uint32_t)(k_uptime_get_32() - (uint32_t)atomic_get(&last_edge_ms)) >= WDI_PERIOD_MS) {
		pulse();
	}
}

uint32_t roci_watchdog_pulses(void)
{
	return (uint32_t)atomic_get(&pulses);
}

uint32_t roci_watchdog_window_wait_ms(uint32_t since_ms)
{
	return since_ms < WDI_LOWER_MS ? WDI_LOWER_MS - since_ms : 0U;
}

void roci_watchdog_before_reset(void)
{
	atomic_set(&parked, 1);
	k_msleep((int32_t)roci_watchdog_window_wait_ms(k_uptime_get_32() -
						       (uint32_t)atomic_get(&last_edge_ms)));
	pulse();
	k_msleep(WDI_LOWER_MS);
}

#if defined(CONFIG_BAC_BENCH_IMAGE)
void roci_watchdog_park(void)
{
	atomic_set(&parked, 1);
	LOG_WRN("WDI_EXT pulses stopped: with JP803 closed U802 resets the MCU in 6.3 to 11.6 s");
}

#if defined(CONFIG_SHELL)
static int cmd_wdt_park(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc);
	ARG_UNUSED(argv);

	roci_watchdog_park();
	shell_print(sh, "WDI_EXT pulses stopped");
	return 0;
}

SHELL_CMD_REGISTER(wdt_park, NULL, "Stop the WDI_EXT pulses (bench image)", cmd_wdt_park);
#endif /* CONFIG_SHELL */
#endif /* CONFIG_BAC_BENCH_IMAGE */
