/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_rtc.h"

#include <errno.h>
#include <time.h>

#include <zephyr/kernel.h>
#include <zephyr/sys/timeutil.h>

/* RTC_TR and RTC_DR fields (RM0090 §26.6.1, §26.6.2) */
#define TR_PM  BIT(22)
#define DR_WDU 13U

#define YEAR_FIRST 2000
#define YEAR_LAST  2099

enum roci_rtc_plan roci_rtc_plan(bool marker, bool inits, enum roci_rtc_source rtcsel,
				 bool power_lost)
{
	if (rtcsel == ROCI_RTC_SRC_NONE) {
		return ROCI_RTC_FRESH;
	}
	if (!marker || rtcsel == ROCI_RTC_SRC_HSE ||
	    (rtcsel == ROCI_RTC_SRC_LSI && (!inits || power_lost))) {
		return ROCI_RTC_RESET_THEN_FRESH;
	}
	return ROCI_RTC_KEEP;
}

bool roci_rtc_wait(bool (*ready)(void), uint32_t timeout_ms)
{
	for (uint32_t waited = 0U; waited < timeout_ms; waited++) {
		if (ready()) {
			return true;
		}
		k_busy_wait(USEC_PER_MSEC);
	}
	return ready();
}

static uint32_t bcd(int v)
{
	return ((uint32_t)(v / 10) << 4) | (uint32_t)(v % 10);
}

/* BCD field at pos with a tens digit of tens_bits bits; -1 for a bad digit or a value above max. */
static int field(uint32_t reg, unsigned int pos, unsigned int tens_bits, int max)
{
	const uint32_t units = (reg >> pos) & 0xFU;
	const uint32_t tens = (reg >> (pos + 4U)) & (uint32_t)BIT_MASK(tens_bits);
	const int v = (int)(tens * 10U + units);

	return (units > 9U || v > max) ? -1 : v;
}

int roci_rtc_epoch_to_regs(uint32_t epoch, uint32_t *tr, uint32_t *dr)
{
	const time_t t = (time_t)epoch;
	struct tm tm;

	(void)gmtime_r(&t, &tm);
	if (tm.tm_year + 1900 < YEAR_FIRST || tm.tm_year + 1900 > YEAR_LAST) {
		return -ERANGE;
	}
	*tr = (bcd(tm.tm_hour) << 16) | (bcd(tm.tm_min) << 8) | bcd(tm.tm_sec);
	*dr = (bcd(tm.tm_year + 1900 - YEAR_FIRST) << 16) |
	      ((uint32_t)(tm.tm_wday == 0 ? 7 : tm.tm_wday) << DR_WDU) | (bcd(tm.tm_mon + 1) << 8) |
	      bcd(tm.tm_mday);
	return 0;
}

int roci_rtc_regs_to_epoch(uint32_t tr, uint32_t dr, uint32_t *epoch)
{
	struct tm tm = {
		.tm_sec = field(tr, 0U, 3U, 59),
		.tm_min = field(tr, 8U, 3U, 59),
		.tm_hour = field(tr, 16U, 2U, 23),
		.tm_mday = field(dr, 0U, 2U, 31),
		.tm_mon = field(dr, 8U, 1U, 12) - 1,
		.tm_year = field(dr, 16U, 4U, 99) + YEAR_FIRST - 1900,
	};

	if ((tr & TR_PM) != 0U || tm.tm_sec < 0 || tm.tm_min < 0 || tm.tm_hour < 0 ||
	    tm.tm_mday < 1 || tm.tm_mon < 0 || tm.tm_year < YEAR_FIRST - 1900) {
		return -EINVAL;
	}
	*epoch = (uint32_t)timeutil_timegm(&tm);
	return 0;
}
