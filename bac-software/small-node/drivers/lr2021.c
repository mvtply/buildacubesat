/* SPDX-License-Identifier: Apache-2.0 */
#define DT_DRV_COMPAT bac_lr2021

#include "lr2021_internal.h"
#include "lr20xx_system.h"
#include "lr20xx_hal.h"
#include "lr20xx_pram_load.h"
#include "lr20xx_radio_common.h"
#include "lr20xx_radio_fifo.h"
#include "lr20xx_workarounds.h"

#include <errno.h>
#include <string.h>

#define RADIO_IRQS                                                                                 \
	(LR20XX_SYSTEM_IRQ_TX_DONE | LR20XX_SYSTEM_IRQ_RX_DONE | LR20XX_SYSTEM_IRQ_TIMEOUT |       \
	 LR20XX_SYSTEM_IRQ_CRC_ERROR | LR20XX_SYSTEM_IRQ_LORA_HEADER_ERROR |                       \
	 LR20XX_SYSTEM_IRQ_ERROR | LR20XX_SYSTEM_IRQ_CMD_ERROR)

static int vendor_result(const struct device *dev, lr20xx_status_t status)
{
	const struct lr2021_data *data = dev->data;

	return status == LR20XX_STATUS_OK ? 0 : (data->hal_error != 0 ? data->hal_error : -EIO);
}

int roci_lr2021_get_fault(const struct device *dev, struct roci_lr2021_fault *fault)
{
	if (dev == NULL || fault == NULL) {
		return -EINVAL;
	}
	if (k_is_in_isr()) {
		return -EWOULDBLOCK;
	}
	struct lr2021_data *data = dev->data;
	k_spinlock_key_t key = k_spin_lock(&data->fault_lock);

	*fault = data->fault;
	k_spin_unlock(&data->fault_lock, key);
	return 0;
}

/* Called under operation_lock, or during single-threaded device init. */
void lr2021_capture_fault(const struct device *dev)
{
	struct lr2021_data *data = dev->data;
	struct roci_lr2021_fault fault = {0};
	lr20xx_system_errors_t errors = 0;

	if (data->fault_captured) {
		return;
	}
	data->fault_captured = true;
	fault.irq_status = data->last_irq_status;
	fault.command_status = data->last_command_status;
	fault.reset_status = data->last_reset_status;
	fault.transport_error = data->hal_error;
	fault.command_count = data->command_count;
	for (uint8_t n = 0; n < fault.command_count; ++n) {
		unsigned index = (data->command_head + ROCI_LR2021_COMMAND_HISTORY -
				  data->command_count + n) %
				 ROCI_LR2021_COMMAND_HISTORY;

		fault.commands[n] = data->commands[index];
	}
	/* A failed BUSY/SPI transfer makes another read untrustworthy. Otherwise
	 * make one bounded attempt before reset destroys the error register. */
	fault.errors_read_result = data->hal_error;
	if (fault.errors_read_result == 0) {
		fault.errors_read_result =
			vendor_result(dev, lr20xx_system_get_errors(dev, &errors));
	}
	fault.radio_errors = errors;
	k_spinlock_key_t key = k_spin_lock(&data->fault_lock);

	fault.count = data->fault.count + 1U;
	data->fault = fault;
	k_spin_unlock(&data->fault_lock, key);
}

static void irq_event(const struct device *port, struct gpio_callback *cb, uint32_t pins)
{
	struct lr2021_data *data = CONTAINER_OF(cb, struct lr2021_data, irq_cb);

	ARG_UNUSED(port);
	ARG_UNUSED(pins);
	k_sem_give(&data->event);
}

bool roci_lr2021_available(const struct device *dev)
{
	struct lr2021_data *data = dev->data;

	return device_is_ready(dev) && atomic_get(&data->available) != 0;
}

