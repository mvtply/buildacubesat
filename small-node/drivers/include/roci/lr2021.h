/* SPDX-License-Identifier: Apache-2.0 */
#ifndef ROCI_LR2021_H
#define ROCI_LR2021_H

#include <zephyr/device.h>

#define ROCI_LR2021_COMMAND_HISTORY 8U

/** Local diagnostic snapshot, not an on-wire telemetry format. */
/* cppcheck-suppress-begin unusedStructMember */
struct roci_lr2021_fault {
	uint32_t count;
	uint32_t irq_status;
	int transport_error;
	int errors_read_result;
	uint16_t radio_errors;
	uint16_t commands[ROCI_LR2021_COMMAND_HISTORY];
	uint8_t command_count;
	uint8_t command_status;
	uint8_t reset_status;
};
/* cppcheck-suppress-end unusedStructMember */

/** Copy the last fatal snapshot without accessing SPI or waiting for RX/TX.
 * count == 0 means no captured fault. Retained across explicit recovery; the
 * first fault in the next recovery attempt replaces it. Thread context only.
 */
int roci_lr2021_get_fault(const struct device *dev, struct roci_lr2021_fault *fault);

/** Thread-context callback: 0 permits TX; every other result denies it.
 * Must not call the LoRa API or change the guard. Checked before TX and
 * throughout synchronous TX. Without a guard the driver refuses all TX.
 */
typedef int (*roci_lr2021_tx_guard_t)(void *context);
int roci_lr2021_set_tx_guard(const struct device *dev, roci_lr2021_tx_guard_t guard, void *context);
/** Device initialization or recovery failure makes this false. */
bool roci_lr2021_available(const struct device *dev);

/** One synchronous runtime reset/PRAM reload, preserving the TX guard.
 * Requires a successfully initialized device; failure keeps reset asserted.
 * No automatic retries. Configuration must be reapplied before TX/RX.
 */
int roci_lr2021_recover(const struct device *dev);

#endif
