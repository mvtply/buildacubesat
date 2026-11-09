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
	bac_watchdog_start();
	pulses_after_start = roci_watchdog_pulses();
	return NULL;
}

ZTEST_SUITE(roci_watchdog, NULL, watchdog_setup, NULL, NULL, NULL);

ZTEST(roci_watchdog, test_start_sends_the_first_pulse)
{
	zassert_equal(pulses_after_start, 1U, "one rising edge right at start");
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
