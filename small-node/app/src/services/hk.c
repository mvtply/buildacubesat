/* SPDX-License-Identifier: Apache-2.0 */

#include "hk.h"
#include "heartbeat.h"

#include <errno.h>
#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include <csp/csp.h>

#include <bac/node_ids.h>

#include "csp_setup.h"
#include "fdir.h"

/* The sensor headers expose static-inline no-op stubs returning -ENODEV
 * when their respective CONFIG_BAC_SENSOR_* symbols are disabled, so no
 * `#ifdef` guard is needed around these includes. The -ENODEV branch
 * below drives the placeholder fallback. */
#include "sensors/tmp1075.h"
#include "sensors/ina219.h"
#include "sensors/ads1115.h"
#include "services/roci_bor.h"
#include "services/roci_rtc.h"
#include "inhibit.h"
#include "power.h"
#include "timekeep.h"

/* The EPS operating-mode getter lives in eps_node.c, which is only linked for
 * the EPS node; the test builds (T4/T5) that also use hk.c report NOMINAL. */
#ifdef CONFIG_BAC_NODE_EPS
#include "eps_node.h"
#endif

LOG_MODULE_REGISTER(hk, CONFIG_LOG_DEFAULT_LEVEL);

/*
 * FDIR subsystem / error-code constants used by this module. Per the
 * `bac_fdir_send` contract (no central enum), each call site picks its
 * own integers; the comments below document the mapping the SBC bridge
 * can use to translate to F Prime EVRs.
 *
 *   BAC_FDIR_SS_HK_SENSOR — subsystem id for housekeeping sensor reads.
 *   BAC_FDIR_ERR_*_READ   — per-sensor identifier; `context` carries
 *                           the negative errno returned by the driver.
 *
 * The atomic `*_last_ok` flags below edge-trigger the alert so a stuck
 * sensor fires FDIR once per failure run instead of once per fill
 * (publisher + responder fill ≥ 1 Hz combined).
 */
#define BAC_FDIR_SS_HK_SENSOR        0x20
#define BAC_FDIR_ERR_TMP1075_READ    0x0001
#define BAC_FDIR_ERR_INA219_CHG_READ 0x0002
#define BAC_FDIR_ERR_INA219_3V3_READ 0x0003
#define BAC_FDIR_ERR_INA219_5V_READ  0x0004
#define BAC_FDIR_ERR_ADS1115_READ    0x0005

static atomic_t last_temp_dC;
static atomic_t last_vbus_mV;
static atomic_t last_ibus_mA;
static atomic_t last_power_mW;

static atomic_t tmp1075_last_ok = ATOMIC_INIT(1);
static atomic_t ads1115_last_ok = ATOMIC_INIT(1);
static atomic_t ina219_chg_last_ok = ATOMIC_INIT(1);
static atomic_t ina219_3v3_last_ok = ATOMIC_INIT(1);
static atomic_t ina219_5v_last_ok = ATOMIC_INIT(1);

/*
 * Mark a sensor as OK/FAIL, edge-trigger FDIR on the OK -> FAIL
 * transition, and log a recovery on FAIL -> OK. `atomic_set` returns
 * the previous value, so the read-modify-write is race-free across
 * the publisher and responder threads.
 */
static void sensor_mark(atomic_t *flag, bool ok, uint16_t err_code, int ret)
{
	const atomic_val_t prev = atomic_set(flag, ok ? 1 : 0);

	if (!ok && prev == 1) {
		bac_fdir_send(BAC_FDIR_WARNING, BAC_FDIR_SS_HK_SENSOR, err_code, (uint32_t)ret);
	}
}

static void sensor_mark_recovery(atomic_t *flag, const char *name)
{
	const atomic_val_t prev = atomic_set(flag, 1);

	if (prev == 0) {
		LOG_INF("%s recovered", name);
	}
}

/* Wraps at 16 bits, about 18 h at 1 Hz. */
static atomic_t hk_seq;
/* The response leaves on the requester's source port, not BAC_PORT_HK. */
static atomic_t hk_resp_seq;

static uint16_t hk_next_seq(void)
{
	return (uint16_t)atomic_inc(&hk_seq);
}

