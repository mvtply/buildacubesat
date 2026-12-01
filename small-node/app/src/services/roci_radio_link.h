/* SPDX-License-Identifier: Apache-2.0 */
#ifndef ROCI_RADIO_LINK_H
#define ROCI_RADIO_LINK_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define ROCI_LINK_MESSAGE_TIMEOUT_MS 30000U

/* Experimental point-to-point transport, not a BAC flight wire allocation.
 * One owner at a time; the caller supplies locking and monotonic milliseconds.
 * A session ID must be nonzero and change on every endpoint restart.
 */
/* One complete message must fit the stream consumer's one-byte host length.
 * Share this limit with the RPC so no acknowledged message can wedge its queue.
 */
#define ROCI_LINK_MESSAGE_MAX 200U
#define ROCI_LINK_PAYLOAD_MAX 192U
#define ROCI_LINK_HEADER_SIZE 28U
#define ROCI_LINK_FRAME_MAX   (ROCI_LINK_HEADER_SIZE + ROCI_LINK_PAYLOAD_MAX)
#define ROCI_LINK_QUEUE_DEPTH 4U
#define ROCI_LINK_RETRY_MS    500U
#define ROCI_LINK_ATTEMPTS    8U

/* cppcheck-suppress-begin unusedStructMember ; header is also checked as a standalone TU;
 * implementation and callers use these fields. */
struct roci_link_message {
	uint16_t length;
	uint8_t data[ROCI_LINK_MESSAGE_MAX];
};

struct roci_link {
	struct roci_link_message tx[ROCI_LINK_QUEUE_DEPTH];
	struct roci_link_message rx[ROCI_LINK_QUEUE_DEPTH];
	struct roci_link_message partial;
	uint32_t session;
	uint32_t peer;
	uint64_t deadline;
	uint64_t tx_started;
	uint32_t tx_sequence;
	uint32_t rx_sequence;
	uint16_t ack_sequence;
	uint16_t partial_total;
	uint8_t tx_head, tx_count, rx_head, rx_count;
	uint8_t tx_fragment, rx_fragment, ack_fragment;
	uint8_t attempts, hello_attempts;
	bool ready, waiting, ack_pending, ack_busy, hello_ack, tx_active;
	int error;
	uint32_t sent, delivered, received, retries, duplicates, invalid, backpressure, busy;
};

/* cppcheck-suppress-end unusedStructMember */

int roci_link_init(struct roci_link *link, uint32_t session);
/* Enqueue a complete message, or return -ENOBUFS without accepting any bytes. */
int roci_link_submit(struct roci_link *link, const uint8_t *data, size_t length);
/* Dequeue one complete message. Short buffers leave it queued (-EMSGSIZE). */
int roci_link_receive(struct roci_link *link, uint8_t *data, size_t capacity);
/* Produce the next frame, 0 if idle, or a negative terminal session error.
 * An emitted frame counts as an attempt: call only when TX is permitted.
 * Delivery means acknowledged into the peer's bounded queue, not executed.
 */
int roci_link_next(struct roci_link *link, uint64_t now_ms, uint8_t *frame, size_t capacity);
int roci_link_input(struct roci_link *link, const uint8_t *frame, size_t length);

#endif
