/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_CSP_SETUP_H
#define BAC_CSP_SETUP_H

#include <stdbool.h>
#include <stdint.h>

#include <csp/csp.h>

/**
 * Initialize libcsp with the CAN interface and start the router task. On
 * boards with a `can-redundant` alias the redundant bus is also opened in
 * standby for failover.
 *
 * @return 0 on success, negative errno on failure.
 */
int bac_csp_init(void);

/**
 * Switch the default CSP route to the redundant CAN bus after a primary-bus
 * failure. One-way and idempotent. No-op on boards without a redundant bus or
 * if the redundant interface failed to open. Needs on-bus (T6) validation.
 */
void bac_csp_failover(void);

/**
 * Report whether the redundant CAN interface came up during
 * `bac_csp_init`. False on boards without a redundant bus, and false if
 * the interface failed to open. Callers use this to surface a lost
 * failover path as an anomaly instead of letting it pass as a boot warning.
 */
bool bac_csp_redundant_ready(void);

/**
 * Read the active CAN interface CSP counters: successfully sent and received
 * packets, and the sum of tx + rx errors. Outputs are zeroed if no interface
 * is up.
 */
void bac_csp_get_stats(uint32_t *tx, uint32_t *rx, uint32_t *err);

/** Send on a connection, refusing the CFP2 broadcast address; consumes the packet either way. */
void roci_csp_send(csp_conn_t *conn, csp_packet_t *packet);

#endif /* BAC_CSP_SETUP_H */