static uint16_t hk_next_resp_seq(void)
{
	return (uint16_t)atomic_inc(&hk_resp_seq);
}

#define HK_SERVER_STACK_SIZE  1536
#define HK_SERVER_PRIORITY    9
#define HK_PUBLISH_STACK_SIZE 1536
#define HK_PUBLISH_PRIORITY   10

static K_THREAD_STACK_DEFINE(hk_server_stack, HK_SERVER_STACK_SIZE);
static struct k_thread hk_server_thread;
static K_THREAD_STACK_DEFINE(hk_publish_stack, HK_PUBLISH_STACK_SIZE);
static struct k_thread hk_publish_thread;

/* Q14 fixed-point: 1.0 == (1 << 14) == 16384. */
#define BAC_Q14_ONE 16384

/* Mock GNSS / RTC values used until the respective drivers land.
 * GNSS fields are integer fixed-point in udeg / mm per msg_defs.h. */
#define MOCK_GNSS_LAT_UDEG 51493400  /* 51.4934° N */
#define MOCK_GNSS_LON_UDEG (-9800)   /* 0.0098° W   */
#define MOCK_GNSS_ALT_MM   400000000 /* 400 km LEO  */
#define MOCK_RTC_EPOCH     1740700000U

/*
 * Per-source sensor reads. Each helper owns its locals and its own FDIR
 * edge-trigger + placeholder fallback, so bac_hk_fill() stays a flat sequence
 * of calls and a new sensor is one more helper rather than another inline block.
 */
static void hk_read_temperature(struct bac_mcu_hk_pkt *pkt)
{
	int32_t temp_mC = 0;
	int ret = bac_tmp1075_read_mC(&temp_mC);

	if (ret == 0) {
		pkt->mcu_temp_dC = (int16_t)CLAMP(temp_mC / 100, INT16_MIN, INT16_MAX);
		atomic_set(&last_temp_dC, pkt->mcu_temp_dC);
		sensor_mark_recovery(&tmp1075_last_ok, "TMP1075");
	} else if (ret == -ENODEV) {
		/* Disabled stub (or device not ready): placeholder so the field is
		 * visibly synthetic rather than zero. */
		pkt->mcu_temp_dC = 123; /* 12.3 C: obviously synthetic placeholder */
	} else {
		LOG_WRN("TMP1075 read failed (ret=%d); mcu_temp_dC stale", ret);
		pkt->mcu_temp_dC = (int16_t)atomic_get(&last_temp_dC);
		pkt->sensor_stale |= BAC_HK_STALE_TEMP;
		sensor_mark(&tmp1075_last_ok, false, BAC_FDIR_ERR_TMP1075_READ, ret);
	}
}

/* Battery voltage from the ADS1115 BAT_VSNS input of the board devicetree (see ads1115.h). */
static void hk_read_battery(struct bac_mcu_hk_pkt *pkt)
{
	int32_t bat_mV = 0;
	int ret = bac_ads1115_read_battery_mV(&bat_mV);

	if (ret == 0) {
		if (bat_mV < 0) {
			bat_mV = 0; /* battery voltage is physically non-negative */
		} else if (bat_mV > UINT16_MAX) {
			bat_mV = UINT16_MAX;
		}
		pkt->vbus_mV = (uint16_t)bat_mV;
		atomic_set(&last_vbus_mV, pkt->vbus_mV);
		sensor_mark_recovery(&ads1115_last_ok, "ADS1115");
	} else if (ret == -ENODEV) {
		pkt->vbus_mV = 7400; /* 2s2p nominal placeholder */
	} else {
		LOG_WRN("ADS1115 battery read failed (ret=%d); vbus_mV stale", ret);
		pkt->vbus_mV = (uint16_t)atomic_get(&last_vbus_mV);
		pkt->sensor_stale |= BAC_HK_STALE_VBUS;
		sensor_mark(&ads1115_last_ok, false, BAC_FDIR_ERR_ADS1115_READ, ret);
	}
}