int roci_lr2021_set_tx_guard(const struct device *dev, roci_lr2021_tx_guard_t guard, void *context)
{
	struct lr2021_data *data = dev->data;

	if (k_is_in_isr()) {
		return -EWOULDBLOCK;
	}
	if (!roci_lr2021_available(dev)) {
		return -ENODEV;
	}
	if (k_sem_take(&data->operation_lock, K_NO_WAIT) != 0) {
		return -EBUSY;
	}
	data->guard = guard;
	data->guard_context = context;
	k_sem_give(&data->operation_lock);
	return 0;
}

static int permission(struct lr2021_data *data)
{
	return data->guard == NULL ? -EACCES : data->guard(data->guard_context);
}

static int command_status(const struct device *dev)
{
	struct lr2021_data *data = dev->data;
	lr20xx_system_stat1_t status = {0};
	lr20xx_system_stat2_t status2 = {0};
	lr20xx_system_irq_mask_t flags = 0;
	int ret = vendor_result(dev, lr20xx_system_get_status(dev, &status, &status2, &flags));

	if (ret == 0) {
		data->last_command_status = status.command_status;
		data->last_reset_status = status2.reset_status;
		data->last_irq_status = flags;
	}
	if (ret == 0 && data->monitor_reset &&
	    status2.reset_status != LR20XX_SYSTEM_RESET_STATUS_CLEARED) {
		/* PRAM and RF state may be lost: never reuse or silently reconfigure. */
		lr2021_hold_reset(dev);
		return -EIO;
	}
	if (ret == 0 && (status.command_status == LR20XX_SYSTEM_CMD_STATUS_FAIL ||
			 status.command_status == LR20XX_SYSTEM_CMD_STATUS_PERR ||
			 (flags & (LR20XX_SYSTEM_IRQ_ERROR | LR20XX_SYSTEM_IRQ_CMD_ERROR)) != 0U)) {
		ret = -EIO;
	}
	return ret;
}

/* Caller holds operation_lock; failure to stop by command asserts hardware reset. */
static int stop_operation(const struct device *dev, int outcome)
{
	const struct lr2021_data *data = dev->data;

	if (atomic_get(&data->available) == 0) {
		return outcome != 0 ? outcome : -ENODEV;
	}
	int ret = vendor_result(dev,
				lr20xx_system_set_standby_mode(dev, LR20XX_SYSTEM_STANDBY_MODE_RC));

	if (ret == 0) {
		ret = command_status(dev);
	}
	if (ret != 0) {
		lr2021_hold_reset(dev);
	}
	return ret != 0 ? ret : outcome;
}

static int await_operation(const struct device *dev, bool tx, k_timeout_t timeout)
{
	struct lr2021_data *data = dev->data;
	k_timepoint_t deadline = sys_timepoint_calc(timeout);

	while (!sys_timepoint_expired(deadline)) {
		lr20xx_system_irq_mask_t flags = 0;
		int ret;

		if (tx && permission(data) != 0) {
			return -ECANCELED;
		}
		ret = vendor_result(dev, lr20xx_system_get_and_clear_irq_status(dev, &flags));
		if (ret != 0) {
			return ret;
		}
		if ((flags & (LR20XX_SYSTEM_IRQ_ERROR | LR20XX_SYSTEM_IRQ_CMD_ERROR)) != 0U) {
			data->last_irq_status = flags;
			lr2021_hold_reset(dev);
			return -EIO;
		}
		if ((flags & (LR20XX_SYSTEM_IRQ_CRC_ERROR | LR20XX_SYSTEM_IRQ_LORA_HEADER_ERROR)) !=
		    0U) {
			return -EBADMSG;
		}
		if ((flags & (tx ? LR20XX_SYSTEM_IRQ_TX_DONE : LR20XX_SYSTEM_IRQ_RX_DONE)) != 0U) {
			return 0;
		}
		if ((flags & LR20XX_SYSTEM_IRQ_TIMEOUT) != 0U) {
			return -ETIMEDOUT;
		}
		(void)k_sem_take(&data->event, K_MSEC(10));
	}
	return -ETIMEDOUT;
}

