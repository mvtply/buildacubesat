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

K_MSGQ_DEFINE(fdir_queue, sizeof(struct bac_fdir_alert), CONFIG_ROCI_FDIR_QUEUE_DEPTH, 4);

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

	(void)atomic_inc(&fdir_error_count);
	if (k_msgq_put(&fdir_queue, &alert, K_NO_WAIT) != 0) {
		(void)atomic_inc(&fdir_dropped);
		LOG_WRN("FDIR drop: queue full (sev=%u sub=%u err=%u)", (unsigned)severity,
			subsystem, error_code);
	}
}

static void send_alert(const struct bac_fdir_alert *alert)
{
	/* CSP_PRIO_HIGH: anomalies go ahead of HK and heartbeats on the bus. */
	csp_conn_t *conn =
		csp_connect(CSP_PRIO_HIGH, CONFIG_BAC_PEER_ADDRESS, BAC_PORT_FDIR, 0, CSP_O_NONE);

	if (conn == NULL) {
		(void)atomic_inc(&fdir_dropped);
		LOG_WRN("FDIR drop: connect to node %d failed (err=%u)", CONFIG_BAC_PEER_ADDRESS,
			alert->error_code);
		return;
	}

	csp_packet_t *pkt = csp_buffer_get(sizeof(*alert));

	if (pkt == NULL) {
		(void)atomic_inc(&fdir_dropped);
		LOG_WRN("FDIR drop: no CSP buffer (err=%u)", alert->error_code);
		csp_close(conn);
		return;
	}
	(void)memcpy(pkt->data, alert, sizeof(*alert));
	pkt->length = sizeof(*alert);
	/* Takes the packet; a bus that acknowledges nothing holds this thread only. */
	roci_csp_send(conn, pkt);
	csp_close(conn);
	LOG_DBG("FDIR sent: sev=%u sub=%u err=%u ctx=0x%08x ts=%u s", alert->severity,
		alert->subsystem, alert->error_code, alert->context, alert->timestamp_s);
}

static void fdir_tx_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	struct bac_fdir_alert alert;

	for (;;) {
		(void)k_msgq_get(&fdir_queue, &alert, K_FOREVER);
		send_alert(&alert);
	}
}

K_THREAD_DEFINE(roci_fdir_tx, CONFIG_ROCI_FDIR_TX_STACK_SIZE, fdir_tx_task, NULL, NULL, NULL,
		CONFIG_ROCI_FDIR_TX_PRIORITY, 0, SYS_FOREVER_MS);

void roci_fdir_start(void)
{
	k_thread_start(roci_fdir_tx);
}
