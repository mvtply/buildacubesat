/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_bor.h"

#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#if defined(CONFIG_SOC_SERIES_STM32F4X)
#include <soc.h>
#endif

#include "fdir.h"

LOG_MODULE_REGISTER(bor, CONFIG_LOG_DEFAULT_LEVEL);

/* MCU configuration, any node; `context` is the BOR level read (0 = off). */
#define BAC_FDIR_SS_MCU_CONFIG 0x12
#define BAC_FDIR_ERR_BOR_LEVEL 0x0001

/* FLASH_OPTCR BOR_LEV[1:0], bits 3:2: 00 level 3, 01 level 2, 10 level 1, 11 off */
#define OPTCR_BOR_LEV_POS 2U
#define OPTCR_BOR_LEV_MSK 0x3U

uint8_t roci_bor_level_from_optcr(uint32_t optcr)
{
	switch ((optcr >> OPTCR_BOR_LEV_POS) & OPTCR_BOR_LEV_MSK) {
	case 0U:
		return 3U;
	case 1U:
		return 2U;
	case 2U:
		return 1U;
	default:
		return 0U;
	}
}

uint8_t roci_bor_level(void)
{
#if defined(CONFIG_SOC_SERIES_STM32F4X)
	return roci_bor_level_from_optcr(FLASH->OPTCR);
#else
	return 0U;
#endif
}

int roci_bor_check_level(uint8_t level)
{
	if (level == CONFIG_ROCI_BOR_LEVEL) {
		LOG_INF("BOR level %u", level);
		return 0;
	}
	LOG_WRN("BOR level %u in the option bytes, expected %u", level, CONFIG_ROCI_BOR_LEVEL);
	bac_fdir_send(BAC_FDIR_WARNING, BAC_FDIR_SS_MCU_CONFIG, BAC_FDIR_ERR_BOR_LEVEL, level);
	return -EINVAL;
}

int roci_bor_check(void)
{
	return roci_bor_check_level(roci_bor_level());
}
