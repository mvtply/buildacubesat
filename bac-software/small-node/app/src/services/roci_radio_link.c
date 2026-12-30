/* SPDX-License-Identifier: Apache-2.0 */
#include "roci_radio_link.h"

#include <errno.h>
#include <string.h>

#define DATA      1U
#define ACK       2U
#define HELLO     4U
#define HELLO_ACK 8U
#define BUSY      16U

static uint16_t get16(const uint8_t *p)
{
	return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t get32(const uint8_t *p)
{
	return (uint32_t)get16(p) | ((uint32_t)get16(p + 2) << 16);
}

static void put16(uint8_t *p, uint16_t value)
{
	p[0] = (uint8_t)value;
	p[1] = (uint8_t)(value >> 8);
}

static void put32(uint8_t *p, uint32_t value)
{
	put16(p, (uint16_t)value);
	put16(p + 2, (uint16_t)(value >> 16));
}

/* CRC-32/ISO-HDLC over header bytes 0..23 followed by payload, excluding CRC. */
static uint32_t checksum(const uint8_t *frame, size_t length)
{
	uint32_t crc = UINT32_MAX;

	for (size_t i = 0; i < length; i++) {
		if (i >= 24U && i < ROCI_LINK_HEADER_SIZE) {
			continue;
		}
		crc ^= frame[i];
		for (unsigned int bit = 0; bit < 8U; bit++) {
			crc = (crc >> 1) ^ ((crc & 1U) != 0U ? 0xEDB88320U : 0U);
		}
	}
	return ~crc;
}

int roci_link_init(struct roci_link *link, uint32_t session)
{
	if (link == NULL || session == 0U) {
		return -EINVAL;
	}
	memset(link, 0, sizeof(*link));
	link->session = session;
	link->tx_sequence = 1U;
	link->rx_sequence = 1U;
	return 0;
}

int roci_link_submit(struct roci_link *link, const uint8_t *data, size_t length)
{
	if (link == NULL || data == NULL || length == 0U) {
		return -EINVAL;
	}
	if (link->error != 0) {
		return link->error;
	}
	if (length > ROCI_LINK_MESSAGE_MAX) {
		return -EMSGSIZE;
	}
	if (link->tx_count == ROCI_LINK_QUEUE_DEPTH) {
		link->backpressure++;
		return -ENOBUFS;
	}
	struct roci_link_message *message =
		&link->tx[(link->tx_head + link->tx_count) % ROCI_LINK_QUEUE_DEPTH];

	message->length = (uint16_t)length;
	memcpy(message->data, data, length);
	link->tx_count++;
	return 0;
}

int roci_link_receive(struct roci_link *link, uint8_t *data, size_t capacity)
{
	if (link == NULL || data == NULL) {
		return -EINVAL;
	}
	if (link->error != 0) {
		return link->error;
	}
	if (link->rx_count == 0U) {
		return -EAGAIN;
	}
	const struct roci_link_message *message = &link->rx[link->rx_head];
	int length = message->length;

	if (capacity < message->length) {
		return -EMSGSIZE;
	}
	memcpy(data, message->data, message->length);
	link->rx_head = (uint8_t)((link->rx_head + 1U) % ROCI_LINK_QUEUE_DEPTH);
	link->rx_count--;
	return length;
}

static void acknowledge(struct roci_link *link, uint16_t sequence, uint8_t fragment)
{
	if (!link->waiting || sequence != link->tx_sequence || fragment != link->tx_fragment) {
		return;
	}
	link->waiting = false;
	link->attempts = 0U;
	link->tx_fragment++;
	if ((size_t)link->tx_fragment * ROCI_LINK_PAYLOAD_MAX >= link->tx[link->tx_head].length) {
		link->tx_head = (uint8_t)((link->tx_head + 1U) % ROCI_LINK_QUEUE_DEPTH);
		link->tx_count--;
		link->tx_fragment = 0U;
		link->delivered++;
		link->tx_active = false;
		/* Do not alias a delayed frame after sequence wrap in the same session. */
		if (link->tx_sequence == UINT16_MAX) {
			link->error = -EOVERFLOW;
		} else {
			link->tx_sequence++;
		}
	}
}

static int accept_data(struct roci_link *link, const uint8_t *frame)
{
	uint16_t sequence = get16(frame + 12);
	uint8_t fragment = frame[14];
	uint16_t total = get16(frame + 16);

	if ((sequence == link->rx_sequence && fragment < link->rx_fragment) ||
	    (link->rx_sequence > 1U && sequence == link->rx_sequence - 1U)) {
		link->duplicates++;
		link->ack_sequence = sequence;
		link->ack_fragment = fragment;
		link->ack_pending = true;
		link->ack_busy = false;
		return 0;
	}
	if (sequence != link->rx_sequence || fragment != link->rx_fragment ||
	    (fragment != 0U && total != link->partial_total)) {
		return -EPROTO;
	}
	bool last = fragment + 1U == frame[15];

	if (last && link->rx_count == ROCI_LINK_QUEUE_DEPTH) {
		link->backpressure++;
		link->ack_sequence = sequence;
		link->ack_fragment = fragment;
		link->ack_pending = true;
		link->ack_busy = true;
		return -ENOBUFS; /* Report congestion without acknowledging delivery. */
	}
	if (fragment == 0U) {
		link->partial_total = total;
	}
	memcpy(link->partial.data + (size_t)fragment * ROCI_LINK_PAYLOAD_MAX,
	       frame + ROCI_LINK_HEADER_SIZE, frame[18]);
	link->rx_fragment++;
	if (last) {
		struct roci_link_message *message =
			&link->rx[(link->rx_head + link->rx_count) % ROCI_LINK_QUEUE_DEPTH];

		message->length = total;
		memcpy(message->data, link->partial.data, total);
		link->rx_count++;
		link->received++;
		link->rx_fragment = 0U;
		link->rx_sequence++;
	}
	link->ack_sequence = sequence;
	link->ack_fragment = fragment;
	link->ack_pending = true;
	link->ack_busy = false;
	return 0;
}

static bool valid_frame(const uint8_t *frame, size_t length)
{
	if (length < ROCI_LINK_HEADER_SIZE || length > ROCI_LINK_FRAME_MAX || frame[0] != 'R' ||
	    frame[1] != 'L' || frame[2] != 1U || frame[22] != 0U || frame[23] != 0U ||
	    get32(frame + 4) == 0U || length != ROCI_LINK_HEADER_SIZE + frame[18] ||
	    get32(frame + 24) != checksum(frame, length)) {
		return false;
	}
	uint8_t flags = frame[3];
	uint16_t total = get16(frame + 16);

	if (flags == HELLO || flags == HELLO_ACK || flags == ACK || flags == BUSY) {
		if (get16(frame + 12) != 0U || frame[14] != 0U || frame[15] != 0U || total != 0U ||
		    frame[18] != 0U) {
			return false;
		}
	} else if (flags == DATA || flags == (DATA | ACK) || flags == (DATA | BUSY)) {
		if (get16(frame + 12) == 0U || total == 0U || total > ROCI_LINK_MESSAGE_MAX ||
		    frame[15] != (total + ROCI_LINK_PAYLOAD_MAX - 1U) / ROCI_LINK_PAYLOAD_MAX ||
		    frame[14] >= frame[15]) {
			return false;
		}
		size_t offset = (size_t)frame[14] * ROCI_LINK_PAYLOAD_MAX;
		size_t remaining = total - offset;
		size_t payload =
			remaining > ROCI_LINK_PAYLOAD_MAX ? ROCI_LINK_PAYLOAD_MAX : remaining;

		if (frame[18] != payload) {
			return false;
		}
	} else {
		return false;
	}
	return (flags & (ACK | BUSY)) != 0U
		       ? (get16(frame + 20) != 0U &&
			  frame[19] < (ROCI_LINK_MESSAGE_MAX + ROCI_LINK_PAYLOAD_MAX - 1U) /
					      ROCI_LINK_PAYLOAD_MAX)
		       : (frame[19] == 0U && get16(frame + 20) == 0U);
}

int roci_link_input(struct roci_link *link, const uint8_t *frame, size_t length)
{
	if (link == NULL || frame == NULL) {
		return -EINVAL;
	}
	if (link->error != 0) {
		return link->error;
	}
	if (!valid_frame(frame, length)) {
		link->invalid++;
		return -EBADMSG;
	}
	uint32_t source = get32(frame + 4);
	uint32_t destination = get32(frame + 8);
	uint8_t flags = frame[3];

	if (flags == HELLO) {
		if (destination != 0U || source == link->session) {
			return -EPROTO;
		}
		if (link->peer != 0U && link->peer != source) {
			link->error = -ECONNRESET;
			return link->error;
		}
		link->peer = source;
		link->hello_ack = true;
		return 0;
	}
	if (destination != link->session || (link->peer != 0U && link->peer != source)) {
		link->invalid++;
		return -EPROTO;
	}
	if (flags == HELLO_ACK) {
		link->peer = source;
		link->ready = true;
		return 0;
	}
	if (!link->ready || link->peer != source) {
		return -ENOTCONN;
	}
	if ((flags & ACK) != 0U) {
		acknowledge(link, get16(frame + 20), frame[19]);
	}
	if ((flags & BUSY) != 0U && link->waiting && get16(frame + 20) == link->tx_sequence &&
	    frame[19] == link->tx_fragment) {
		link->attempts = 0U;
		link->busy++;
	}
	if ((flags & DATA) != 0U) {
		return accept_data(link, frame);
	}
	return 0;
}

int roci_link_next(struct roci_link *link, uint64_t now_ms, uint8_t *frame, size_t capacity)
{
	if (link == NULL || frame == NULL) {
		return -EINVAL;
	}
	if (capacity < ROCI_LINK_FRAME_MAX) {
		return -EMSGSIZE;
	}
	if (link->error != 0) {
		return link->error;
	}
	memset(frame, 0, ROCI_LINK_HEADER_SIZE);
	frame[0] = 'R';
	frame[1] = 'L';
	frame[2] = 1U;
	put32(frame + 4, link->session);
	put32(frame + 8, link->peer);
	if (link->hello_ack) {
		frame[3] = HELLO_ACK;
		link->hello_ack = false;
	} else if (!link->ready) {
		if (now_ms < link->deadline) {
			return 0;
		}
		if (link->hello_attempts++ == ROCI_LINK_ATTEMPTS) {
			link->error = -ENOTCONN;
			return link->error;
		}
		frame[3] = HELLO;
		put32(frame + 8, 0U);
		link->deadline = now_ms + ROCI_LINK_RETRY_MS;
	} else {
		if (link->ack_pending) {
			frame[3] = link->ack_busy ? BUSY : ACK;
			put16(frame + 20, link->ack_sequence);
			frame[19] = link->ack_fragment;
			link->ack_pending = false;
		}
		if (link->tx_count != 0U && (!link->waiting || now_ms >= link->deadline)) {
			if (link->tx_active &&
			    now_ms - link->tx_started >= ROCI_LINK_MESSAGE_TIMEOUT_MS) {
				link->error = -ETIMEDOUT;
				return link->error;
			}
			if (!link->tx_active) {
				link->tx_started = now_ms;
				link->tx_active = true;
			}
			if (link->attempts == ROCI_LINK_ATTEMPTS) {
				link->error = -ETIMEDOUT;
				return link->error;
			}
			if (link->attempts++ != 0U) {
				link->retries++;
			}
			const struct roci_link_message *message = &link->tx[link->tx_head];
			size_t offset = (size_t)link->tx_fragment * ROCI_LINK_PAYLOAD_MAX;
			size_t remaining = message->length - offset;
			size_t payload = remaining > ROCI_LINK_PAYLOAD_MAX ? ROCI_LINK_PAYLOAD_MAX
									   : remaining;

			frame[3] |= DATA;
			put16(frame + 12, (uint16_t)link->tx_sequence);
			frame[14] = link->tx_fragment;
			frame[15] = (uint8_t)((message->length + ROCI_LINK_PAYLOAD_MAX - 1U) /
					      ROCI_LINK_PAYLOAD_MAX);
			put16(frame + 16, message->length);
			frame[18] = (uint8_t)payload;
			memcpy(frame + ROCI_LINK_HEADER_SIZE, message->data + offset, payload);
			link->waiting = true;
			link->deadline = now_ms + ROCI_LINK_RETRY_MS;
			link->sent++;
		}
		if (frame[3] == 0U) {
			return 0;
		}
	}
	size_t length = ROCI_LINK_HEADER_SIZE + frame[18];

	put32(frame + 24, checksum(frame, length));
	return (int)length;
}
