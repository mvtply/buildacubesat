/* SPDX-License-Identifier: Apache-2.0 */

#include "csp_setup.h"

#include <zephyr/kernel.h>
#include <zephyr/device.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/can.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>

#include <csp/csp.h>
#include <csp/drivers/can_zephyr.h>
#include <csp/interfaces/csp_if_can.h>
#if defined(CONFIG_BAC_CSP_UART)
#include <csp/drivers/usart.h>
#endif

#include <bac/csp_ports.h>
#include <bac/node_ids.h>

LOG_MODULE_REGISTER(csp_setup, CONFIG_LOG_DEFAULT_LEVEL);

BUILD_ASSERT(BAC_PORT_MAX <= CSP_PORT_MAX_BIND,
	     "CONFIG_CSP_PORT_MAX_BIND is below BAC_PORT_MAX: ports above it are undeliverable");

#define CSP_ROUTER_STACK_SIZE 1024
#define CSP_ROUTER_PRIORITY   2

static K_THREAD_STACK_DEFINE(router_stack, CSP_ROUTER_STACK_SIZE);
static struct k_thread router_thread;

/* Primary CAN interface (the chosen zephyr,canbus); kept for runtime stats
 * and, on boards with a redundant bus, for failover. */
static csp_iface_t *g_can_iface;

#if defined(CONFIG_ROCI_CSP_BROADCAST_RX)
#define BCAST_RX_COUNT (IS_ENABLED(CONFIG_BAC_NODE_EPS) ? 2 : 1)

/* Own pbufs and RX thread, so reassembly never races the driver's thread on the unicast iface. */
struct bcast_rx {
	csp_iface_t iface;
	csp_can_interface_data_t ifdata;
	struct k_msgq msgq;
	char msgq_buf[CONFIG_ROCI_CSP_BROADCAST_RX_DEPTH * sizeof(struct can_frame)];
	struct k_thread thread;
};

static struct bcast_rx bcast[BCAST_RX_COUNT];
static K_THREAD_STACK_ARRAY_DEFINE(bcast_stack, BCAST_RX_COUNT,
				   CONFIG_CSP_CAN_RX_THREAD_STACK_SIZE);

static void bcast_rx_task(void *p1, void *p2, void *p3)
{
	struct bcast_rx *rx = p1;
	struct can_frame frame;

	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	while (k_msgq_get(&rx->msgq, &frame, K_FOREVER) == 0) {
		(void)csp_can_rx(&rx->iface, frame.id, frame.data, frame.dlc, NULL);
	}
}

/* A second filter for CFP2 destination BAC_ADDR_BROADCAST next to the driver's exact-match one. */
static int bcast_rx_open(const struct device *dev, const csp_iface_t *unicast, size_t slot,
			 const char *name)
{
	struct bcast_rx *rx = &bcast[slot];
	const csp_can_interface_data_t *uni = unicast->interface_data;
	const struct can_filter filter = {
		.id = (uint32_t)BAC_ADDR_BROADCAST << CFP2_DST_OFFSET,
		.mask = (uint32_t)CFP2_DST_MASK << CFP2_DST_OFFSET,
		.flags = CAN_FILTER_IDE,
	};

	rx->ifdata.tx_func = uni->tx_func;
	rx->iface.name = name;
	rx->iface.addr = unicast->addr;
	rx->iface.interface_data = &rx->ifdata;
	rx->iface.driver_data = unicast->driver_data;
	k_msgq_init(&rx->msgq, rx->msgq_buf, sizeof(struct can_frame),
		    CONFIG_ROCI_CSP_BROADCAST_RX_DEPTH);

	const int ret = can_add_rx_filter_msgq(dev, &rx->msgq, &filter);

	if (ret < 0) {
		return ret;
	}
	k_thread_create(&rx->thread, bcast_stack[slot], K_THREAD_STACK_SIZEOF(bcast_stack[slot]),
			bcast_rx_task, rx, NULL, NULL, CONFIG_CSP_CAN_RX_THREAD_PRIORITY, 0,
			K_NO_WAIT);
	k_thread_name_set(&rx->thread, name);
	return 0;
}
#endif /* CONFIG_ROCI_CSP_BROADCAST_RX */