/*
 * Charger module INA219 (I2C2 @ 0x42, U401) measures what the charger delivers
 * into VBAT, so ibus_mA / power_mW reflect the battery side of the power chain,
 * complementing the battery voltage from the ADS1115.
 */
static void hk_read_charger(struct bac_mcu_hk_pkt *pkt)
{
	struct bac_ina219_reading r;
	int ret = bac_ina219_read(BAC_INA219_RAIL_CHG, &r);

	if (ret == 0) {
		pkt->ibus_mA = r.current_mA;
		pkt->power_mW = r.power_mW;
		atomic_set(&last_ibus_mA, pkt->ibus_mA);
		atomic_set(&last_power_mW, pkt->power_mW);
		sensor_mark_recovery(&ina219_chg_last_ok, "INA219_CHG");
	} else if (ret == -ENODEV) {
		pkt->ibus_mA = 0; /* idle charger placeholder */
		pkt->power_mW = 0;
	} else {
		LOG_WRN("INA219 charger read failed (ret=%d); ibus/power stale", ret);
		pkt->ibus_mA = (int16_t)atomic_get(&last_ibus_mA);
		pkt->power_mW = (uint16_t)atomic_get(&last_power_mW);
		pkt->sensor_stale |= BAC_HK_STALE_CHARGER;
		sensor_mark(&ina219_chg_last_ok, false, BAC_FDIR_ERR_INA219_CHG_READ, ret);
	}
}

/*
 * Regulator-rail telemetry (3V3 / 5V INA219s): not packed into the HK struct
 * yet (no per-rail fields), logged at DEBUG so it surfaces during bring-up
 * without flooding the nominal stream. Shared by both rails.
 */
static void hk_log_rail(enum bac_ina219_rail rail, atomic_t *flag, const char *name,
			uint16_t err_code)
{
	struct bac_ina219_reading r;
	int ret = bac_ina219_read(rail, &r);

	if (ret == 0) {
		LOG_DBG("rail %s: %u mV, %d mA, %u mW", name, r.bus_mV, r.current_mA, r.power_mW);
		sensor_mark_recovery(flag, name);
	} else if (ret != -ENODEV) {
		LOG_WRN("INA219 %s read failed (ret=%d)", name, ret);
		sensor_mark(flag, false, err_code, ret);
	}
}

/* Load-switch current, logged at DEBUG; the power service raises a TPS1HB08 fault (-EIO). */
static void hk_log_lsw(void)
{
	int32_t mA = 0;
	const int ret = roci_power_read_lsw_mA(&mA);

	/* cppcheck-suppress knownConditionTrueFalse ; stub without CONFIG_BAC_POWER_RAILS */
	if (ret == 0) {
		LOG_DBG("load switch: %d mA", mA);
	} else if (ret != -ENODEV && ret != -ENODATA && ret != -EIO) {
		LOG_WRN("load switch current read failed (ret=%d)", ret);
	}
}

/* CAN bus counters from the active CSP interface (tx/rx packets and summed
 * tx+rx errors). */
static void hk_read_can_stats(struct bac_mcu_hk_pkt *pkt)
{
	uint32_t can_tx = 0U;
	uint32_t can_rx = 0U;
	uint32_t can_err = 0U;

	bac_csp_get_stats(&can_tx, &can_rx, &can_err);
	pkt->can_tx_count = can_tx;
	pkt->can_rx_count = can_rx;
	pkt->can_err_count = (uint16_t)(can_err > UINT16_MAX ? UINT16_MAX : can_err);
}

static uint8_t hk_eps_status(void)
{
	const unsigned int usb = (unsigned int)roci_power_input_usb();
	const unsigned int src = (unsigned int)roci_rtc_source();
	const unsigned int kept = (unsigned int)roci_rtc_kept();
	const unsigned int bor = (unsigned int)roci_bor_level();

	/* cppcheck-suppress badBitmaskCheck ; zero through the !CONFIG stubs */
	return (uint8_t)((usb * BAC_EPS_ST_VIN_USB) |
			 ((src << BAC_EPS_ST_RTC_SRC_SHIFT) & BAC_EPS_ST_RTC_SRC_MASK) |
			 (kept * BAC_EPS_ST_RTC_KEPT) |
			 ((bor << BAC_EPS_ST_BOR_SHIFT) & BAC_EPS_ST_BOR_MASK));
}

