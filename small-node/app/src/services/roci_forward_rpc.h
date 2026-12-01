/* SPDX-License-Identifier: Apache-2.0 */
#ifndef ROCI_FORWARD_RPC_H
#define ROCI_FORWARD_RPC_H
#include "roci_radio_link.h"

#define ROCI_FORWARD_HOST_MAX     ROCI_LINK_MESSAGE_MAX
#define ROCI_FORWARD_REQUEST_MAX  (ROCI_FORWARD_HOST_MAX + 5U)
#define ROCI_FORWARD_RESPONSE_MAX (ROCI_FORWARD_HOST_MAX + 7U)

_Static_assert(ROCI_FORWARD_HOST_MAX <= UINT8_MAX, "Host length must fit its wire field");

/* One stream client per endpoint. All calls are serialized by the caller.
 * Request: LE16 sequence, LE16 receive ACK, U8 length, bytes.
 * Reply: LE16 accepted sequence, LE16 outgoing sequence, U8 length,
 *        LE16 signed errno, bytes. Queue acceptance is not RF delivery.
 * Sequences never wrap: restart both endpoints before exhausting 65535.
 */
/* These fields are used by the implementation and callers; this header is also
 * checked as a standalone translation unit. */
/* cppcheck-suppress-begin unusedStructMember */
struct roci_forward_rpc {
	uint16_t host_last, host_out;
	uint8_t pending[ROCI_FORWARD_HOST_MAX];
	int pending_length;
};
/* cppcheck-suppress-end unusedStructMember */

/* Invalid lengths/capacity return zero without changing state or output. */
size_t roci_forward_rpc(struct roci_forward_rpc *state, struct roci_link *link,
			const uint8_t *input, size_t length, uint8_t *output, size_t capacity);
#endif
