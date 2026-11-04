/* SPDX-License-Identifier: Apache-2.0 */

#ifndef ROCI_SERVICES_RADIO_H
#define ROCI_SERVICES_RADIO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <zephyr/kernel.h>

/** Local service status; not an on-wire telemetry structure. */
struct roci_radio_status {
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	bool available;
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	bool tx_allowed;
	/** Live RF_EN logical value (0/1), or negative errno if unknown. */
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	int rf_en;
};

/**
 * Configure the optional zephyr,user rf-en-gpios as an input. Returns -ENODEV
 * because no radio backend exists yet, or the GPIO configuration error.
 * Call once before starting users of this service. Never drives RF_EN.
 */
int roci_radio_init(void);

/**
 * Read RF_EN: return 0 only if the live input is asserted, -EACCES if low,
 * or the negative read/readiness error. Permission alone does not imply a
 * working radio. Thread context only (the input may be on an I2C expander).
 */
int roci_radio_check_tx_permission(void);

/**
 * Read status. available/tx_allowed are always false until a backend lands.
 * Returns -EINVAL for NULL; otherwise 0, with RF_EN errors in status.rf_en.
 */
int roci_radio_get_status(struct roci_radio_status *status);

/**
 * Send a non-empty payload of at most 255 bytes. Checks live RF permission;
 * returns its error if denied, otherwise -ENODEV (no backend). Never sends.
 * Invalid arguments return -EINVAL or -EMSGSIZE. Thread context only.
 */
int roci_radio_send(const uint8_t *data, size_t length);

/**
 * Receive into a non-empty buffer of any capacity. Returns -ENODEV
 * immediately without modifying the buffer (no backend). A future backend
 * will return a received byte count or negative errno and honor timeout.
 * NULL or zero-capacity buffers return -EINVAL.
 */
int roci_radio_receive(uint8_t *data, size_t capacity, k_timeout_t timeout);

#endif /* ROCI_SERVICES_RADIO_H */
