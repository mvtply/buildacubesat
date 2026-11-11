/* SPDX-License-Identifier: Apache-2.0 */

#ifndef ROCI_SERVICES_RTC_H
#define ROCI_SERVICES_RTC_H

#include <errno.h>
#include <stdbool.h>
#include <stdint.h>

/** RTC clock source, as RCC_BDCR RTCSEL selects it. */
enum roci_rtc_source {
	ROCI_RTC_SRC_NONE = 0,
	ROCI_RTC_SRC_LSE = 1,
	ROCI_RTC_SRC_LSI = 2,
	ROCI_RTC_SRC_HSE = 3,
};

/** What the bring-up does with the backup domain it finds at boot. */
enum roci_rtc_plan {
	ROCI_RTC_KEEP,             /**< marker and source valid: leave the RTC running */
	ROCI_RTC_FRESH,            /**< no source selected yet: start the LSE, then pick */
	ROCI_RTC_RESET_THEN_FRESH, /**< reset the backup domain first, so RTCSEL can change */
};

/** Plan from the marker, INITS, RTCSEL and power_lost, a POR or BOR, across which no LSI runs. */
enum roci_rtc_plan roci_rtc_plan(bool marker, bool inits, enum roci_rtc_source rtcsel,
				 bool power_lost);

/** Poll ready() about once per millisecond for up to timeout_ms. @return true once it is ready. */
bool roci_rtc_wait(bool (*ready)(void), uint32_t timeout_ms);

/** RTC_TR and RTC_DR images (BCD, 24 h) for a UNIX epoch in 2000 to 2099. @return 0 or -ERANGE. */
int roci_rtc_epoch_to_regs(uint32_t epoch, uint32_t *tr, uint32_t *dr);

/** UNIX epoch from RTC_TR and RTC_DR images. @return 0, or -EINVAL for a field out of range. */
int roci_rtc_regs_to_epoch(uint32_t tr, uint32_t dr, uint32_t *epoch);

#if defined(CONFIG_ROCI_RTC)

/** @return 0 with *epoch set, -ENODATA until the calendar is set, -ENODEV without a source. */
int roci_rtc_get_epoch(uint32_t *epoch);

/** @return 0, -ERANGE outside 2000 to 2099, -ENODEV without a source, -EIO from the RTC. */
int roci_rtc_set_epoch(uint32_t epoch);

/** @return the source the bring-up selected. */
enum roci_rtc_source roci_rtc_source(void);

/** @return true if the calendar time survived the last reset. */
bool roci_rtc_kept(void);

/** Raise one FDIR warning when the RTC is not on the LSE; call once CSP is up. */
void roci_rtc_report(void);

#else

static inline int roci_rtc_get_epoch(uint32_t *epoch)
{
	(void)epoch;
	return -ENODEV;
}

static inline int roci_rtc_set_epoch(uint32_t epoch)
{
	(void)epoch;
	return -ENODEV;
}

static inline enum roci_rtc_source roci_rtc_source(void)
{
	return ROCI_RTC_SRC_NONE;
}

static inline bool roci_rtc_kept(void)
{
	return false;
}

static inline void roci_rtc_report(void)
{
}

#endif /* CONFIG_ROCI_RTC */

#endif /* ROCI_SERVICES_RTC_H */
