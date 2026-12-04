/* SPDX-License-Identifier: Apache-2.0 */
#ifndef ROCI_FORWARD_H
#define ROCI_FORWARD_H
#include <stdint.h>
#include <stdbool.h>

/* These fields are used by the implementation and callers; this header is also
 * checked as a standalone translation unit. */
/* cppcheck-suppress-begin unusedStructMember */
struct roci_forward_status {
	bool ready;
	int error;
	uint32_t queued, delivered, received, retries, duplicates, invalid, backpressure;
	uint32_t radio_errors;
};
/* cppcheck-suppress-end unusedStructMember */

/* Once, after CSP and radio initialization; a failed start transmits nothing. */
int roci_forward_start(void);
/* Snapshot, no radio operation; delivery is acceptance into the peer queue. */
int roci_forward_get_status(struct roci_forward_status *status);
#endif
