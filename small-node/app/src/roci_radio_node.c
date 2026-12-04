/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_radio_node.h"
#include "services/heartbeat.h"
#include "services/hk.h"
#include "services/roci_radio.h"
#include "services/roci_forward.h"

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(radio_node, CONFIG_LOG_DEFAULT_LEVEL);

void roci_radio_node_run(void)
{
	struct roci_radio_status status;
	int ret = roci_radio_init();

	LOG_INF("Radio node starting, CSP address %d, peer %d", CONFIG_BAC_NODE_ADDRESS,
		CONFIG_BAC_PEER_ADDRESS);
	(void)roci_radio_get_status(&status);
	if (ret == 0 && status.available) {
		LOG_INF("Radio backend ready; RF_EN=%d, TX permission=%d", status.rf_en,
			status.tx_allowed);
	} else {
		LOG_WRN("Radio unavailable (%d); RF_EN=%d, TX disabled", ret, status.rf_en);
	}

	/* Missing radio hardware must not take the bus services down. */
	bac_heartbeat_tx_start();
	bac_hk_server_start();
	bac_hk_publish_start();
	LOG_INF("Radio node bus services started");
#if defined(CONFIG_ROCI_RADIO_FORWARD)
	if (ret == 0) {
		ret = roci_forward_start();
		if (ret != 0) {
			LOG_ERR("Forwarding unavailable: %d; bus services remain active", ret);
		}
	}
#endif

	while (1) {
		k_sleep(K_FOREVER);
	}
}
