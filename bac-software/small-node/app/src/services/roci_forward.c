/* SPDX-License-Identifier: Apache-2.0 */
#include "roci_forward.h"
#include "roci_forward_rpc.h"
#include "roci_radio.h"
#include <bac/csp_ports.h>
#include <csp/csp.h>
#include <errno.h>
#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/random/random.h>
#if defined(CONFIG_ROCI_FORWARD_RENODE_SLOTS)
#include <zephyr/sys/sys_io.h>
#endif

LOG_MODULE_REGISTER(roci_forward);

/* A Kconfig dependency alone can warn and silently drop this service on 3.7.
 * Keep an explicitly requested forwarder enabled and fail its compilation.
 */
BUILD_ASSERT(IS_ENABLED(CONFIG_CSPRNG_ENABLED) || IS_ENABLED(CONFIG_ROCI_FORWARD_RENODE_SLOTS),
	     "Radio forwarding requires a CSPRNG or the bench-only Renode session source");
BUILD_ASSERT(CONFIG_CSP_BUFFER_SIZE >= ROCI_FORWARD_RESPONSE_MAX,
	     "Forwarding replies must fit in a CSP buffer");
BUILD_ASSERT(CONFIG_CSP_PORT_MAX_BIND >= ROCI_PORT_RADIO_FORWARD,
	     "Forwarding port must be bindable");
#define SLOT_MS 40U
static struct roci_link link;
static struct roci_forward_rpc host;
static struct roci_forward_status status;
static csp_socket_t socket;
static K_MUTEX_DEFINE(lock);
static struct k_thread air_thread, client_thread;
K_THREAD_STACK_DEFINE(air_stack, 4096);
K_THREAD_STACK_DEFINE(client_stack, 2048);
static bool started;

int roci_forward_get_status(struct roci_forward_status *result)
{
	if (result == NULL || k_is_in_isr()) {
		return -EINVAL;
	}
	k_mutex_lock(&lock, K_FOREVER);
	*result = status;
	result->ready = link.ready && link.error == 0;
	result->error = link.error;
	result->queued = link.tx_count;
	result->delivered = link.delivered;
	result->received = link.received;
	result->retries = link.retries;
	result->duplicates = link.duplicates;
	result->invalid = link.invalid;
	result->backpressure = link.backpressure;
	k_mutex_unlock(&lock);
	return 0;
}

static void client_reply(csp_conn_t *connection)
{
	csp_packet_t *packet = csp_read(connection, 100);
	uint8_t response[ROCI_FORWARD_RESPONSE_MAX];
	size_t length = 0U;

	if (packet == NULL) {
		return;
	}
	if (csp_conn_src(connection) == CONFIG_ROCI_FORWARD_CLIENT_ADDRESS) {
		k_mutex_lock(&lock, K_FOREVER);
		length = roci_forward_rpc(&host, &link, packet->data, packet->length, response,
					  sizeof(response));
		k_mutex_unlock(&lock);
	}
	if (length == 0U) {
		csp_buffer_free(packet);
		return;
	}
	memcpy(packet->data, response, length);
	packet->length = (uint16_t)length;
	csp_send(connection, packet);
}

static void client_task(void *a, void *b, void *c)
{
	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	while (true) {
		csp_conn_t *connection = csp_accept(&socket, 100);

		if (connection != NULL) {
			client_reply(connection);
			csp_close(connection);
		}
	}
}

static bool transmit_slot(uint64_t *last_slot)
{
#if defined(CONFIG_ROCI_FORWARD_RENODE_SLOTS)
	uint32_t clock = sys_read32(0x10010080);
	uint64_t slot = clock / SLOT_MS;

	if (slot % 2U != 1U || slot == *last_slot || clock % SLOT_MS >= 35U) {
		return false;
	}
	*last_slot = slot;
#else
	ARG_UNUSED(last_slot);
#endif
	return true;
}

static k_timeout_t receive_window(void)
{
#if defined(CONFIG_ROCI_FORWARD_RENODE_SLOTS)
	uint32_t clock = sys_read32(0x10010080);
	uint64_t slot = clock / SLOT_MS;
	uint64_t next = (slot + (slot % 2U == 1U ? 2U : 1U)) * SLOT_MS;

	return K_MSEC(next - clock);
#else
	/* Finite windows leave TX and status responsive. No flight MAC is implied. */
	return K_MSEC(CONFIG_ROCI_FORWARD_RX_WINDOW_MS);
#endif
}

static void radio_error(int result)
{
	if (result < 0 && result != -ETIMEDOUT && result != -EAGAIN) {
		k_mutex_lock(&lock, K_FOREVER);
		status.radio_errors++;
		k_mutex_unlock(&lock);
	}
}