static int enter(const struct device *dev)
{
	struct lr2021_data *data = dev->data;

	if (k_is_in_isr()) {
		return -EWOULDBLOCK;
	}
	if (!roci_lr2021_available(dev)) {
		return -ENODEV;
	}
	if (k_sem_take(&data->operation_lock, K_NO_WAIT) != 0) {
		return -EBUSY;
	}
	data->hal_error = 0;
	k_sem_reset(&data->event);
	int ret = command_status(dev);

	if (ret != 0) {
		lr2021_hold_reset(dev);
		k_sem_give(&data->operation_lock);
		return ret;
	}
	return 0;
}

/* Compare fields, not struct padding. Direction is a software operation choice. */
static bool same_config(const struct lora_modem_config *a, const struct lora_modem_config *b)
{
	return a->frequency == b->frequency && a->bandwidth == b->bandwidth &&
	       a->datarate == b->datarate && a->coding_rate == b->coding_rate &&
	       a->preamble_len == b->preamble_len && a->tx_power == b->tx_power &&
	       a->iq_inverted == b->iq_inverted && a->public_network == b->public_network;
}

static int configure(const struct device *dev, struct lora_modem_config *config)
{
	const struct lr2021_config *cfg = dev->config;
	struct lr2021_data *data = dev->data;
	lr20xx_radio_lora_mod_params_t mod = {0};
	lr20xx_radio_common_front_end_calibration_value_t calibration;
	int ret;

	if (config == NULL || config->frequency < cfg->freq_min ||
	    config->frequency > cfg->freq_max || config->datarate < SF_7 ||
	    config->datarate > SF_12 || config->preamble_len < 6U || config->coding_rate < CR_4_5 ||
	    config->coding_rate > CR_4_8) {
		return -EINVAL;
	}
	switch (config->bandwidth) {
	case BW_125_KHZ:
		mod.bw = LR20XX_RADIO_LORA_BW_125;
		break;
	case BW_250_KHZ:
		mod.bw = LR20XX_RADIO_LORA_BW_250;
		break;
	case BW_500_KHZ:
		mod.bw = LR20XX_RADIO_LORA_BW_500;
		break;
	default:
		return -EINVAL;
	}
	if (config->tx_power != cfg->tx_power) {
		return -ENOTSUP; /* One explicit module-validated PA/power point. */
	}
	ret = enter(dev);
	if (ret != 0) {
		return ret;
	}
	if (data->configured && CONFIG_ROCI_LR2021_CONFIG_CACHE_MAX_AGE_MS > 0 &&
	    k_uptime_get() - data->configured_at < CONFIG_ROCI_LR2021_CONFIG_CACHE_MAX_AGE_MS &&
	    same_config(&data->last_config, config)) {
		/* TX changes the payload length. Restore the RX/configuration default. */
		if (data->packet.pld_len_in_bytes != 255) {
			data->packet.pld_len_in_bytes = 255;
			ret = vendor_result(
				dev, lr20xx_radio_lora_set_packet_params(dev, &data->packet));
			if (ret == 0) {
				ret = command_status(dev);
			}
		}
		if (ret == 0) {
			data->tx = config->tx;
		} else {
			data->configured = false;
			(void)stop_operation(dev, ret);
		}
		k_sem_give(&data->operation_lock);
		return ret;
	}
	data->configured = false;
	data->tx = config->tx;
	mod.sf = (lr20xx_radio_lora_sf_t)config->datarate;
	mod.cr = (lr20xx_radio_lora_cr_t)config->coding_rate;
	mod.ppm = ((config->datarate >= SF_11 && config->bandwidth == BW_125_KHZ) ||
		   (config->datarate == SF_12 && config->bandwidth == BW_250_KHZ))
			  ? LR20XX_RADIO_LORA_PPM_1_4
			  : 0;
	data->packet = (lr20xx_radio_lora_pkt_params_t){
		.preamble_len_in_symb = config->preamble_len,
		.pkt_mode = LR20XX_RADIO_LORA_PKT_EXPLICIT,
		.pld_len_in_bytes = 255,
		.crc = LR20XX_RADIO_LORA_CRC_ENABLED,
		.iq = config->iq_inverted ? LR20XX_RADIO_LORA_IQ_INVERTED
					  : LR20XX_RADIO_LORA_IQ_STANDARD};
	calibration.rx_path = LR20XX_RADIO_COMMON_RX_PATH_LF;
	calibration.frequency_in_hertz = config->frequency;
	ret = stop_operation(dev, 0);
#define CONFIG_STEP(call)                                                                          \
	do {                                                                                       \
		if (ret == 0) {                                                                    \
			ret = vendor_result(dev, (call));                                          \
		}                                                                                  \
	} while (0)
	CONFIG_STEP(lr20xx_system_calibrate(dev, LR20XX_SYSTEM_CALIB_PLL_MASK |
							 LR20XX_SYSTEM_CALIB_AAF_MASK));
	CONFIG_STEP(lr20xx_radio_common_calibrate_front_end_helper(dev, &calibration, 1));
	CONFIG_STEP(lr20xx_radio_common_set_rf_freq(dev, config->frequency));
	CONFIG_STEP(lr20xx_radio_lora_set_modulation_params(dev, &mod));
	CONFIG_STEP(lr20xx_radio_lora_set_packet_params(dev, &data->packet));
	CONFIG_STEP(lr20xx_radio_lora_set_syncword(dev, config->public_network ? 0x34 : 0x12));
	CONFIG_STEP(
		lr20xx_radio_common_set_tx_params(dev, (int8_t)(config->tx_power * 2), cfg->ramp));
#undef CONFIG_STEP
	if (ret == 0) {
		ret = command_status(dev);
	}
	data->configured = ret == 0;
	if (ret == 0) {
		data->last_config = *config;
		data->configured_at = k_uptime_get();
	}
	if (ret != 0) {
		(void)stop_operation(dev, ret);
	}
	k_sem_give(&data->operation_lock);
	return ret;
}

