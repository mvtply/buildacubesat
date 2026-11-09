/* SPDX-License-Identifier: Apache-2.0 */

#include "timekeep.h"

#include <errno.h>

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include <csp/csp.h>

#include <bac/csp_ports.h>
#include <bac/msg_defs.h>

#include "roci_rtc.h"

LOG_MODULE_REGISTER(timekeep, CONFIG_LOG_DEFAULT_LEVEL);

#define TIME_STACK_SIZE 1024
#define TIME_PRIORITY   9

static K_THREAD_STACK_DEFINE(time_stack, TIME_STACK_SIZE);
static struct k_thread time_thread;

uint32_t bac_time_get_epoch(void)
{
	uint32_t epoch = 0U;

	/* cppcheck-suppress knownConditionTrueFalse ; stub without CONFIG_ROCI_RTC */
	return roci_rtc_get_epoch(&epoch) == 0 ? epoch : 0U;
}

/* The epoch validity floor (BAC_TIME_EPOCH_MIN) is shared with the SBC via
 * bac/msg_defs.h so both sides of the time service agree on what counts as an
 * obviously-bogus epoch. */
int bac_time_set_epoch(uint32_t epoch)
{
	if (epoch < BAC_TIME_EPOCH_MIN) {
		LOG_WRN("time set rejected: epoch %u below floor %u", epoch,
			(uint32_t)BAC_TIME_EPOCH_MIN);
		return -EINVAL;
	}
	return roci_rtc_set_epoch(epoch);
}

static void time_server_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	csp_socket_t sock = {0};
	csp_conn_t *conn;
	csp_packet_t *pkt;

	if (csp_bind(&sock, BAC_PORT_TIME) != CSP_ERR_NONE) {
		LOG_ERR("time server: bind failed on port %d", BAC_PORT_TIME);
		return;
	}
	if (csp_listen(&sock, 5) != CSP_ERR_NONE) {
		LOG_ERR("time server: listen failed");
		return;
	}

	LOG_INF("time server started on port %d", BAC_PORT_TIME);

	while (1) {
		conn = csp_accept(&sock, CSP_MAX_TIMEOUT);
		if (conn == NULL) {
			continue;
		}

		pkt = csp_read(conn, 1000);
		if (pkt != NULL) {
			if (pkt->length >= sizeof(struct bac_time_msg)) {
				const struct bac_time_msg *m =
					(const struct bac_time_msg *)pkt->data;
				const int ret = bac_time_set_epoch(m->epoch);

				LOG_INF("RTC set to epoch %u (src=%u) -> %d", m->epoch, m->source,
					ret);
			} else {
				LOG_WRN("time server: short packet (%u bytes)", pkt->length);
			}
			csp_buffer_free(pkt);
		}
		csp_close(conn);
	}
}

void bac_time_server_start(void)
{
	k_thread_create(&time_thread, time_stack, K_THREAD_STACK_SIZEOF(time_stack),
			time_server_task, NULL, NULL, NULL, TIME_PRIORITY, 0, K_NO_WAIT);
	k_thread_name_set(&time_thread, "eps_time");
}
