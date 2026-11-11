/* SPDX-License-Identifier: Apache-2.0 */

#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/shell/shell.h>
#include <zephyr/shell/shell_dummy.h>
#include <zephyr/ztest.h>

#include "services/watchdog.h"

static const struct gpio_dt_spec wdi = GPIO_DT_SPEC_GET(DT_NODELABEL(wdi_ext), gpios);

static uint32_t pulses_after_start;

static void *watchdog_setup(void)
{
	pulses_after_start = roci_watchdog_pulses();
	return NULL;
}

ZTEST_SUITE(roci_watchdog, NULL, watchdog_setup, NULL, NULL, NULL);

ZTEST(roci_watchdog, test_boot_sends_the_first_pulse)
{
	zassert_equal(pulses_after_start, 1U, "one rising edge before the application starts");
	zassert_equal(gpio_emul_output_get(wdi.port, wdi.pin), 0, "WDI_EXT rests low");
}

ZTEST(roci_watchdog, test_service_pulses_every_2500_ms)
{
	const uint32_t before = roci_watchdog_pulses();

	k_sleep(K_MSEC(2500));
	roci_watchdog_service();
	zassert_equal(roci_watchdog_pulses(), before + 1U);

	roci_watchdog_service();
	k_sleep(K_MSEC(2000));
	roci_watchdog_service();
	zassert_equal(roci_watchdog_pulses(), before + 1U, "no edge before 2.5 s");

	k_sleep(K_MSEC(600));
	roci_watchdog_service();
	zassert_equal(roci_watchdog_pulses(), before + 2U);
	zassert_equal(gpio_emul_output_get(wdi.port, wdi.pin), 0, "WDI_EXT rests low");
}

ZTEST(roci_watchdog, test_window_wait_keeps_out_of_the_lower_window)
{
	zassert_equal(roci_watchdog_window_wait_ms(0U), 500U);
	zassert_equal(roci_watchdog_window_wait_ms(100U), 400U);
	zassert_equal(roci_watchdog_window_wait_ms(499U), 1U);
	zassert_equal(roci_watchdog_window_wait_ms(500U), 0U);
	zassert_equal(roci_watchdog_window_wait_ms(2500U), 0U);
}

static void *park_setup(void)
{
	const struct shell *sh = shell_backend_dummy_get_ptr();

	WAIT_FOR(shell_ready(sh), 20000, k_msleep(1));
	return NULL;
}

ZTEST_SUITE(roci_watchdog_park, NULL, park_setup, NULL, NULL, NULL);

ZTEST(roci_watchdog_park, test_wdt_park_stops_the_pulses)
{
	const struct shell *sh = shell_backend_dummy_get_ptr();
	const uint32_t before = roci_watchdog_pulses();

	zassert_ok(shell_execute_cmd(sh, "wdt_park"));

	k_sleep(K_MSEC(3000));
	roci_watchdog_service();
	zassert_equal(roci_watchdog_pulses(), before, "a parked health loop sends no edge");
}

/* Runs after roci_watchdog_park: the health loop sends no edge, roci_watchdog_before_reset does. */
ZTEST_SUITE(roci_watchdog_reset, NULL, NULL, NULL, NULL, NULL);

ZTEST(roci_watchdog_reset, test_before_reset_pulses_once_and_holds)
{
	const uint32_t before = roci_watchdog_pulses();
	const int64_t start = k_uptime_get();

	roci_watchdog_before_reset();
	zassert_equal(roci_watchdog_pulses(), before + 1U, "one edge right before the reset");
	zassert_true(k_uptime_get() - start >= 500, "0.5 s between that edge and the reset");
	zassert_equal(gpio_emul_output_get(wdi.port, wdi.pin), 0, "WDI_EXT rests low");

	k_sleep(K_MSEC(3000));
	roci_watchdog_service();
	zassert_equal(roci_watchdog_pulses(), before + 1U, "no health-loop edge after it");
}
