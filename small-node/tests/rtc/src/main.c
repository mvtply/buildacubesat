/* SPDX-License-Identifier: Apache-2.0 */

#include <errno.h>
#include <stdint.h>

#include <zephyr/kernel.h>
#include <zephyr/ztest.h>

#include "services/roci_rtc.h"

ZTEST_SUITE(roci_rtc, NULL, NULL, NULL, NULL, NULL);

ZTEST(roci_rtc, test_plan_from_the_backup_domain)
{
	zassert_equal(roci_rtc_plan(false, false, ROCI_RTC_SRC_NONE, true), ROCI_RTC_FRESH,
		      "a backup domain after power loss, no source yet");
	zassert_equal(roci_rtc_plan(true, true, ROCI_RTC_SRC_NONE, false), ROCI_RTC_FRESH);

	zassert_equal(roci_rtc_plan(true, true, ROCI_RTC_SRC_LSE, false), ROCI_RTC_KEEP,
		      "a cell kept the RTC running on the crystal");
	zassert_equal(roci_rtc_plan(true, true, ROCI_RTC_SRC_LSE, true), ROCI_RTC_KEEP,
		      "the LSE runs on VBAT across a power loss");
	zassert_equal(roci_rtc_plan(true, false, ROCI_RTC_SRC_LSE, false), ROCI_RTC_KEEP,
		      "on the crystal, time not set yet: no need to wait for the LSE again");
	zassert_equal(roci_rtc_plan(true, true, ROCI_RTC_SRC_LSI, false), ROCI_RTC_KEEP,
		      "on the LSI with a valid time: the time is worth more than the crystal");

	zassert_equal(
		roci_rtc_plan(true, true, ROCI_RTC_SRC_LSI, true), ROCI_RTC_RESET_THEN_FRESH,
		"the LSI stopped with the power: its time is off by the outage, try the crystal");
	zassert_equal(roci_rtc_plan(true, false, ROCI_RTC_SRC_LSI, false),
		      ROCI_RTC_RESET_THEN_FRESH, "on the LSI with no time: try the crystal again");
	zassert_equal(roci_rtc_plan(false, true, ROCI_RTC_SRC_LSE, false),
		      ROCI_RTC_RESET_THEN_FRESH, "set up by other firmware");
	zassert_equal(roci_rtc_plan(false, false, ROCI_RTC_SRC_LSI, false),
		      ROCI_RTC_RESET_THEN_FRESH);
	zassert_equal(roci_rtc_plan(true, true, ROCI_RTC_SRC_HSE, false), ROCI_RTC_RESET_THEN_FRESH,
		      "a source this firmware never selects");
}

static int polls;
static int ready_at;

static bool fake_ready(void)
{
	polls++;
	return polls >= ready_at;
}

ZTEST(roci_rtc, test_wait_returns_once_ready)
{
	polls = 0;
	ready_at = 5;
	zassert_true(roci_rtc_wait(fake_ready, 3000));
	zassert_equal(polls, 5, "polled until ready, no further");
}

ZTEST(roci_rtc, test_wait_times_out)
{
	const int64_t start = k_uptime_get();

	polls = 0;
	ready_at = INT32_MAX;
	zassert_false(roci_rtc_wait(fake_ready, 50));
	zassert_equal(polls, 51, "one poll per millisecond and one at the deadline");
	zassert_true(k_uptime_get() - start >= 50, "the wait lasts the timeout");

	polls = 0;
	zassert_false(roci_rtc_wait(fake_ready, 0));
	zassert_equal(polls, 1, "a zero timeout still polls once");
}

static const struct {
	uint32_t epoch;
	uint32_t tr;
	uint32_t dr;
} vectors[] = {
	{946684800U, 0x000000U, 0x00C101U},  /* 2000-01-01 00:00:00, Saturday */
	{1709251199U, 0x235959U, 0x248229U}, /* 2024-02-29 23:59:59, leap day, Thursday */
	{1794139200U, 0x120000U, 0x26F108U}, /* 2026-11-08 12:00:00, Sunday is weekday 7 */
	{1794201154U, 0x051234U, 0x263109U}, /* 2026-11-09 05:12:34, Monday */
	{4102444799U, 0x235959U, 0x999231U}, /* 2099-12-31 23:59:59, last second it holds */
};

ZTEST(roci_rtc, test_epoch_to_registers)
{
	for (size_t i = 0; i < ARRAY_SIZE(vectors); i++) {
		uint32_t tr = 0U;
		uint32_t dr = 0U;

		zassert_ok(roci_rtc_epoch_to_regs(vectors[i].epoch, &tr, &dr), "%u",
			   vectors[i].epoch);
		zassert_equal(tr, vectors[i].tr, "TR for %u: 0x%06x", vectors[i].epoch, tr);
		zassert_equal(dr, vectors[i].dr, "DR for %u: 0x%06x", vectors[i].epoch, dr);
	}
}

ZTEST(roci_rtc, test_registers_to_epoch)
{
	for (size_t i = 0; i < ARRAY_SIZE(vectors); i++) {
		uint32_t epoch = 0U;

		zassert_ok(roci_rtc_regs_to_epoch(vectors[i].tr, vectors[i].dr, &epoch));
		zassert_equal(epoch, vectors[i].epoch);
	}
}

ZTEST(roci_rtc, test_years_outside_the_calendar)
{
	uint32_t tr = 0x5AU;
	uint32_t dr = 0x5AU;

	zassert_equal(roci_rtc_epoch_to_regs(946684799U, &tr, &dr), -ERANGE, "1999-12-31");
	zassert_equal(roci_rtc_epoch_to_regs(4102444800U, &tr, &dr), -ERANGE, "2100-01-01");
	zassert_equal(tr, 0x5AU, "a refused epoch must not write the output");
	zassert_equal(dr, 0x5AU);
}

ZTEST(roci_rtc, test_bad_register_fields)
{
	static const struct {
		uint32_t tr;
		uint32_t dr;
		const char *what;
	} bad[] = {
		{0x400000U, 0x263109U, "PM set in 24 h mode"},
		{0x00000AU, 0x263109U, "seconds digit above 9"},
		{0x000060U, 0x263109U, "60 seconds"},
		{0x006000U, 0x263109U, "60 minutes"},
		{0x240000U, 0x263109U, "hour 24"},
		{0x000000U, 0x262009U, "month 0"},
		{0x000000U, 0x263309U, "month 13"},
		{0x000000U, 0x263100U, "day 0"},
		{0x000000U, 0x263132U, "day 32"},
		{0x000000U, 0x2A3109U, "year digit above 9"},
	};
	uint32_t epoch = 0x5AU;

	for (size_t i = 0; i < ARRAY_SIZE(bad); i++) {
		zassert_equal(roci_rtc_regs_to_epoch(bad[i].tr, bad[i].dr, &epoch), -EINVAL, "%s",
			      bad[i].what);
	}
	zassert_equal(epoch, 0x5AU, "a refused image must not write the output");
}

ZTEST(roci_rtc, test_round_trip_across_the_calendar)
{
	for (uint64_t e = 946684800U; e <= 4102444799U; e += 86400U * 37U + 3601U) {
		uint32_t tr = 0U;
		uint32_t dr = 0U;
		uint32_t back = 0U;

		zassert_ok(roci_rtc_epoch_to_regs((uint32_t)e, &tr, &dr));
		zassert_ok(roci_rtc_regs_to_epoch(tr, dr, &back));
		zassert_equal(back, (uint32_t)e, "%u", (uint32_t)e);
	}
}
