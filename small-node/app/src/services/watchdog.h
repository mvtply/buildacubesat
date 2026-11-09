/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_SERVICES_WATCHDOG_H
#define BAC_SERVICES_WATCHDOG_H

#include <stdint.h>

/* External watchdog (TPS3813K33, U802) on WDI_EXT, pulsed by the EPS health loop. */

#ifdef CONFIG_BAC_WATCHDOG_EXT

/** Configure WDI_EXT and send the first pulse. */
void bac_watchdog_start(void);

/** Pulse WDI_EXT when 2.5 s have passed since the last rising edge. */
void roci_watchdog_service(void);

/** @return the number of pulses sent since boot. */
uint32_t roci_watchdog_pulses(void);

#if defined(CONFIG_BAC_BENCH_IMAGE)
/** Stop the pulses for good, so U802 resets the MCU (bench image, `wdt_park` in the shell). */
void roci_watchdog_park(void);
#endif

#else

static inline void bac_watchdog_start(void)
{
}

static inline void roci_watchdog_service(void)
{
}

static inline uint32_t roci_watchdog_pulses(void)
{
	return 0U;
}

#endif /* CONFIG_BAC_WATCHDOG_EXT */

#endif /* BAC_SERVICES_WATCHDOG_H */