static int send(const struct device *dev, uint8_t *bytes, uint32_t length)
{
	const struct lr2021_config *cfg = dev->config;
	struct lr2021_data *data = dev->data;
	int ret;

	if (bytes == NULL || length == 0U || length > 255U) {
		return -EINVAL;
	}
	ret = enter(dev);
	if (ret != 0) {
		return ret;
	}
	ret = !data->configured || !data->tx ? -EINVAL : permission(data);
	if (ret == 0) {
		data->packet.pld_len_in_bytes = (uint8_t)length;
		ret = vendor_result(dev, lr20xx_radio_lora_set_packet_params(dev, &data->packet));
	}
	if (ret == 0) {
		ret = vendor_result(dev, lr20xx_radio_fifo_clear_tx(dev));
	}
	if (ret == 0) {
		ret = vendor_result(dev, lr20xx_radio_fifo_write_tx(dev, bytes, (uint16_t)length));
	}
	if (ret == 0) {
		ret = vendor_result(dev, lr20xx_system_clear_irq_status(dev, RADIO_IRQS));
	}
	if (ret == 0) {
		ret = permission(data); /* Immediately before entering TX. */
	}
	if (ret == 0) {
		ret = vendor_result(dev, lr20xx_radio_common_set_tx(dev, cfg->tx_timeout_ms));
	}
	if (ret == 0) {
		ret = await_operation(dev, true, K_MSEC(cfg->tx_timeout_ms));
	}
	ret = stop_operation(dev, ret);
	k_sem_give(&data->operation_lock);
	return ret;
}

