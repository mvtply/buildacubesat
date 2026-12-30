/* SPDX-License-Identifier: Apache-2.0 */
#include "roci_forward_rpc.h"
#include <assert.h>
#include <errno.h>
#include <string.h>

static struct roci_link link;
static struct roci_forward_rpc host;
static uint8_t response[ROCI_FORWARD_RESPONSE_MAX];

static size_t exchange(uint16_t sequence, uint16_t acknowledgement, uint8_t length)
{
	uint8_t request[ROCI_FORWARD_REQUEST_MAX] = {0};

	request[0] = (uint8_t)sequence;
	request[1] = (uint8_t)(sequence >> 8);
	request[2] = (uint8_t)acknowledgement;
	request[3] = (uint8_t)(acknowledgement >> 8);
	request[4] = length;
	return roci_forward_rpc(&host, &link, request, (size_t)length + 5U, response,
				sizeof(response));
}

int main(void)
{
	assert(roci_link_init(&link, 7) == 0);
	/* Sequence zero is reserved for empty initial polls, never a payload. */
	assert(exchange(0, 0, 1) == 7);
	assert(response[5] == (uint8_t)(uint16_t)(int16_t)-EPROTO);
	assert(host.host_last == 0 && link.tx_count == 0);
	/* Lost replies and repeated polls do not enqueue twice. */
	assert(exchange(1, 0, 200) == 7);
	assert(host.host_last == 1 && link.tx_count == 1);
	assert(exchange(1, 0, 200) == 7);
	assert(link.tx_count == 1);
	assert(exchange(3, 0, 1) == 7);
	assert(response[5] == (uint8_t)(uint16_t)(int16_t)-EPROTO);
	assert(host.host_last == 1 && link.tx_count == 1);
	for (uint16_t i = 2; i <= ROCI_LINK_QUEUE_DEPTH; i++) {
		assert(exchange(i, 0, 1) == 7);
	}
	assert(exchange(5, 0, 1) == 7);
	assert(host.host_last == 4 && link.tx_count == ROCI_LINK_QUEUE_DEPTH);
	/* No radio ACK is fabricated by host queue acceptance. */
	assert(link.delivered == 0);
	/* A delivered uplink remains pending until its precise host ACK arrives. */
	link.rx_count = 1;
	link.rx[0].length = 3;
	memcpy(link.rx[0].data, "abc", 3);
	assert(exchange(4, 0, 0) == 10);
	assert(host.host_out == 1 && host.pending_length == 3);
	assert(memcmp(response + 7, "abc", 3) == 0);
	assert(exchange(4, 2, 0) == 10);
	assert(response[5] == (uint8_t)(uint16_t)(int16_t)-EPROTO);
	assert(host.pending_length == 3);
	/* An invalid TX sequence cannot ACK away the queued uplink. */
	assert(exchange(8, 1, 1) == 10);
	assert(response[5] == (uint8_t)(uint16_t)(int16_t)-EPROTO);
	assert(host.pending_length == 3);
	assert(exchange(4, 0, 0) == 10);
	assert(exchange(4, 1, 0) == 7);
	assert(host.pending_length == 0);
	/* Malformed requests and insufficient output space change nothing. */
	struct roci_forward_rpc saved = host;
	uint8_t malformed[] = {1, 0, 0, 0, 1};
	memset(response, 0x5a, sizeof(response));
	assert(roci_forward_rpc(&host, &link, malformed, sizeof(malformed), response,
				sizeof(response)) == 0);
	assert(roci_forward_rpc(&host, &link, malformed, sizeof(malformed), response, 1) == 0);
	assert(memcmp(&host, &saved, sizeof(host)) == 0 && response[0] == 0x5a);
	/* Terminal radio failures reach the client; queued data is not accepted. */
	link.error = -ETIMEDOUT;
	assert(exchange(5, 1, 1) == 7);
	assert(host.host_last == 4);
	assert(response[5] == (uint8_t)(uint16_t)(int16_t)-ETIMEDOUT);
	/* Exhaustion must not alias sequence zero into another message. */
	link.error = 0;
	host.host_last = UINT16_MAX;
	assert(exchange(0, 1, 1) == 7);
	assert(response[5] == (uint8_t)(uint16_t)(int16_t)-EOVERFLOW);
	assert(host.host_last == UINT16_MAX && link.tx_count == ROCI_LINK_QUEUE_DEPTH);
	/* RX host sequence exhaustion fails before consuming another queued message. */
	host.host_out = UINT16_MAX;
	host.pending_length = 0;
	link.rx_count = 1;
	link.rx[link.rx_head].length = 1;
	assert(exchange(UINT16_MAX, UINT16_MAX, 0) == 7);
	assert(response[5] == (uint8_t)(uint16_t)(int16_t)-EOVERFLOW);
	assert(link.rx_count == 1);
	/* The largest message the link accepts always fits a host response. */
	assert(roci_link_init(&link, 7) == 0);
	memset(&host, 0, sizeof(host));
	link.rx_count = 1;
	link.rx[0].length = ROCI_LINK_MESSAGE_MAX;
	memset(link.rx[0].data, 0xa5, ROCI_LINK_MESSAGE_MAX);
	assert(exchange(0, 0, 0) == ROCI_FORWARD_RESPONSE_MAX);
	assert(response[4] == ROCI_FORWARD_HOST_MAX && response[5] == 0 && response[6] == 0);
	assert(host.pending_length == ROCI_FORWARD_HOST_MAX && link.rx_count == 0);
	assert(memcmp(response + 7, link.rx[0].data, ROCI_FORWARD_HOST_MAX) == 0);
	assert(exchange(0, 1, 0) == 7 && host.pending_length == 0);
	return 0;
}
