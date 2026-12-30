/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>
#include <stdint.h>

#include <zephyr/ztest.h>

#include "services/roci_bor.h"

ZTEST_SUITE(roci_bor, NULL, NULL, NULL, NULL, NULL);

/* BOR_LEV is FLASH_OPTCR bits 3:2 (RM0090); the other option bits must not matter. */
ZTEST(roci_bor, test_level_from_optcr)
{
	zassert_equal(roci_bor_level_from_optcr(0x0U << 2), 3U);
	zassert_equal(roci_bor_level_from_optcr(0x1U << 2), 2U);
	zassert_equal(roci_bor_level_from_optcr(0x2U << 2), 1U);
	zassert_equal(roci_bor_level_from_optcr(0x3U << 2), 0U, "11 is BOR off");

	zassert_equal(roci_bor_level_from_optcr(0x0FFFAAEDU), 0U, "the factory OPTCR has BOR off");
	zassert_equal(roci_bor_level_from_optcr(0x0FFFAAE1U), 3U, "level 3, other bits as shipped");
	zassert_equal(roci_bor_level_from_optcr(0xFFFFFFF3U), 3U);
}

ZTEST(roci_bor, test_check_against_the_expected_level)
{
	zassert_ok(roci_bor_check_level(CONFIG_ROCI_BOR_LEVEL));
	zassert_equal(roci_bor_check_level(0U), -EINVAL, "BOR off on a board that needs level 3");
	zassert_equal(roci_bor_check_level(2U), -EINVAL);
}

ZTEST(roci_bor, test_check_on_the_host_reads_no_option_bytes)
{
	zassert_equal(roci_bor_level(), 0U);
	zassert_equal(roci_bor_check(), -EINVAL);
}
