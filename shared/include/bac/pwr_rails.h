/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_PWR_RAILS_H
#define BAC_PWR_RAILS_H

#include <stdint.h>

#include <bac/msg_defs.h>

/** Enable bit in pwr_rail_state for a rail, or 0 for a rail with no regulator enable line. */
static inline uint8_t roci_pwr_rail_en_bit(enum bac_pwr_rail rail)
{
	switch (rail) {
	case BAC_RAIL_5V_MAIN:
		return BAC_PWR_ST_VREG1_EN;
	case BAC_RAIL_3V3_MAIN:
		return BAC_PWR_ST_VREG2_EN;
	case BAC_RAIL_3V3_BKP:
		return BAC_PWR_ST_BKP_EN;
	default:
		return 0U;
	}
}

#endif /* BAC_PWR_RAILS_H */
