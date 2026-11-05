/* SPDX-License-Identifier: Apache-2.0 */

#include <stdint.h>

#include <zephyr/ztest.h>

#include <csp/csp.h>

#include <bac/csp_ports.h>
#include <bac/node_ids.h>

#include "csp_setup.h"

#define UNICAST_DST 5

static uint32_t can_tx(void)
{
	uint32_t tx = 0U;
	uint32_t rx = 0U;
	uint32_t err = 0U;

	bac_csp_get_stats(&tx, &rx, &err);
	return tx;
}

static void send_one(uint16_t dst)
{
	csp_conn_t *conn = csp_connect(CSP_PRIO_NORM, dst, BAC_PORT_SYNC, 0, CSP_O_NONE);

	zassert_not_null(conn);

	csp_packet_t *pkt = csp_buffer_get(1);

	zassert_not_null(pkt);
	pkt->data[0] = 0U;
	pkt->length = 1U;
	roci_csp_send(conn, pkt);
	csp_close(conn);
}

static void *csp_suite_setup(void)
{
	zassert_ok(bac_csp_init());
	return NULL;
}

ZTEST_SUITE(roci_csp, NULL, csp_suite_setup, NULL, NULL, NULL);

ZTEST(roci_csp, test_unicast_send_reaches_the_bus)
{
	const uint32_t before = can_tx();

	send_one(UNICAST_DST);
	zassert_equal(can_tx(), before + 1U);
}

ZTEST(roci_csp, test_broadcast_send_is_refused)
{
	const uint32_t before = can_tx();
	const int free_before = csp_buffer_remaining();

	send_one(BAC_ADDR_BROADCAST);
	zassert_equal(can_tx(), before, "a broadcast must not reach the bus");
	zassert_equal(csp_buffer_remaining(), free_before, "the refused packet must be freed");
}
