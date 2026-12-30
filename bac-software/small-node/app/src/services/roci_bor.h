/* SPDX-License-Identifier: Apache-2.0 */

#ifndef ROCI_SERVICES_BOR_H
#define ROCI_SERVICES_BOR_H

#include <stdint.h>

/** BOR level from FLASH_OPTCR (RM0090): 3 to 1, or 0 when the brown-out reset is off. */
uint8_t roci_bor_level_from_optcr(uint32_t optcr);

/** @return 0 if level is CONFIG_ROCI_BOR_LEVEL, else -EINVAL after a log and one FDIR warning. */
int roci_bor_check_level(uint8_t level);

#if defined(CONFIG_ROCI_BOR_CHECK)

/** @return the BOR level in the option bytes of this MCU (0 = off). */
uint8_t roci_bor_level(void);

/** Check the BOR level in the option bytes against CONFIG_ROCI_BOR_LEVEL. */
int roci_bor_check(void);

#else

static inline uint8_t roci_bor_level(void)
{
	return 0U;
}

static inline int roci_bor_check(void)
{
	return 0;
}

#endif /* CONFIG_ROCI_BOR_CHECK */

#endif /* ROCI_SERVICES_BOR_H */
