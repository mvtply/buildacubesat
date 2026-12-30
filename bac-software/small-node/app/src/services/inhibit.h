/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_SERVICES_INHIBIT_H
#define BAC_SERVICES_INHIBIT_H

#include <errno.h>
#include <stdbool.h>
#include <stdint.h>

#ifdef CONFIG_BAC_RF_INHIBIT

/** Schedule RF_EN and HDRM_EN to rise at their inhibit times of uptime. */
void bac_inhibit_start(void);

/** false forces RF_EN low; true lifts the force, -EACCES before the inhibit time is over. */
int bac_rf_en_set(bool enable);

/** BAC_INHIBIT_ST_* bits for housekeeping. */
uint8_t bac_inhibit_state(void);

/** Seconds of uptime left before RF_EN may rise, 0 once the inhibit time is over. */
uint32_t bac_rf_inhibit_left_s(void);

/** false forces HDRM_EN low; true lifts the force, -EACCES before its inhibit time is over. */
int roci_hdrm_en_set(bool enable);

/** Seconds of uptime left before HDRM_EN may rise, 0 once its inhibit time is over. */
uint32_t roci_hdrm_inhibit_left_s(void);

#else /* !CONFIG_BAC_RF_INHIBIT */

static inline void bac_inhibit_start(void)
{
}

static inline int bac_rf_en_set(bool enable)
{
	(void)enable;
	return -ENOTSUP;
}

static inline uint8_t bac_inhibit_state(void)
{
	return 0U;
}

static inline uint32_t bac_rf_inhibit_left_s(void)
{
	return 0U;
}

static inline int roci_hdrm_en_set(bool enable)
{
	(void)enable;
	return -ENOTSUP;
}

static inline uint32_t roci_hdrm_inhibit_left_s(void)
{
	return 0U;
}

#endif /* CONFIG_BAC_RF_INHIBIT */

#endif /* BAC_SERVICES_INHIBIT_H */