/*
 * Redundant CAN failover. The EPS node app (the only build with a second
 * TCAN334 and a `can-redundant` alias) opens a second CSP interface in standby
 * and switches the default route to it on a primary-bus failure. Other builds
 * compile this out and bac_csp_failover() becomes a no-op. Gated on the EPS
 * config rather than DT_NODE_EXISTS() so the static analyzer can evaluate it.
 */
#if defined(CONFIG_BAC_NODE_EPS)
#define BAC_HAVE_REDUNDANT_CAN 1
static const struct device *const can2_dev = DEVICE_DT_GET(DT_ALIAS(can_redundant));
static csp_iface_t *g_can2_iface;
static atomic_t can_failed_over;
/* One-shot guard for the "asked to fail over with nothing to fail over to"
 * log. The health monitor can reach that path on every state change while the
 * primary bus stays down, and the condition never changes within a power
 * cycle, so it is worth exactly one line. */
static atomic_t no_redundant_logged;
#endif

static void csp_router_task(void *p1, void *p2, void *p3)
{
	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);

	while (1) {
		csp_route_work();
	}
}

int bac_csp_init(void)
{
	int ret;
	csp_iface_t *can_iface = NULL;
	const struct device *can_dev = DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus));

	if (!device_is_ready(can_dev)) {
		LOG_ERR("CAN device not ready");
		return -ENODEV;
	}

	LOG_INF("Initializing CSP — node address %d", CONFIG_BAC_NODE_ADDRESS);

	csp_init();

	/* Open CAN interface via Zephyr CAN driver.
	 * Filter: accept packets addressed to this node only.
	 */
	ret = csp_can_open_and_add_interface(can_dev, CSP_IF_CAN_DEFAULT_NAME,
					     CONFIG_BAC_NODE_ADDRESS, 500000,
					     CONFIG_BAC_NODE_ADDRESS, 0x3FFF, &can_iface);
	if (ret != CSP_ERR_NONE) {
		LOG_ERR("Failed to open CAN interface: %d", ret);
		return -EIO;
	}

	/* Set as default interface */
	can_iface->is_default = 1;
	g_can_iface = can_iface;

#if defined(CONFIG_ROCI_CSP_BROADCAST_RX)
	if (bcast_rx_open(can_dev, can_iface, 0U, "CAN_BC") != 0) {
		LOG_ERR("CAN broadcast filter failed: broadcasts to this node are lost");
	}
#endif

#if defined(BAC_HAVE_REDUNDANT_CAN)
	/* Open the redundant bus in standby (not default). It only carries
	 * traffic after bac_csp_failover() flips the default route. */
	if (device_is_ready(can2_dev)) {
		csp_iface_t *iface2 = NULL;

		ret = csp_can_open_and_add_interface(can2_dev, "CAN2", CONFIG_BAC_NODE_ADDRESS,
						     500000, CONFIG_BAC_NODE_ADDRESS, 0x3FFF,
						     &iface2);
		if (ret == CSP_ERR_NONE) {
			g_can2_iface = iface2;
			LOG_INF("Redundant CAN interface ready (standby)");
#if defined(CONFIG_ROCI_CSP_BROADCAST_RX)
			if (bcast_rx_open(can2_dev, iface2, 1U, "CAN2_BC") != 0) {
				LOG_ERR("CAN2 broadcast filter failed: broadcasts on CAN2 are "
					"lost");
			}
#endif
		} else {
			LOG_ERR("Redundant CAN open failed: %d (failover disabled)", ret);
		}
	} else {
		LOG_ERR("Redundant CAN device not ready (failover disabled)");
	}
#endif

