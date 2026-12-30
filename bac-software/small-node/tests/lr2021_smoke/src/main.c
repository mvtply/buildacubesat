/* SPDX-License-Identifier: Apache-2.0 */
/* Renode-only driver smoke test; never flash on hardware. */
#include "services/roci_radio.h"
#include <zephyr/drivers/lora.h>
#include <roci/lr2021.h>
#include <zephyr/sys/sys_io.h>
#include <string.h>
#include <errno.h>
#include "lr20xx_system.h"

static unsigned int failures;

static void check(const char *name, bool good)
{
	if (!good) {
		failures++;
	}
	printk("DRIVER %d %s %s\n", ENDPOINT, name, good ? "PASS" : "FAIL");
}

static void until(int64_t ms)
{
	while (k_uptime_get() < ms) {
		k_sleep(K_MSEC(1));
	}
}

int main(void)
{
	const struct device *dev = DEVICE_DT_GET(DT_ALIAS(lora0));
	struct lora_modem_config config = {.frequency = 436000000,
					   .bandwidth = BW_125_KHZ,
					   .datarate = SF_7,
					   .coding_rate = CR_4_5,
					   .preamble_len = 8,
					   .tx_power = 0,
					   .tx = true};
	uint8_t buffer[300], data[] = {0x42, 0x43, 0x44};
	struct roci_radio_status status = {0};

	printk("DRIVER_POLICY %d RF_EN_LATCH=%d\n", ENDPOINT,
	       IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH));
	check("initialized", device_is_ready(dev));
	if (!device_is_ready(dev)) {
		return 0;
	}
	lr20xx_system_version_t version;
	struct roci_lr2021_fault fault;

	check("response_status_bytes",
	      lr20xx_system_get_version(dev, &version) == LR20XX_STATUS_OK &&
		      version.major == 0xEE && version.minor == 1);
	check("no_initial_fault", roci_lr2021_get_fault(dev, &fault) == 0 && fault.count == 0);
	check("direct_config", lora_config(dev, &config) == 0);
	uint32_t commands = sys_read32(0x1001003C);

	check("identical_config_cached",
	      lora_config(dev, &config) == 0 && sys_read32(0x1001003C) == commands);
	config.tx = false;
	check("direction_change_cached",
	      lora_config(dev, &config) == 0 && sys_read32(0x1001003C) == commands);
	config.tx = true;
	check("restore_TX_cached",
	      lora_config(dev, &config) == 0 && sys_read32(0x1001003C) == commands);
	config.frequency = 437000000;
	check("changed_config_applied",
	      lora_config(dev, &config) == 0 && sys_read32(0x1001003C) > commands);
	config.frequency = 436000000;
	check("restore_profile", lora_config(dev, &config) == 0);
	check("no_guard_denies_direct_TX", lora_send(dev, data, sizeof(data)) == -EACCES);
	check("service_attach", roci_radio_init() == 0);
	check("low_RF_EN_denies", roci_radio_send(data, sizeof(data)) == -EACCES);
	check("CW_unsupported", lora_test_cw(dev, 436000000, 0, 1) == -ENOTSUP);
	check("async_unsupported", lora_send_async(dev, data, sizeof(data), NULL) == -ENOTSUP);
	check("receive_async_unsupported", lora_recv_async(dev, NULL) == -ENOTSUP);
	config.tx_power = 22;
	check("unvalidated_power_rejected", lora_config(dev, &config) == -ENOTSUP);
	until(600);
	if (ENDPOINT == 1) {
		check("service_TX", roci_radio_send(data, sizeof(data)) == 0);
		memset(buffer, 0xA5, sizeof(buffer));
		check("service_RX_reply",
		      roci_radio_receive(buffer, sizeof(buffer), K_SECONDS(1)) == 3);
		check("reply_bytes", memcmp(buffer, data, sizeof(data)) == 0 && buffer[3] == 0xA5);
	} else {
		memset(buffer, 0xA5, sizeof(buffer));
		check("service_RX", roci_radio_receive(buffer, sizeof(buffer), K_SECONDS(1)) == 3);
		check("received_bytes",
		      memcmp(buffer, data, sizeof(data)) == 0 && buffer[299] == 0xA5);
		check("service_TX_reply", roci_radio_send(data, sizeof(data)) == 0);
	}
	memset(buffer, 0xA5, sizeof(buffer));
	check("RX_timeout", roci_radio_receive(buffer, sizeof(buffer), K_MSEC(100)) == -ETIMEDOUT);
	check("timeout_buffer_unchanged", buffer[0] == 0xA5 && buffer[299] == 0xA5);
	check("status", roci_radio_get_status(&status) == 0 && status.tx_packets == 1 &&
				status.rx_packets == 1 && status.rx_timeouts == 1 &&
				status.errors == 0 && status.last_rssi == -80 &&
				status.last_snr == 9);
	check("known_SPI_commands", sys_read32(0x10010038) == 0);
	config.tx_power = 0;
	config.frequency = 437000000; /* Fresh cache entry before the raw TX. */
	config.tx = true;
	check("prepare_payload_restore", lora_config(dev, &config) == 0 &&
						 lora_send(dev, data, sizeof(data)) == 0 &&
						 sys_read32(0x10010064) == 3);
	config.tx = false;
	check("restore_RX_payload_length",
	      lora_config(dev, &config) == 0 && sys_read32(0x10010064) == 255);
	uint32_t calibrations = sys_read32(0x10010074);

	until(k_uptime_get() + CONFIG_ROCI_LR2021_CONFIG_CACHE_MAX_AGE_MS + 1);
	check("cache_expiry_recalibrates",
	      lora_config(dev, &config) == 0 && sys_read32(0x10010074) > calibrations);
	until(3000);
	if (ENDPOINT == 1) {
		check("RF_EN_drop_policy",
		      roci_radio_send(data, sizeof(data)) ==
			      (IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) ? 0 : -ECANCELED));
	}
	until(3600);
	if (ENDPOINT == 1) {
		/* Test model fault injection, never part of production firmware. */
		sys_write32(1, 0x10010034);
		check("BUSY_timeout", roci_radio_send(data, sizeof(data)) == -ETIMEDOUT);
		check("failed_recovery_unavailable",
		      roci_radio_get_status(&status) == 0 && !status.available);
		check("fault_capture_transport",
		      roci_lr2021_get_fault(dev, &fault) == 0 && fault.count == 1 &&
			      fault.transport_error == -ETIMEDOUT && fault.errors_read_result != 0);
		check("unavailable_denies_backend", roci_radio_send(data, sizeof(data)) == -ENODEV);
		/* Persistent BUSY survives reset: one recovery attempt must fail closed. */
		sys_write32(1, 0x10010060);
		check("recovery_failure", roci_radio_recover() != 0);
		check("recovery_failure_unavailable", !roci_lr2021_available(dev));
		(void)roci_lr2021_get_fault(dev, &fault);
		uint32_t fault_count = fault.count;

		sys_write32(0, 0x10010060);
		check("explicit_recovery", roci_radio_recover() == 0);
		check("fault_survives_recovery", roci_lr2021_get_fault(dev, &fault) == 0 &&
							 fault.count == fault_count &&
							 fault_count != 0);
		check("recovered_available",
		      roci_lr2021_available(dev) && roci_radio_get_status(&status) == 0 &&
			      status.rf_en_latched == IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) &&
			      (!IS_ENABLED(CONFIG_ROCI_RADIO_RF_EN_LATCH) || status.rf_en == 0));
		check("recovery_requires_config", lora_send(dev, data, sizeof(data)) == -EINVAL);
		check("post_recovery_config",
		      lora_config(dev, &(struct lora_modem_config){.frequency = 436000000,
								   .bandwidth = BW_125_KHZ,
								   .datarate = SF_7,
								   .coding_rate = CR_4_5,
								   .preamble_len = 8,
								   .tx_power = 0,
								   .tx = true}) == 0);
		check("recovered_service_TX", roci_radio_send(data, sizeof(data)) == 0);
		uint32_t tx_requests = sys_read32(0x10010078);

		sys_write32(1, 0x1001006C); /* Unseen power-on/brownout reset. */
		check("unexpected_reset_rejected", roci_radio_send(data, sizeof(data)) == -EIO &&
							   sys_read32(0x10010078) == tx_requests);
		check("unexpected_reset_unavailable",
		      !roci_lr2021_available(dev) && sys_read32(0x10010068) == 0);
		check("recover_after_unseen_reset", roci_radio_recover() == 0);
		sys_write32(1, 0x10010070); /* BUSY becomes stuck only after entering RX. */
		struct roci_radio_status before;

		(void)roci_radio_get_status(&before);
		check("RX_BUSY_is_transport_error",
		      roci_radio_receive(buffer, sizeof(buffer), K_MSEC(300)) == -EIO);
		check("RX_BUSY_counts_error", roci_radio_get_status(&status) == 0 &&
						      status.errors == before.errors + 1 &&
						      status.rx_timeouts == before.rx_timeouts);
	}
	until(5500);
	if (ENDPOINT == 1) {
		check("prepare_calibration_fault", roci_radio_recover() == 0);
		sys_write32(1, 0x10010080);
		check("calibration_fault_fails_closed",
		      roci_radio_send(data, sizeof(data)) == -EIO && !roci_lr2021_available(dev));
		check("calibration_error_preserved",
		      roci_lr2021_get_fault(dev, &fault) == 0 && fault.errors_read_result == 0 &&
			      fault.radio_errors == 0x8000 &&
			      (fault.irq_status & 0x30000) == 0x30000 &&
			      fault.transport_error == 0);
		bool found_calibration = false;
		for (uint8_t n = 0; n < fault.command_count; ++n) {
			found_calibration |= fault.commands[n] == 0x0123;
		}
		check("calibration_command_preserved", found_calibration);
		uint32_t fault_count = fault.count;
		check("recover_calibration_fault",
		      roci_radio_recover() == 0 && roci_lr2021_get_fault(dev, &fault) == 0 &&
			      fault.count == fault_count && fault.radio_errors == 0x8000 &&
			      roci_lr2021_available(dev));
		sys_write32(0, 0x10010070); /* Clear the earlier persistent RX-BUSY injection. */
		sys_write32(1, 0x10010084); /* Fatal IRQ is cleared by GET_AND_CLEAR. */
		check("RX_fatal_IRQ_fails_closed",
		      roci_radio_receive(buffer, sizeof(buffer), K_MSEC(100)) == -EIO &&
			      !roci_lr2021_available(dev));
		check("RX_fatal_IRQ_preserved",
		      roci_lr2021_get_fault(dev, &fault) == 0 && fault.count == fault_count + 1U &&
			      fault.errors_read_result == 0 && fault.radio_errors == 4 &&
			      (fault.irq_status & 0x10000) != 0);
		check("recover_RX_fatal_IRQ",
		      roci_radio_recover() == 0 && roci_lr2021_available(dev));
	}
	check("end", failures == 0);
	return 0;
}
