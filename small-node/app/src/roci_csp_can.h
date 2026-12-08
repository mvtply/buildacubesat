/* SPDX-License-Identifier: Apache-2.0 */

#ifndef ROCI_CSP_CAN_H
#define ROCI_CSP_CAN_H

#include <stdint.h>

#include <zephyr/device.h>

#include <csp/csp_types.h>

/**
 * Open a CSP CAN interface as csp_can_open_and_add_interface() does, except
 * that sending a frame waits at most CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS for it
 * to complete and then fails with CSP_ERR_TIMEDOUT. The frame stays in its
 * mailbox and goes out once the bus acknowledges again.
 *
 * @return CSP_ERR_NONE, the error of the libcsp open, or CSP_ERR_NOMEM when
 *         every interface slot is taken.
 */
int roci_csp_can_open(const struct device *dev, const char *name, uint16_t addr, uint32_t bitrate,
		      uint16_t filter_addr, uint16_t filter_mask, csp_iface_t **iface);

#endif /* ROCI_CSP_CAN_H */
