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
	/** Local service counters, not a wire-format extension. */
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	uint32_t tx_packets;
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	uint32_t rx_packets;
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	uint32_t errors;
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	int last_error;
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	int16_t last_rssi;
	/* cppcheck-suppress unusedStructMember ; set by service, read by callers */
	int8_t last_snr;
};

/**
 * Configure zephyr,user rf-en-gpios as an input and attach the optional lora0
 * backend. Returns 0 if the backend is ready, otherwise -ENODEV or a GPIO error.
 * Without CONFIG_ROCI_RADIO_LORA_BACKEND this retains the foundation behavior.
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
 * Read local status and counters. Counters cover operations reaching the backend.
 * Returns -EINVAL for NULL, -EBUSY during an active operation, otherwise 0.
 * RF_EN errors are returned in status.rf_en. No wire telemetry layout changes.
 */
int roci_radio_get_status(struct roci_radio_status *status);

/**
 * Send a non-empty payload of at most 255 bytes. Checks live RF permission;
 * returns its error if denied. With a backend, blocks until completion/error;
 * otherwise returns -ENODEV. Invalid arguments return -EINVAL or -EMSGSIZE.
 * Overlapping operations return -EBUSY. Thread context only.
 */
int roci_radio_send(const uint8_t *data, size_t length);

/**
 * Receive into a non-empty buffer of any capacity (LoRa packets max 255 bytes).
 * Returns a byte count or negative errno. Without a backend returns -ENODEV.
 * The caller's buffer remains unchanged on failure, including timeout/oversize.
 * NULL or zero-capacity buffers return -EINVAL.
 */
int roci_radio_receive(uint8_t *data, size_t capacity, k_timeout_t timeout);

#endif /* ROCI_SERVICES_RADIO_H */
