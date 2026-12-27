/* SPDX-License-Identifier: Apache-2.0 */
#include "lr2021_internal.h"
#include "lr20xx_hal.h"

#include <errno.h>

/* Explicit zeros are required: floating/unspecified MOSI bytes can be commands. */
static const uint8_t zeros[256];

void lr2021_note_command(const struct device *dev, const uint8_t *command, uint16_t length)
{
	struct lr2021_data *data = dev->data;

	if (command == NULL || length < 2U || data->fault_captured) {
		return;
	}
	data->commands[data->command_head] = ((uint16_t)command[0] << 8) | command[1];
	data->command_head = (data->command_head + 1U) % ROCI_LR2021_COMMAND_HISTORY;
	if (data->command_count < ROCI_LR2021_COMMAND_HISTORY) {
		data->command_count++;
	}
}

int lr2021_wait_busy(const struct device *dev)
{
	const struct lr2021_config *cfg = dev->config;
	int64_t end = k_uptime_get() + 100;

	do {
		int busy = gpio_pin_get_dt(&cfg->busy);

		if (busy <= 0) {
			return busy;
		}
		k_sleep(K_MSEC(1));
	} while (k_uptime_get() < end);
	return -ETIMEDOUT;
}

void lr2021_hold_reset(const struct device *dev)
{
	const struct lr2021_config *cfg = dev->config;
	struct lr2021_data *data = dev->data;

	lr2021_capture_fault(dev);
	(void)gpio_pin_set_dt(&cfg->reset, 1);
	atomic_clear(&data->available);
	data->configured = false;
}

static lr20xx_hal_status_t result(const struct device *dev, int ret)
{
	struct lr2021_data *data = dev->data;

	if (ret != 0) {
		data->hal_error = ret;
	}
	return ret == 0 ? LR20XX_HAL_STATUS_OK : LR20XX_HAL_STATUS_ERROR;
}

static int transfer(const struct device *dev, const struct spi_buf_set *tx,
		    const struct spi_buf_set *rx)
{
	const struct lr2021_config *cfg = dev->config;
	int ret = lr2021_wait_busy(dev);

	return ret == 0 ? spi_transceive_dt(&cfg->spi, tx, rx) : ret;
}

lr20xx_hal_status_t lr20xx_hal_reset(const void *context)
{
	const struct device *dev = context;
	const struct lr2021_config *cfg = dev->config;
	struct lr2021_data *data = dev->data;

	data->fault_captured = false;
	data->command_head = data->command_count = 0;
	data->last_irq_status = 0;
	data->last_command_status = data->last_reset_status = 0;
	int ret = gpio_pin_set_dt(&cfg->reset, 1);

	if (ret == 0) {
		k_sleep(K_MSEC(1));
		ret = gpio_pin_set_dt(&cfg->reset, 0);
	}
	if (ret == 0) {
		k_sleep(K_MSEC(1));
		ret = lr2021_wait_busy(dev);
	}
	return result(dev, ret);
}

lr20xx_hal_status_t lr20xx_hal_wakeup(const void *context)
{
	/* This driver never enters sleep. A reset must be followed by PRAM reload. */
	return result(context, -ENOTSUP);
}

lr20xx_hal_status_t lr20xx_hal_write(const void *context, const uint8_t *command,
				     uint16_t command_length, const uint8_t *bytes, uint16_t length)
{
	struct spi_buf buffers[] = {{.buf = (void *)command, .len = command_length},
				    {.buf = (void *)bytes, .len = length}};
	struct spi_buf_set tx = {.buffers = buffers, .count = ARRAY_SIZE(buffers)};

	if (command == NULL || (length != 0U && bytes == NULL)) {
		return result(context, -EINVAL);
	}
	lr2021_note_command(context, command, command_length);
	return result(context, transfer(context, &tx, NULL));
}

lr20xx_hal_status_t lr20xx_hal_read(const void *context, const uint8_t *command,
				    uint16_t command_length, uint8_t *bytes, uint16_t length)
{
	/* The pinned lr20xx_hal.h describes one dummy byte, but LR2021 devkit reads
	 * place Stat1 and Stat2 before the response payload. The pinned library's
	 * lr20xx_system_get_status() also reads them at data[0] and data[1] through
	 * lr20xx_hal_direct_read(). Discard both status bytes here.
	 */
	struct spi_buf tx_buffers[] = {{.buf = (void *)zeros, .len = 2},
				       {.buf = (void *)zeros, .len = length}};
	struct spi_buf rx_buffers[] = {{.buf = NULL, .len = 2}, {.buf = bytes, .len = length}};
	struct spi_buf_set tx = {.buffers = tx_buffers, .count = ARRAY_SIZE(tx_buffers)};
	struct spi_buf_set rx = {.buffers = rx_buffers, .count = ARRAY_SIZE(rx_buffers)};

	if (bytes == NULL || length > sizeof(zeros)) {
		return result(context, -EINVAL);
	}
	/* Two separate NSS transactions, with a BUSY wait between them. */
	if (lr20xx_hal_write(context, command, command_length, NULL, 0) != LR20XX_HAL_STATUS_OK) {
		return LR20XX_HAL_STATUS_ERROR;
	}
	return result(context, transfer(context, &tx, &rx));
}

lr20xx_hal_status_t lr20xx_hal_direct_read(const void *context, uint8_t *bytes, uint16_t length)
{
	struct spi_buf tx_buf = {.buf = (void *)zeros, .len = length};
	struct spi_buf rx_buf = {.buf = bytes, .len = length};
	struct spi_buf_set tx = {.buffers = &tx_buf, .count = 1};
	struct spi_buf_set rx = {.buffers = &rx_buf, .count = 1};

	if (bytes == NULL || length > sizeof(zeros)) {
		return result(context, -EINVAL);
	}
	return result(context, transfer(context, &tx, &rx));
}

lr20xx_hal_status_t lr20xx_hal_direct_read_fifo(const void *context, const uint8_t *command,
						uint16_t command_length, uint8_t *bytes,
						uint16_t length)
{
	struct spi_buf tx_buf[] = {{.buf = (void *)command, .len = command_length},
				   {.buf = (void *)zeros, .len = length}};
	struct spi_buf rx_buf[] = {{.buf = NULL, .len = command_length},
				   {.buf = bytes, .len = length}};
	struct spi_buf_set tx = {.buffers = tx_buf, .count = ARRAY_SIZE(tx_buf)};
	struct spi_buf_set rx = {.buffers = rx_buf, .count = ARRAY_SIZE(rx_buf)};

	lr2021_note_command(context, command, command_length);
	if (command == NULL || bytes == NULL || length > sizeof(zeros)) {
		return result(context, -EINVAL);
	}
	return result(context, transfer(context, &tx, &rx));
}
