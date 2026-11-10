/* SPDX-License-Identifier: Apache-2.0 */

#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/can.h>
#include <zephyr/ztest.h>

#include <csp/csp.h>

#include <bac/csp_ports.h>
#include <bac/node_ids.h>

#include "csp_setup.h"

#define UNICAST_DST 5
#define BCAST_PORT  BAC_PORT_SYNC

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
	/* can_loopback hands a frame to the RX filters only in loopback mode */
	zassert_ok(can_set_mode(DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus)), CAN_MODE_LOOPBACK));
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

ZTEST(roci_csp, test_broadcast_frame_is_received)
{
	csp_socket_t sock = {.opts = CSP_SO_CONN_LESS};

	zassert_equal(csp_bind(&sock, BCAST_PORT), CSP_ERR_NONE);
	zassert_equal(csp_listen(&sock, 1), CSP_ERR_NONE, "csp_listen creates the RX queue");

	csp_packet_t *pkt = csp_buffer_get(2);

	zassert_not_null(pkt);
	pkt->data[0] = 0x5AU;
	pkt->data[1] = 0xA5U;
	pkt->length = 2U;
	csp_sendto(CSP_PRIO_NORM, BAC_ADDR_BROADCAST, BCAST_PORT, 0, CSP_O_NONE, pkt);

	csp_packet_t *rx = csp_recvfrom(&sock, 1000);

	zassert_not_null(rx, "a frame to 0x3FFF must reach this node over the CAN loopback");
	zassert_equal(rx->length, 2U);
	zassert_equal(rx->data[0], 0x5AU);
	zassert_equal(rx->data[1], 0xA5U);
	zassert_equal(rx->id.dst, CONFIG_BAC_NODE_ADDRESS, "delivered as addressed to this node");
	csp_buffer_free(rx);
	csp_socket_close(&sock);
}

ZTEST(roci_csp, test_stats_write_nothing_without_all_three_outputs)
{
	uint32_t rx = 7U;
	uint32_t err = 7U;

	bac_csp_get_stats(NULL, &rx, &err);
	zassert_true(rx == 7U && err == 7U);
}

ZTEST(roci_csp, test_broadcast_send_is_refused)
{
	const uint32_t before = can_tx();
	const int free_before = csp_buffer_remaining();

	send_one(BAC_ADDR_BROADCAST);
	zassert_equal(can_tx(), before, "a broadcast must not reach the bus");
	zassert_equal(csp_buffer_remaining(), free_before, "the refused packet must be freed");
}

ZTEST(roci_csp, test_a_node_without_a_redundant_bus_keeps_its_route)
{
	const uint32_t before = can_tx();

	zassert_false(bac_csp_redundant_ready());
	bac_csp_failover();
	send_one(UNICAST_DST);
	zassert_equal(can_tx(), before + 1U, "the primary bus still carries the traffic");
}
