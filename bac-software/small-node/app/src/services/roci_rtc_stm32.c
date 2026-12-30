/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_rtc.h"

#include <errno.h>

#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include <soc.h>
#include <stm32_ll_bus.h>
#include <stm32_ll_pwr.h>
#include <stm32_ll_rcc.h>
#include <stm32_ll_rtc.h>

#include "fdir.h"

LOG_MODULE_REGISTER(roci_rtc, CONFIG_LOG_DEFAULT_LEVEL);

/* RTC_BKP0R once this service has set the source and the prescalers: "ROCI" */
#define RTC_MARKER 0x524F4349U

/* 1 Hz calendar: (async + 1) x (sync + 1) clock periods, LSE 32768 Hz, LSI 32 kHz (DS8626) */
#define ASYNC_PRESCALER    127U
#define LSE_SYNC_PRESCALER 255U
#define LSI_SYNC_PRESCALER 249U
#define LSI_TIMEOUT_MS     10U

/* MCU configuration, any node; `context` is enum roci_rtc_source. */
#define BAC_FDIR_SS_MCU_CONFIG   0x12
#define BAC_FDIR_ERR_RTC_NOT_LSE 0x0002

static enum roci_rtc_source source;
static bool kept;
K_MUTEX_DEFINE(rtc_lock);

static bool lse_ready(void)
{
	return LL_RCC_LSE_IsReady() != 0U;
}

static bool lsi_ready(void)
{
	return LL_RCC_LSI_IsReady() != 0U;
}

static const char *source_name(enum roci_rtc_source src)
{
	switch (src) {
	case ROCI_RTC_SRC_LSE:
		return "LSE";
	case ROCI_RTC_SRC_LSI:
		return "LSI";
	case ROCI_RTC_SRC_HSE:
		return "HSE";
	default:
		return "no clock";
	}
}

static enum roci_rtc_source rtcsel(void)
{
	switch (LL_RCC_GetRTCClockSource()) {
	case LL_RCC_RTC_CLKSOURCE_LSE:
		return ROCI_RTC_SRC_LSE;
	case LL_RCC_RTC_CLKSOURCE_LSI:
		return ROCI_RTC_SRC_LSI;
	case LL_RCC_RTC_CLKSOURCE_NONE:
		return ROCI_RTC_SRC_NONE;
	default:
		return ROCI_RTC_SRC_HSE;
	}
}

/* With RTCSEL still unset: the LSE if it is tried and starts in time, the LSI otherwise. */
static int select_source(bool try_lse)
{
	int ret = 0;

	if (try_lse) {
		LL_RCC_LSE_Enable();
	}
	if (try_lse && roci_rtc_wait(lse_ready, CONFIG_ROCI_RTC_LSE_TIMEOUT_MS)) {
		LL_RCC_SetRTCClockSource(LL_RCC_RTC_CLKSOURCE_LSE);
		source = ROCI_RTC_SRC_LSE;
	} else {
		LL_RCC_LSE_Disable();
		LL_RCC_LSI_Enable();
		if (!roci_rtc_wait(lsi_ready, LSI_TIMEOUT_MS)) {
			source = ROCI_RTC_SRC_NONE;
			return -EIO;
		}
		LL_RCC_SetRTCClockSource(LL_RCC_RTC_CLKSOURCE_LSI);
		source = ROCI_RTC_SRC_LSI;
	}
	LL_RCC_EnableRTC();

	LL_RTC_DisableWriteProtection(RTC);
	if (LL_RTC_EnterInitMode(RTC) == SUCCESS) {
		LL_RTC_SetHourFormat(RTC, LL_RTC_HOURFORMAT_24HOUR);
		LL_RTC_SetAsynchPrescaler(RTC, ASYNC_PRESCALER);
		LL_RTC_SetSynchPrescaler(RTC, source == ROCI_RTC_SRC_LSE ? LSE_SYNC_PRESCALER
									 : LSI_SYNC_PRESCALER);
		LL_RTC_DisableInitMode(RTC);
	} else {
		ret = -EIO;
	}
	LL_RTC_EnableShadowRegBypass(RTC);
	LL_RTC_EnableWriteProtection(RTC);
	if (ret == 0) {
		LL_RTC_BAK_SetRegister(RTC, LL_RTC_BKP_DR0, RTC_MARKER);
	}
	return ret;
}

