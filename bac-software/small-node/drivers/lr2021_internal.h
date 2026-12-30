/* SPDX-License-Identifier: Apache-2.0 */
#ifndef ROCI_LR2021_INTERNAL_H
#define ROCI_LR2021_INTERNAL_H

#include <zephyr/drivers/spi.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/lora.h>
#include <zephyr/sys/atomic.h>
#include <roci/lr2021.h>
#include "lr20xx_radio_lora.h"

/* These shared fields are used by driver/HAL translation units, not this header. */
// cppcheck-suppress-begin unusedStructMember
struct lr2021_config {
	struct spi_dt_spec spi;
	struct gpio_dt_spec reset, busy, irq;
	uint32_t freq_min, freq_max, tcxo_ticks, tx_timeout_ms;
	uint8_t tcxo_voltage, irq_dio, ramp;
	int8_t tx_power;
	uint8_t pa[5];
	const uint32_t *rf_switch;
	size_t rf_switch_len;
};

struct lr2021_data {
	struct k_sem operation_lock;
	struct k_spinlock fault_lock;
	struct roci_lr2021_fault fault;
	uint16_t commands[ROCI_LR2021_COMMAND_HISTORY];
	uint8_t command_head, command_count, last_command_status, last_reset_status;
	uint32_t last_irq_status;
	bool fault_captured;
	struct gpio_callback irq_cb;
	struct k_sem event;
	atomic_t available;
	bool configured, tx, monitor_reset;
	int64_t configured_at;
	struct lora_modem_config last_config;
	int hal_error;
	roci_lr2021_tx_guard_t guard;
	void *guard_context;
	lr20xx_radio_lora_pkt_params_t packet;
};
// cppcheck-suppress-end unusedStructMember

int lr2021_wait_busy(const struct device *dev);
void lr2021_hold_reset(const struct device *dev);
void lr2021_capture_fault(const struct device *dev);
void lr2021_note_command(const struct device *dev, const uint8_t *command, uint16_t length);

#endif
