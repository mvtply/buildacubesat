/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>

#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/gpio/gpio_emul.h>
#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include <bac/msg_defs.h>

#include "services/inhibit.h"

static const struct gpio_dt_spec rf_en = GPIO_DT_SPEC_GET(DT_NODELABEL(rf_en), gpios);
static const struct gpio_dt_spec hdrm_en = GPIO_DT_SPEC_GET(DT_NODELABEL(hdrm_en), gpios);

static int level(const struct gpio_dt_spec *spec)
{
	return gpio_emul_output_get(spec->port, spec->pin);
}

ZTEST(inhibit, test_rf_en_then_hdrm_en_timeline)
{
	zassert_equal(level(&rf_en), 0);
	zassert_equal(level(&hdrm_en), 0);

	bac_inhibit_start();
	zassert_true(bac_rf_inhibit_left_s() > 0U);
	zassert_equal(bac_inhibit_state(), 0U);
	zassert_equal(bac_rf_en_set(true), -EACCES);
	zassert_equal(level(&rf_en), 0);

	zassert_equal(bac_rf_en_set(false), 0, "a force before the deadline is accepted");
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_FORCED_LOW);

	k_sleep(K_MSEC(CONFIG_BAC_RF_INHIBIT_S * MSEC_PER_SEC + 200));
	zassert_equal(bac_rf_inhibit_left_s(), 0U);
	zassert_equal(level(&rf_en), 0, "the force holds the line low past the deadline");
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_FORCED_LOW);

	zassert_equal(bac_rf_en_set(true), 0);
	zassert_equal(level(&rf_en), 1, "lifting the force after the deadline releases the line");
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_EN);

	zassert_equal(bac_rf_en_set(false), 0);
	zassert_equal(level(&rf_en), 0);
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_FORCED_LOW);

	k_sleep(K_MSEC(300));
	zassert_equal(level(&rf_en), 0);

	zassert_equal(bac_rf_en_set(true), 0);
	zassert_equal(level(&rf_en), 1);
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_EN);
	zassert_equal(level(&hdrm_en), 0);

	zassert_true(roci_hdrm_inhibit_left_s() > 0U, "HDRM_EN has its own, longer delay");
	zassert_equal(roci_hdrm_en_set(true), -EACCES);
	zassert_equal(level(&hdrm_en), 0);

	k_sleep(K_MSEC((CONFIG_ROCI_HDRM_INHIBIT_S - CONFIG_BAC_RF_INHIBIT_S) * MSEC_PER_SEC));
	zassert_equal(roci_hdrm_inhibit_left_s(), 0U);
	zassert_equal(level(&hdrm_en), 1);
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_EN | BAC_INHIBIT_ST_HDRM_EN);

	zassert_equal(roci_hdrm_en_set(false), 0);
	zassert_equal(level(&hdrm_en), 0);
	zassert_equal(level(&rf_en), 1, "forcing HDRM_EN low leaves RF_EN alone");
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_EN | BAC_INHIBIT_ST_HDRM_FORCED_LOW);

	zassert_equal(roci_hdrm_en_set(true), 0);
	zassert_equal(level(&hdrm_en), 1);
	zassert_equal(bac_inhibit_state(), BAC_INHIBIT_ST_RF_EN | BAC_INHIBIT_ST_HDRM_EN);
}

ZTEST_SUITE(inhibit, NULL, NULL, NULL, NULL, NULL);