static bool keep_running(void)
{
	source = rtcsel();
	if (source == ROCI_RTC_SRC_LSI) {
		LL_RCC_LSI_Enable();
		return roci_rtc_wait(lsi_ready, LSI_TIMEOUT_MS);
	}
	return roci_rtc_wait(lse_ready, CONFIG_ROCI_RTC_LSE_TIMEOUT_MS);
}

static int roci_rtc_init(void)
{
	int ret = 0;

	LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_PWR);
	LL_PWR_EnableBkUpAccess();

	const bool inits = LL_RTC_IsActiveFlag_INITS(RTC) != 0U;
	const bool power_lost =
		LL_RCC_IsActiveFlag_PORRST() != 0U || LL_RCC_IsActiveFlag_BORRST() != 0U;
	bool try_lse = true;

	/* RCC_CSR keeps the reset flags until RMVF: the next boot reads its own. */
	LL_RCC_ClearResetFlags();

	switch (roci_rtc_plan(LL_RTC_BAK_GetRegister(RTC, LL_RTC_BKP_DR0) == RTC_MARKER, inits,
			      rtcsel(), power_lost)) {
	case ROCI_RTC_KEEP:
		if (keep_running()) {
			kept = inits;
			break;
		}
		LOG_WRN("RTC kept on %s, but its oscillator does not run", source_name(source));
		/* A second LSE wait would push the next WDI pulse past U802's 6.3 s. */
		try_lse = source != ROCI_RTC_SRC_LSE;
		__fallthrough;
	case ROCI_RTC_RESET_THEN_FRESH:
		LL_RCC_ForceBackupDomainReset();
		LL_RCC_ReleaseBackupDomainReset();
		__fallthrough;
	case ROCI_RTC_FRESH:
	default:
		ret = select_source(try_lse);
		break;
	}

	if (ret != 0) {
		LOG_ERR("RTC bring-up failed: %d, the RTC stays on %s", ret, source_name(source));
	}
	LOG_INF("RTC on %s, %s", source_name(source),
		kept ? "time kept from before this boot" : "time not set");
	return 0;
}

/* After the CAN transceivers are in standby (POST_KERNEL): the LSE wait takes up to 3 s. */
SYS_INIT(roci_rtc_init, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);

int roci_rtc_get_epoch(uint32_t *epoch)
{
	uint32_t tr;
	uint32_t dr;

	if (source == ROCI_RTC_SRC_NONE) {
		return -ENODEV;
	}
	if (LL_RTC_IsActiveFlag_INITS(RTC) == 0U) {
		return -ENODATA;
	}

	/* BYPSHAD reads the counters directly: read until two passes agree across a carry. */
	k_mutex_lock(&rtc_lock, K_FOREVER);
	do {
		tr = LL_RTC_ReadReg(RTC, TR);
		dr = LL_RTC_ReadReg(RTC, DR);
	} while (tr != LL_RTC_ReadReg(RTC, TR) || dr != LL_RTC_ReadReg(RTC, DR));
	k_mutex_unlock(&rtc_lock);

	return roci_rtc_regs_to_epoch(tr, dr, epoch);
}

int roci_rtc_set_epoch(uint32_t epoch)
{
	uint32_t tr;
	uint32_t dr;
	int ret;

	if (source == ROCI_RTC_SRC_NONE) {
		return -ENODEV;
	}
	ret = roci_rtc_epoch_to_regs(epoch, &tr, &dr);
	if (ret != 0) {
		return ret;
	}

	k_mutex_lock(&rtc_lock, K_FOREVER);
	LL_RTC_DisableWriteProtection(RTC);
	if (LL_RTC_EnterInitMode(RTC) == SUCCESS) {
		LL_RTC_WriteReg(RTC, TR, tr);
		LL_RTC_WriteReg(RTC, DR, dr);
		LL_RTC_DisableInitMode(RTC);
	} else {
		ret = -EIO;
	}
	LL_RTC_EnableWriteProtection(RTC);
	k_mutex_unlock(&rtc_lock);
	return ret;
}

enum roci_rtc_source roci_rtc_source(void)
{
	return source;
}

bool roci_rtc_kept(void)
{
	return kept;
}

void roci_rtc_report(void)
{
	if (source == ROCI_RTC_SRC_LSE) {
		return;
	}
	LOG_WRN("RTC not on the LSE crystal (%s): time drifts and does not survive power loss",
		source_name(source));
	bac_fdir_send(BAC_FDIR_WARNING, BAC_FDIR_SS_MCU_CONFIG, BAC_FDIR_ERR_RTC_NOT_LSE,
		      (uint32_t)source);
}
