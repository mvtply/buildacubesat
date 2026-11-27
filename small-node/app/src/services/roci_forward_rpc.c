/* SPDX-License-Identifier: Apache-2.0 */
#include "roci_forward_rpc.h"
#include <errno.h>
#include <string.h>
static uint16_t get_le16(const uint8_t *p)
{
	return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static void put_le16(uint16_t value, uint8_t *p)
{
	p[0] = (uint8_t)value;
	p[1] = (uint8_t)(value >> 8);
}

/* Host RPC is independently acknowledged, so loss of a CSP reply or UART line
 * cannot silently enqueue twice or discard a downlink message. A full queue
 * leaves state->host_last unchanged: the adapter retains and retries that message.
 */
size_t roci_forward_rpc(struct roci_forward_rpc *state, struct roci_link *link,
			const uint8_t *input, size_t length, uint8_t *output, size_t capacity)
{
	int error = 0;

	if (state == NULL || link == NULL || input == NULL || output == NULL ||
	    capacity < ROCI_FORWARD_RESPONSE_MAX || length < 5U ||
	    input[4] > ROCI_FORWARD_HOST_MAX || length != (size_t)input[4] + 5U) {
		return 0U;
	}
	uint16_t sequence = get_le16(input);
	uint16_t acknowledgement = get_le16(input + 2);

	bool next = state->host_last != UINT16_MAX && sequence == (uint16_t)(state->host_last + 1U);

	if (input[4] != 0U && !next && (sequence == 0U || sequence != state->host_last)) {
		error = state->host_last == UINT16_MAX ? -EOVERFLOW : -EPROTO;
	}
	if (acknowledgement > state->host_out) {
		error = -EPROTO;
	}
	if (link->error != 0) {
		error = link->error;
	}

	if (error == 0) {
		if (state->pending_length > 0 && acknowledgement == state->host_out) {
			state->pending_length = 0;
		}
		if (input[4] != 0U && next) {
			int result = roci_link_submit(link, input + 5, input[4]);

			if (result == 0) {
				state->host_last = sequence;
			} else if (result != -ENOBUFS) {
				error = result;
			}
		}
		if (state->pending_length == 0 && state->host_out == UINT16_MAX &&
		    link->rx_count != 0U) {
			link->error = -EOVERFLOW;
		}
		if (state->pending_length == 0 && link->error == 0) {
			int result =
				roci_link_receive(link, state->pending, sizeof(state->pending));

			if (result > 0) {
				state->pending_length = result;
				state->host_out++;
			} else if (result != -EAGAIN) {
				error = result;
			}
		}
	}
	if (link->error != 0) {
		error = link->error;
	}
	put_le16(state->host_last, output);
	put_le16(state->host_out, output + 2);
	output[4] = (uint8_t)state->pending_length;
	put_le16((uint16_t)(int16_t)error, output + 5);
	if (state->pending_length > 0) {
		memcpy(output + 7, state->pending, (size_t)state->pending_length);
	}
	size_t result = (size_t)state->pending_length + 7U;

	return result;
}
