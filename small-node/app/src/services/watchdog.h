/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_SERVICES_WATCHDOG_H
#define BAC_SERVICES_WATCHDOG_H

#include <stdint.h>

/* External watchdog (TPS3813K33, U802) on WDI_EXT, pulsed by the EPS health loop. */

#ifdef CONFIG_BAC_WATCHDOG_EXT

/** Pulse WDI_EXT when 2.5 s have passed since the last rising edge. */
void roci_watchdog_service(void);

/** @return the number of pulses sent since boot. */
uint32_t roci_watchdog_pulses(void);

/** @return the wait before an edge since_ms after the last, out of the TPS3813 lower window. */
uint32_t roci_watchdog_window_wait_ms(uint32_t since_ms);

/** Commanded reset: no more health-loop pulses, one edge out of the lower window, 0.5 s hold. */
void roci_watchdog_before_reset(void);

#if defined(CONFIG_BAC_BENCH_IMAGE)
/** Stop the pulses for good, so U802 resets the MCU (bench image, `wdt_park` in the shell). */
void roci_watchdog_park(void);
#endif

#else

static inline void roci_watchdog_service(void)
{
}

static inline uint32_t roci_watchdog_pulses(void)
{
	return 0U;
}

static inline void roci_watchdog_before_reset(void)
{
}

#endif /* CONFIG_BAC_WATCHDOG_EXT */

#endif /* BAC_SERVICES_WATCHDOG_H */