void bac_hk_fill(struct bac_mcu_hk_pkt *pkt, uint16_t seq)
{
	if (pkt == NULL) {
		LOG_ERR("bac_hk_fill called with NULL pkt");
		return;
	}

	memset(pkt, 0, sizeof(*pkt));

	pkt->uptime_s = k_uptime_get_32() / 1000U;
	pkt->rtc_epoch = bac_time_get_epoch(); /* 0 until the SBC sets the clock */
#ifdef CONFIG_BAC_NODE_EPS
	pkt->node_state = (uint8_t)bac_eps_get_mode();
#else
	pkt->node_state = BAC_STATE_NOMINAL;
#endif
	pkt->gnss_fix = BAC_GNSS_FIX_3D;
	pkt->gnss_lat_udeg = MOCK_GNSS_LAT_UDEG;
	pkt->gnss_lon_udeg = MOCK_GNSS_LON_UDEG;
	pkt->gnss_alt_mm = MOCK_GNSS_ALT_MM;
	pkt->imu_quat_w = BAC_Q14_ONE; /* identity quaternion */
	pkt->fram_usage = 128;
	pkt->error_count = roci_fdir_error_count();
	pkt->seq = seq;

	hk_read_temperature(pkt);
	hk_read_battery(pkt);
	hk_read_charger(pkt);
	hk_log_rail(BAC_INA219_RAIL_3V3, &ina219_3v3_last_ok, "3V3", BAC_FDIR_ERR_INA219_3V3_READ);
	hk_log_rail(BAC_INA219_RAIL_5V, &ina219_5v_last_ok, "5V", BAC_FDIR_ERR_INA219_5V_READ);
	hk_log_lsw();
	hk_read_can_stats(pkt);

	/* EPS power-rail enable + PGOOD bits (0 on non-EPS nodes; see msg_defs.h). */
	pkt->pwr_rail_state = bac_power_rail_state();
	pkt->inhibit_state = bac_inhibit_state();
	pkt->rf_inhibit_left_s = (uint16_t)MIN(bac_rf_inhibit_left_s(), UINT16_MAX);
	pkt->hdrm_inhibit_left_s = (uint16_t)MIN(roci_hdrm_inhibit_left_s(), UINT16_MAX);
	pkt->eps_status = hk_eps_status();
}

static void hk_server_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	csp_socket_t sock = {0};
	csp_conn_t *conn;
	csp_packet_t *req;
	csp_packet_t *resp;

	if (csp_bind(&sock, BAC_PORT_HK) != CSP_ERR_NONE) {
		LOG_ERR("HK server: bind failed on port %d", BAC_PORT_HK);
		return;
	}
	if (csp_listen(&sock, 5) != CSP_ERR_NONE) {
		LOG_ERR("HK server: listen failed");
		return;
	}

	LOG_INF("HK server started on port %d", BAC_PORT_HK);

	while (1) {
		conn = csp_accept(&sock, CSP_MAX_TIMEOUT);
		if (conn == NULL) {
			continue;
		}

		/* Read (and discard) the request packet */
		req = csp_read(conn, 1000);
		if (req != NULL) {
			csp_buffer_free(req);
		}

		/* Send HK response */
		resp = csp_buffer_get(sizeof(struct bac_mcu_hk_pkt));
		if (resp != NULL) {
			bac_hk_fill((struct bac_mcu_hk_pkt *)resp->data, hk_next_resp_seq());
			resp->length = sizeof(struct bac_mcu_hk_pkt);
			roci_csp_send(conn, resp);
			LOG_DBG("HK response sent (%zu bytes)", sizeof(struct bac_mcu_hk_pkt));
		} else {
			LOG_WRN("HK server: buffer alloc failed");
		}

		csp_close(conn);
	}
}

void bac_hk_server_start(void)
{
	k_thread_create(&hk_server_thread, hk_server_stack, K_THREAD_STACK_SIZEOF(hk_server_stack),
			hk_server_task, NULL, NULL, NULL, HK_SERVER_PRIORITY, 0, K_NO_WAIT);
	k_thread_name_set(&hk_server_thread, "hk_server");
}

