/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_SERVICES_FDIR_H
#define BAC_SERVICES_FDIR_H

#include <stdint.h>

#include <bac/msg_defs.h>

#ifdef CONFIG_BAC_FDIR
/** Queue an alert to the OBC on BAC_PORT_FDIR without waiting; a full queue drops and counts it. */
void bac_fdir_send(enum bac_fdir_severity severity, uint8_t subsystem, uint16_t error_code,
		   uint32_t context);
/** Anomalies raised since boot, saturated at UINT16_MAX. */
uint16_t roci_fdir_error_count(void);
/** Queue a power alert for BAC_PORT_PWR_ALERT the same way, on the same queue and sender. */
void roci_fdir_send_pwr_alert(const struct bac_pwr_alert *alert);
/** Alerts dropped since boot: queue full, no connection or no buffer; saturated at UINT16_MAX. */
uint16_t roci_fdir_dropped(void);
/** Start the FDIR sender thread; call once CSP is up, after `bac_csp_init()`. */
void roci_fdir_start(void);
#else
static inline void bac_fdir_send(enum bac_fdir_severity severity, uint8_t subsystem,
				 uint16_t error_code, uint32_t context)
{
	(void)severity;
	(void)subsystem;
	(void)error_code;
	(void)context;
}

static inline void roci_fdir_send_pwr_alert(const struct bac_pwr_alert *alert)
{
	(void)alert;
}

static inline uint16_t roci_fdir_error_count(void)
{
	return 0;
}
static inline uint16_t roci_fdir_dropped(void)
{
	return 0;
}
static inline void roci_fdir_start(void)
{
}
#endif

#endif /* BAC_SERVICES_FDIR_H */
