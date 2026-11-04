/* SPDX-License-Identifier: Apache-2.0 */

#ifndef ROCI_RADIO_NODE_H
#define ROCI_RADIO_NODE_H

/**
 * Start the radio-node heartbeat and HK responder/publisher, then park the
 * main thread. CSP must already be initialized. A missing radio is non-fatal:
 * bus services stay up and radio status remains unavailable.
 */
void roci_radio_node_run(void);

#endif /* ROCI_RADIO_NODE_H */