#if defined(CONFIG_BAC_CSP_UART)
	/* Bench: add a CSP KISS interface on the chosen UART and make it the
	 * default route, so a host with a serial adapter can exercise commands
	 * (port 12), HK (11), SYNC (9) and receive FDIR alerts (17) without a
	 * CAN bus. Flight builds leave CONFIG_BAC_CSP_UART off and stay on CAN. */
	{
		static const csp_usart_conf_t kiss_conf = {
			.device = DEVICE_DT_NAME(DT_CHOSEN(bac_csp_uart)),
			.baudrate = 115200,
			.databits = 8,
			.stopbits = 1,
			.paritysetting = 0,
		};
		csp_iface_t *kiss_iface = NULL;

		ret = csp_usart_open_and_add_kiss_interface(&kiss_conf, "KISS",
							    CONFIG_BAC_NODE_ADDRESS, &kiss_iface);
		if (ret == CSP_ERR_NONE && kiss_iface != NULL) {
			can_iface->is_default = 0;
			kiss_iface->is_default = 1;
			LOG_INF("CSP KISS bench interface on %s is the default route",
				kiss_conf.device);
		} else {
			LOG_WRN("CSP KISS open failed: %d (routing stays on CAN)", ret);
		}
	}
#endif

	LOG_INF("CSP CAN interface opened, starting router task");

	k_thread_create(&router_thread, router_stack, K_THREAD_STACK_SIZEOF(router_stack),
			csp_router_task, NULL, NULL, NULL, CSP_ROUTER_PRIORITY, 0, K_NO_WAIT);
	k_thread_name_set(&router_thread, "csp_router");

	return 0;
}

void bac_csp_failover(void)
{
#if defined(BAC_HAVE_REDUNDANT_CAN)
	/* Reported separately from the already-failed-over case: arriving here
	 * with no redundant interface means the primary bus died and there is
	 * nothing to fall back to, which is worth a log line at the moment it
	 * matters rather than silence. */
	if (g_can2_iface == NULL) {
		if (atomic_cas(&no_redundant_logged, 0, 1)) {
			LOG_ERR("CAN failover requested but the redundant interface never opened");
		}
		return;
	}

	/* Test-and-set so the route flip happens exactly once even if called
	 * concurrently. Failover is one-way: after this the health monitor still
	 * watches the primary controller only (no fail-back, no CAN2 monitoring),
	 * which is a known limitation pending T6 on-bus validation. */
	if (!atomic_cas(&can_failed_over, 0, 1)) {
		return;
	}
	LOG_ERR("CAN failover: switching the default route to the redundant bus");
	if (g_can_iface != NULL) {
		g_can_iface->is_default = 0;
	}
	g_can2_iface->is_default = 1;
#endif
}

bool bac_csp_redundant_ready(void)
{
#if defined(BAC_HAVE_REDUNDANT_CAN)
	return g_can2_iface != NULL;
#else
	return false;
#endif
}

void bac_csp_get_stats(uint32_t *tx, uint32_t *rx, uint32_t *err)
{
	const csp_iface_t *iface = g_can_iface;

	if (tx == NULL || rx == NULL || err == NULL) {
		return;
	}
#if defined(BAC_HAVE_REDUNDANT_CAN)
	if (atomic_get(&can_failed_over) != 0 && g_can2_iface != NULL) {
		iface = g_can2_iface;
	}
#endif
	if (iface == NULL) {
		*tx = 0U;
		*rx = 0U;
		*err = 0U;
		return;
	}
	*tx = iface->tx;
	*rx = iface->rx;
	*err = iface->tx_error + iface->rx_error;
}

void roci_csp_send(csp_conn_t *conn, csp_packet_t *packet)
{
	/* Peer as client or server: a reply to a packet from 0x3FFF is refused on purpose. */
	if (csp_conn_src(conn) == BAC_ADDR_BROADCAST) {
		LOG_ERR("send to 0x%04X refused: broadcast is reserved", BAC_ADDR_BROADCAST);
		csp_buffer_free(packet);
		return;
	}
	csp_send(conn, packet);
}