/* Caller holds lock. The harness consumes raw statistics only in bench images. */
static void report_stats(void)
{
#if defined(CONFIG_BAC_BENCH_IMAGE)
	printk("FORWARD_STATS endpoint=2 tx=%u delivered=%u rx=%u retries=%u "
	       "duplicates=%u invalid=%u full=%u radio_errors=%u\n",
	       link.sent, link.delivered, link.received, link.retries, link.duplicates,
	       link.invalid, link.backpressure, status.radio_errors);
#else
	LOG_DBG("tx=%u delivered=%u rx=%u retries=%u duplicates=%u invalid=%u "
		"full=%u radio_errors=%u",
		link.sent, link.delivered, link.received, link.retries, link.duplicates,
		link.invalid, link.backpressure, status.radio_errors);
#endif
}

static bool stop_unavailable_backend(void)
{
	struct roci_radio_status radio = {0};

	/* This thread-context snapshot is readable even when the backend failed. */
	(void)roci_radio_get_status(&radio);
	if (radio.available) {
		return false;
	}
	k_mutex_lock(&lock, K_FOREVER);
	link.ready = false;
	link.error = -ENODEV;
	k_mutex_unlock(&lock);
	/* Do not spin on a driver held in reset or silently discard/replay queued
	 * data after recovery. Keep CSP/HK alive and expose this session failure. */
	printk("FORWARD_FATAL endpoint=2 error=%d\n", -ENODEV);
	return true;
}

static void air_task(void *a, void *b, void *c)
{
	uint8_t frame[ROCI_LINK_FRAME_MAX];
	uint64_t last_slot = UINT64_MAX, report_at = 0U;
	bool announced = false;

	ARG_UNUSED(a);
	ARG_UNUSED(b);
	ARG_UNUSED(c);
	printk("FORWARD_BOOT endpoint=2 session=%u\n", link.session);
	while (true) {
		uint64_t now = (uint64_t)k_uptime_get();

		k_mutex_lock(&lock, K_FOREVER);
		int error = link.error;
		if (link.ready && !announced) {
			printk("FORWARD_READY endpoint=2\n");
			announced = true;
		}
		if (now >= report_at) {
			report_stats();
			report_at = now + 1000U;
		}
		k_mutex_unlock(&lock);
		if (error != 0) {
			/* Preserve the error for the CSP client; bus/HK services remain alive. */
			printk("FORWARD_FATAL endpoint=2 error=%d\n", error);
			return;
		}
		if (stop_unavailable_backend()) {
			return;
		}
		if (roci_radio_check_tx_permission() == 0 && transmit_slot(&last_slot)) {
			k_mutex_lock(&lock, K_FOREVER);
			int length = roci_link_next(&link, now, frame, sizeof(frame));
			k_mutex_unlock(&lock);
			if (length > 0) {
				int result = roci_radio_send(frame, (size_t)length);
				/* Any failed TX is counted; the core retains DATA for bounded
				 * retry. */
				if (result != 0) {
					k_mutex_lock(&lock, K_FOREVER);
					status.radio_errors++;
					k_mutex_unlock(&lock);
				}
			}
		}
		if (stop_unavailable_backend()) {
			return;
		}
		/* Always listen after TX: a slow send can outlast the retry timer.
		 * Retrying first would starve ACK reception until attempts run out.
		 */
		int received = roci_radio_receive(frame, sizeof(frame), receive_window());

		if (received > 0) {
			k_mutex_lock(&lock, K_FOREVER);
			(void)roci_link_input(&link, frame, (size_t)received);
			k_mutex_unlock(&lock);
		} else {
			radio_error(received);
		}
		k_sleep(K_MSEC(1));
	}
}

static int boot_session(uint32_t *session)
{
#if defined(CONFIG_ROCI_FORWARD_RENODE_SLOTS)
	*session = sys_read32(0x1001007C);
	return 0;
#else
	*session = 0U;
	return sys_csrand_get(session, sizeof(*session));
#endif
}

int roci_forward_start(void)
{
	uint32_t session;

	if (started) {
		return -EALREADY;
	}
	int ret = boot_session(&session);

	/* cppcheck-suppress knownConditionTrueFalse ; Renode session reads cannot fail, hardware
	 * entropy can. */
	if (ret != 0) {
		return ret;
	}
	int result = roci_link_init(&link, session);

	if (result != 0) {
		return result;
	}
	result = csp_bind(&socket, ROCI_PORT_RADIO_FORWARD);
	if (result != 0) {
		return -EADDRINUSE;
	}
	if (csp_listen(&socket, 4) != 0) {
		return -EIO;
	}
	started = true;
	k_thread_create(&client_thread, client_stack, K_THREAD_STACK_SIZEOF(client_stack),
			client_task, NULL, NULL, NULL, 9, 0, K_NO_WAIT);
	k_thread_create(&air_thread, air_stack, K_THREAD_STACK_SIZEOF(air_stack), air_task, NULL,
			NULL, NULL, 8, 0, K_NO_WAIT);
	return 0;
}