/*
 * One pass of the publish cycle. Split from `hk_publish_task` so that
 * every error path and the happy path share a single `k_sleep` at the
 * bottom of the loop — future error branches inherit the sleep instead
 * of having to remember it.
 */
static void hk_publish_once(void)
{
	csp_conn_t *conn =
		csp_connect(CSP_PRIO_NORM, CONFIG_BAC_PEER_ADDRESS, BAC_PORT_HK, 0, CSP_O_NONE);
	if (conn == NULL) {
		LOG_WRN("HK publish: connect to node %d failed", CONFIG_BAC_PEER_ADDRESS);
		return;
	}

	csp_packet_t *pkt = csp_buffer_get(sizeof(struct bac_mcu_hk_pkt));
	if (pkt == NULL) {
		LOG_WRN("HK publish: buffer alloc failed");
		csp_close(conn);
		return;
	}

	bac_hk_fill((struct bac_mcu_hk_pkt *)pkt->data, hk_next_seq());
	pkt->length = sizeof(struct bac_mcu_hk_pkt);

	roci_csp_send(conn, pkt);
	csp_close(conn);

	LOG_DBG("HK publish: sent %zu bytes", sizeof(struct bac_mcu_hk_pkt));
}

void bac_hk_publish_now(void)
{
	hk_publish_once();
}

static void hk_publish_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	LOG_INF("HK publish started — interval %d ms, dst %d, port %d",
		CONFIG_BAC_HK_PUBLISH_INTERVAL_MS, CONFIG_BAC_PEER_ADDRESS, BAC_PORT_HK);

	while (1) {
		hk_publish_once();
		k_sleep(K_MSEC(CONFIG_BAC_HK_PUBLISH_INTERVAL_MS));
	}
}

void bac_hk_publish_start(void)
{
	if (CONFIG_BAC_HK_PUBLISH_INTERVAL_MS == 0) {
		LOG_INF("HK publisher disabled (BAC_HK_PUBLISH_INTERVAL_MS=0)");
		return;
	}

	k_thread_create(&hk_publish_thread, hk_publish_stack,
			K_THREAD_STACK_SIZEOF(hk_publish_stack), hk_publish_task, NULL, NULL, NULL,
			HK_PUBLISH_PRIORITY, 0, K_NO_WAIT);
	k_thread_name_set(&hk_publish_thread, "hk_publish");
}

int bac_hk_request(uint8_t peer_addr, struct bac_mcu_hk_pkt *out, uint32_t timeout_ms)
{
	csp_conn_t *conn;
	csp_packet_t *req;
	csp_packet_t *resp;

	if (out == NULL) {
		return -EINVAL;
	}

	conn = csp_connect(CSP_PRIO_NORM, peer_addr, BAC_PORT_HK, timeout_ms, CSP_O_NONE);
	if (conn == NULL) {
		LOG_ERR("HK request: connect to node %d failed", peer_addr);
		return -ECONNREFUSED;
	}

	/* Send empty request packet */
	req = csp_buffer_get(1);
	if (req == NULL) {
		csp_close(conn);
		return -ENOMEM;
	}
	req->data[0] = 0x01; /* HK request marker */
	req->length = 1;
	roci_csp_send(conn, req);

	/* Wait for response */
	resp = csp_read(conn, timeout_ms);
	if (resp == NULL) {
		LOG_ERR("HK request: no response from node %d", peer_addr);
		csp_close(conn);
		return -ETIMEDOUT;
	}

	if (resp->length < sizeof(struct bac_mcu_hk_pkt)) {
		LOG_ERR("HK request: short response (%u < %zu)", resp->length,
			sizeof(struct bac_mcu_hk_pkt));
		csp_buffer_free(resp);
		csp_close(conn);
		return -EMSGSIZE;
	}

	memcpy(out, resp->data, sizeof(struct bac_mcu_hk_pkt));
	csp_buffer_free(resp);
	csp_close(conn);

	return 0;
}
