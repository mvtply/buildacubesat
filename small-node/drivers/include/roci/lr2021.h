/* SPDX-License-Identifier: Apache-2.0 */
#ifndef ROCI_LR2021_H
#define ROCI_LR2021_H

#include <zephyr/device.h>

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