static int receive(const struct device *dev, uint8_t *bytes, uint8_t capacity, k_timeout_t timeout,
		   int16_t *rssi, int8_t *snr)
{
	struct lr2021_data *data = dev->data;
	lr20xx_radio_lora_packet_status_t status;
	uint8_t buffer[255];
	uint16_t length = 0;
	int ret;

	if (bytes == NULL || capacity == 0U) {
		return -EINVAL;
	}
	if (K_TIMEOUT_EQ(timeout, K_NO_WAIT)) {
		return -EAGAIN;
	}
	ret = enter(dev);
	if (ret != 0) {
		return ret == -ETIMEDOUT ? -EIO : ret;
	}
	ret = !data->configured || data->tx ? -EINVAL : 0;
#define RX_STEP(call)                                                                              \
	do {                                                                                       \
		if (ret == 0) {                                                                    \
			ret = vendor_result(dev, (call));                                          \
		}                                                                                  \
	} while (0)
	RX_STEP(lr20xx_radio_fifo_clear_rx(dev));
	RX_STEP(lr20xx_system_clear_irq_status(dev, RADIO_IRQS));
	RX_STEP(lr20xx_radio_common_set_rx_with_timeout_in_rtc_step(dev, 0xFFFFFF));
	if (ret == 0) {
		ret = await_operation(dev, false, timeout);
	}
	RX_STEP(lr20xx_radio_common_get_rx_packet_length(dev, &length));
	if (ret == 0 && length > capacity) {
		ret = -EMSGSIZE;
	}
	RX_STEP(lr20xx_radio_lora_get_packet_status(dev, &status));
	RX_STEP(lr20xx_radio_fifo_read_rx(dev, buffer, length));
#undef RX_STEP
	ret = stop_operation(dev, ret);
	if (data->hal_error != 0) {
		/* Even a transient BUSY timeout must reach errors/FDIR, not rx_timeouts. */
		lr2021_hold_reset(dev);
		ret = -EIO;
	}
	if (ret == 0) {
		memcpy(bytes, buffer, length);
		if (rssi != NULL) {
			*rssi = status.rssi_pkt_in_dbm;
		}
		if (snr != NULL) {
			*snr = (int8_t)(status.snr_pkt_raw / 4);
		}
		ret = length;
	}
	k_sem_give(&data->operation_lock);
	return ret;
}

static int send_async(const struct device *dev, uint8_t *bytes, uint32_t length,
		      struct k_poll_signal *signal)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(bytes);
	ARG_UNUSED(length);
	ARG_UNUSED(signal);
	return -ENOTSUP;
}

static int receive_async(const struct device *dev, lora_recv_cb callback)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(callback);
	return -ENOTSUP;
}

static int test_cw(const struct device *dev, uint32_t frequency, int8_t power, uint16_t duration)
{
	ARG_UNUSED(dev);
	ARG_UNUSED(frequency);
	ARG_UNUSED(power);
	ARG_UNUSED(duration);
	return -ENOTSUP;
}

static const struct lora_driver_api api = {
	.config = configure,
	.send = send,
	.recv = receive,
	.send_async = send_async,
	.recv_async = receive_async,
	.test_cw = test_cw,
};

