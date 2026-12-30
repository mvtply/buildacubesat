/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>

#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/ztest.h>

#include "services/roci_can_phy.h"

#define PIN(label, prop) GPIO_DT_SPEC_GET(DT_NODELABEL(label), prop)

static const struct gpio_dt_spec stb1 = PIN(can1_phy, standby_gpios);
static const struct gpio_dt_spec shdn1 = PIN(can1_phy, enable_gpios);
static const struct gpio_dt_spec stb2 = PIN(can2_phy, standby_gpios);
static const struct gpio_dt_spec shdn2 = PIN(can2_phy, enable_gpios);

static int phys(const struct gpio_dt_spec *spec)
{
	return gpio_emul_output_get(spec->port, spec->pin);
}

ZTEST_SUITE(roci_can_phy, NULL, NULL, NULL, NULL, NULL);

ZTEST(roci_can_phy, test_both_transceivers_quiet)
{
	zassert_ok(roci_can_phy_quiet());

	zassert_equal(phys(&stb1), 1, "CAN1 STB high: standby");
	zassert_equal(phys(&shdn1), 1, "CAN1 SHDN high: shutdown");
	zassert_equal(phys(&stb2), 1, "CAN2 STB high: standby");
	zassert_equal(phys(&shdn2), 1, "CAN2 SHDN high: shutdown");
}

ZTEST(roci_can_phy, test_quiet_again_keeps_the_pins)
{
	zassert_ok(roci_can_phy_quiet());
	zassert_ok(roci_can_phy_quiet(), "a second call, as the driver does at POST_KERNEL");
	zassert_equal(phys(&stb1), 1);
	zassert_equal(phys(&shdn2), 1);
}
