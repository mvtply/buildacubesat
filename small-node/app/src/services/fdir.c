/* SPDX-License-Identifier: Apache-2.0 */

#include "fdir.h"

#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include <csp/csp.h>

#include <bac/csp_ports.h>
#include <bac/node_ids.h>
#include "csp_setup.h"

LOG_MODULE_REGISTER(fdir, CONFIG_LOG_DEFAULT_LEVEL);

/* One queue and one sender for both alert ports. */
struct queued_alert {
	union {
		struct bac_fdir_alert fdir;
		struct bac_pwr_alert pwr;
	};
	uint8_t port;
} __aligned(4);

K_MSGQ_DEFINE(fdir_queue, sizeof(struct queued_alert), CONFIG_ROCI_FDIR_QUEUE_DEPTH, 4);

static atomic_t fdir_error_count;
static atomic_t fdir_dropped;

static uint16_t saturated(const atomic_t *count)
{
	const atomic_val_t value = atomic_get(count);

	return (value > (atomic_val_t)UINT16_MAX) ? UINT16_MAX : (uint16_t)value;
}

uint16_t roci_fdir_error_count(void)
{
	return saturated(&fdir_error_count);
}

uint16_t roci_fdir_dropped(void)
{
	return saturated(&fdir_dropped);
}

static bool queue(const struct queued_alert *item)
{
	if (k_msgq_put(&fdir_queue, item, K_NO_WAIT) == 0) {
		return true;
	}
	(void)atomic_inc(&fdir_dropped);
	return false;
}

void bac_fdir_send(enum bac_fdir_severity severity, uint8_t subsystem, uint16_t error_code,
		   uint32_t context)
{
	const struct bac_fdir_alert alert = {
		.severity = (uint8_t)severity,
		.subsystem = subsystem,
		.error_code = error_code,
		.timestamp_s = k_uptime_get_32() / 1000U,
		.context = context,
	};
	const struct queued_alert item = {.fdir = alert, .port = BAC_PORT_FDIR};

	(void)atomic_inc(&fdir_error_count);
	if (!queue(&item)) {
		LOG_WRN("FDIR drop: queue full (sev=%u sub=%u err=%u)", (unsigned)severity,
			subsystem, error_code);
	}
}

void roci_fdir_send_pwr_alert(const struct bac_pwr_alert *alert)
{
	const struct queued_alert item = {.pwr = *alert, .port = BAC_PORT_PWR_ALERT};

	if (!queue(&item)) {
		LOG_WRN("PWR alert drop: queue full (type=%u rail=%u)", alert->alert_type,
			alert->rail_id);
	}
}

static void send_alert(const struct queued_alert *item)
{
	const bool fdir = item->port == BAC_PORT_FDIR;
	const size_t length = fdir ? sizeof(item->fdir) : sizeof(item->pwr);
	/* CSP_PRIO_HIGH: anomalies go ahead of HK and heartbeats on the bus. */
	csp_conn_t *conn =
		csp_connect(CSP_PRIO_HIGH, CONFIG_BAC_PEER_ADDRESS, item->port, 0, CSP_O_NONE);

	if (conn == NULL) {
		(void)atomic_inc(&fdir_dropped);
		LOG_WRN("Alert drop: connect to node %d failed (port %u)", CONFIG_BAC_PEER_ADDRESS,
			item->port);
		return;
	}

	csp_packet_t *pkt = csp_buffer_get(length);

	if (pkt == NULL) {
		(void)atomic_inc(&fdir_dropped);
		LOG_WRN("Alert drop: no CSP buffer (port %u)", item->port);
		csp_close(conn);
		return;
	}
	(void)memcpy(pkt->data, fdir ? (const void *)&item->fdir : (const void *)&item->pwr,
		     length);
	pkt->length = (uint16_t)length;
	/* Takes the packet; on a silent bus it returns after the CAN frame timeout. */
	roci_csp_send(conn, pkt);
	csp_close(conn);
	LOG_DBG("Alert sent on port %u", item->port);
}

static void fdir_tx_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	struct queued_alert item;

	for (;;) {
		(void)k_msgq_get(&fdir_queue, &item, K_FOREVER);
		send_alert(&item);
	}
}

BUILD_ASSERT(CONFIG_ROCI_FDIR_TX_PRIORITY < CONFIG_NUM_PREEMPT_PRIORITIES,
	     "ROCI_FDIR_TX_PRIORITY above the lowest preemptible priority");

K_THREAD_DEFINE(roci_fdir_tx, CONFIG_ROCI_FDIR_TX_STACK_SIZE, fdir_tx_task, NULL, NULL, NULL,
		CONFIG_ROCI_FDIR_TX_PRIORITY, 0, SYS_FOREVER_MS);

void roci_fdir_start(void)
{
	k_thread_start(roci_fdir_tx);
}