static int initialize_radio(const struct device *dev)
{
	const struct lr2021_config *cfg = dev->config;
	struct lr2021_data *data = dev->data;
	lr20xx_radio_common_pa_cfg_t pa = {.pa_sel = cfg->pa[0],
					   .pa_lf_mode = cfg->pa[1],
					   .pa_lf_duty_cycle = cfg->pa[2],
					   .pa_lf_slices = cfg->pa[3],
					   .pa_hf_duty_cycle = cfg->pa[4]};
	lr20xx_system_version_t version = {0};
	lr20xx_system_errors_t errors = 0;
	lr20xx_system_stat1_t status = {0};
	int ret;

	atomic_clear(&data->available);
	data->configured = false;
	data->monitor_reset = false;
	data->hal_error = 0;
	k_sem_reset(&data->event);
	ret = lr20xx_hal_reset(dev) == LR20XX_HAL_STATUS_OK ? 0 : -EIO;
#define INIT_STEP(call)                                                                            \
	do {                                                                                       \
		if (ret == 0) {                                                                    \
			ret = vendor_result(dev, (call));                                          \
		}                                                                                  \
	} while (0)
	INIT_STEP(lr20xx_system_get_version(dev, &version));
	if (ret == 0 && ((version.major == 0 && version.minor == 0) ||
			 (version.major == 255 && version.minor == 255))) {
		ret = -ENODEV;
	}
	/* A TCXO module may latch HF_XOSC_START during reset before TCXO power
	 * is configured. Clear reset history; subsequent errors remain fatal. */
	INIT_STEP(lr20xx_system_clear_errors(dev));
	INIT_STEP(lr20xx_system_clear_irq_status(dev, LR20XX_SYSTEM_IRQ_ERROR |
							      LR20XX_SYSTEM_IRQ_CMD_ERROR));
	INIT_STEP(lr20xx_pram_load_pram_lr2021(dev));
	INIT_STEP(lr20xx_system_set_standby_mode(dev, LR20XX_SYSTEM_STANDBY_MODE_RC));
	INIT_STEP(lr20xx_system_set_tcxo_mode(dev, cfg->tcxo_voltage, cfg->tcxo_ticks));
	INIT_STEP(lr20xx_system_calibrate(
		dev, LR20XX_SYSTEM_CALIB_LF_RC_MASK | LR20XX_SYSTEM_CALIB_HF_RC_MASK |
			     LR20XX_SYSTEM_CALIB_PLL_MASK | LR20XX_SYSTEM_CALIB_AAF_MASK |
			     LR20XX_SYSTEM_CALIB_MU_MASK | LR20XX_SYSTEM_CALIB_PA_OFF_MASK));
	INIT_STEP(lr20xx_radio_common_set_pkt_type(dev, LR20XX_RADIO_COMMON_PKT_TYPE_LORA));
	INIT_STEP(lr20xx_workarounds_lora_enable_sx1276_compatibility_mode(dev));
	INIT_STEP(lr20xx_radio_common_set_pa_cfg(dev, &pa));
	INIT_STEP(lr20xx_radio_common_set_rx_path(dev, LR20XX_RADIO_COMMON_RX_PATH_LF, 0));
	INIT_STEP(lr20xx_radio_common_set_rx_tx_fallback_mode(dev, LR20XX_RADIO_FALLBACK_STDBY_RC));
	INIT_STEP(lr20xx_system_set_dio_function(dev, cfg->irq_dio, LR20XX_SYSTEM_DIO_FUNC_IRQ,
						 LR20XX_SYSTEM_DIO_DRIVE_NONE));
	INIT_STEP(lr20xx_system_set_dio_irq_cfg(dev, cfg->irq_dio, RADIO_IRQS));
	for (size_t i = 0; i < cfg->rf_switch_len; i += 2) {
		INIT_STEP(lr20xx_system_set_dio_function(dev, cfg->rf_switch[i],
							 LR20XX_SYSTEM_DIO_FUNC_RF_SWITCH,
							 LR20XX_SYSTEM_DIO_DRIVE_NONE));
		INIT_STEP(lr20xx_system_set_dio_rf_switch_cfg(dev, cfg->rf_switch[i],
							      cfg->rf_switch[i + 1]));
	}
	if (ret == 0) {
		ret = command_status(dev);
	}
	INIT_STEP(lr20xx_system_get_errors(dev, &errors));
	INIT_STEP(lr20xx_system_get_status(dev, &status, NULL, NULL));
	if (ret == 0 && (errors != 0 || (status.command_status != LR20XX_SYSTEM_CMD_STATUS_OK &&
					 status.command_status != LR20XX_SYSTEM_CMD_STATUS_DATA))) {
		ret = -EIO;
	}
	INIT_STEP(lr20xx_system_clear_reset_status_info(dev));
	if (ret == 0) {
		data->monitor_reset = true;
		ret = command_status(dev);
	}
#undef INIT_STEP
	if (ret == 0) {
		atomic_set(&data->available, 1);
	} else {
		lr2021_hold_reset(dev);
	}
	return ret;
}

int roci_lr2021_recover(const struct device *dev)
{
	struct lr2021_data *data = dev->data;
	int ret;

	if (k_is_in_isr()) {
		return -EWOULDBLOCK;
	}
	if (!device_is_ready(dev)) {
		return -ENODEV;
	}
	if (k_sem_take(&data->operation_lock, K_NO_WAIT) != 0) {
		return -EBUSY;
	}
	/* Explicit recovery only: one initialization sequence, preserving the guard. */
	ret = initialize_radio(dev);
	k_sem_give(&data->operation_lock);
	return ret;
}

