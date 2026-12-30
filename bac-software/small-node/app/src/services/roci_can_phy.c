/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_can_phy.h"

#include <errno.h>

#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/init.h>
#include <zephyr/sys/util.h>

/* STB active is standby; SHDN is the inactive state of enable-gpios (active low). */
static const struct {
	struct gpio_dt_spec spec;
	gpio_flags_t state;
} quiet[] = {
	{GPIO_DT_SPEC_GET(DT_NODELABEL(can1_phy), standby_gpios), GPIO_OUTPUT_ACTIVE},
	{GPIO_DT_SPEC_GET(DT_NODELABEL(can1_phy), enable_gpios), GPIO_OUTPUT_INACTIVE},
	{GPIO_DT_SPEC_GET(DT_NODELABEL(can2_phy), standby_gpios), GPIO_OUTPUT_ACTIVE},
	{GPIO_DT_SPEC_GET(DT_NODELABEL(can2_phy), enable_gpios), GPIO_OUTPUT_INACTIVE},
};

int roci_can_phy_quiet(void)
{
	int ret = 0;

	for (size_t i = 0; i < ARRAY_SIZE(quiet); i++) {
		const int r = gpio_is_ready_dt(&quiet[i].spec)
				      ? gpio_pin_configure_dt(&quiet[i].spec, quiet[i].state)
				      : -ENODEV;

		if (r != 0) {
			ret = r;
		}
	}
	return ret;
}

/* Last in PRE_KERNEL_1, after the GPIO ports; can_transceiver_gpio only runs at POST_KERNEL. */
SYS_INIT(roci_can_phy_quiet, PRE_KERNEL_1, 99);