static int init(const struct device *dev)
{
	const struct lr2021_config *cfg = dev->config;
	struct lr2021_data *data = dev->data;
	int ret;

	k_sem_init(&data->operation_lock, 1, 1);
	k_sem_init(&data->event, 0, 1);
	if (!spi_is_ready_dt(&cfg->spi) || !gpio_is_ready_dt(&cfg->reset) ||
	    !gpio_is_ready_dt(&cfg->busy) || !gpio_is_ready_dt(&cfg->irq)) {
		return -ENODEV;
	}
	ret = gpio_pin_configure_dt(&cfg->reset, GPIO_OUTPUT_ACTIVE);
	if (ret == 0) {
		ret = gpio_pin_configure_dt(&cfg->busy, GPIO_INPUT);
	}
	if (ret == 0) {
		ret = gpio_pin_configure_dt(&cfg->irq, GPIO_INPUT);
	}
	if (ret != 0) {
		return ret;
	}
	gpio_init_callback(&data->irq_cb, irq_event, BIT(cfg->irq.pin));
	ret = gpio_add_callback(cfg->irq.port, &data->irq_cb);
	if (ret == 0) {
		ret = gpio_pin_interrupt_configure_dt(&cfg->irq, GPIO_INT_EDGE_TO_ACTIVE);
	}
	if (ret != 0) {
		return ret;
	}
	return initialize_radio(dev);
}

#define LR2021_DEVICE(inst)                                                                        \
	BUILD_ASSERT(DT_INST_PROP_LEN(inst, pa_config) == 5);                                      \
	BUILD_ASSERT(DT_INST_PROP_LEN(inst, rf_switch) % 2 == 0);                                  \
	BUILD_ASSERT(DT_INST_PROP(inst, tcxo_startup_us) > 0 &&                                    \
		     DT_INST_PROP(inst, tcxo_startup_us) <= 1000000);                              \
	BUILD_ASSERT(DT_INST_PROP(inst, tx_timeout_ms) > 0 &&                                      \
		     DT_INST_PROP(inst, tx_timeout_ms) <= 500000);                                 \
	static const uint32_t rf_switch_##inst[] = DT_INST_PROP(inst, rf_switch);                  \
	static const struct lr2021_config config_##inst = {                                        \
		.spi = SPI_DT_SPEC_INST_GET(inst, SPI_WORD_SET(8) | SPI_TRANSFER_MSB, 0),          \
		.reset = GPIO_DT_SPEC_INST_GET(inst, reset_gpios),                                 \
		.busy = GPIO_DT_SPEC_INST_GET(inst, busy_gpios),                                   \
		.irq = GPIO_DT_SPEC_INST_GET(inst, irq_gpios),                                     \
		.freq_min = DT_INST_PROP(inst, frequency_min_hz),                                  \
		.freq_max = DT_INST_PROP(inst, frequency_max_hz),                                  \
		.tcxo_ticks = DT_INST_PROP(inst, tcxo_startup_us) * 32U,                           \
		.tcxo_voltage = DT_INST_PROP(inst, tcxo_voltage),                                  \
		.irq_dio = DT_INST_PROP(inst, irq_dio),                                            \
		.tx_timeout_ms = DT_INST_PROP(inst, tx_timeout_ms),                                \
		.tx_power = DT_INST_PROP(inst, tx_power_dbm),                                      \
		.ramp = DT_INST_PROP(inst, tx_ramp),                                               \
		.pa = DT_INST_PROP(inst, pa_config),                                               \
		.rf_switch = rf_switch_##inst,                                                     \
		.rf_switch_len = ARRAY_SIZE(rf_switch_##inst),                                     \
	};                                                                                         \
	static struct lr2021_data data_##inst;                                                     \
	DEVICE_DT_INST_DEFINE(inst, init, NULL, &data_##inst, &config_##inst, POST_KERNEL,         \
			      CONFIG_LORA_INIT_PRIORITY, &api);

DT_INST_FOREACH_STATUS_OKAY(LR2021_DEVICE)
