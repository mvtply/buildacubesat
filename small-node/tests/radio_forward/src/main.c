/* SPDX-License-Identifier: Apache-2.0 */
/* Renode-only ground modem fixture; the spacecraft runs small-node/app.
 * Compile the real service, Zephyr driver and Semtech library at both ends.
 */
#include "services/roci_radio.h"
#include "services/roci_radio_link.h"
#include "services/roci_forward_rpc.h"
#include <zephyr/drivers/uart.h>

#include <zephyr/sys/sys_io.h>
#include <errno.h>
#include <string.h>

#define HOST_MAX     200U
#define REQUEST_MAX  (HOST_MAX + 5U)
#define RESPONSE_MAX (HOST_MAX + 7U)
#define SLOT_MS      40U /* Synthetic test schedule, not the flight MAC/profile. */
static struct roci_link link;
K_MUTEX_DEFINE(link_lock);
static struct roci_forward_rpc host;
static uint32_t radio_errors;

static size_t rpc(const uint8_t *input, size_t length, uint8_t *output)
{
	k_mutex_lock(&link_lock, K_FOREVER);
	size_t result = roci_forward_rpc(&host, &link, input, length, output, RESPONSE_MAX);
	k_mutex_unlock(&link_lock);
	return result;
}

static void host_task(void *unused1, void *unused2, void *unused3)
{
	ARG_UNUSED(unused1);
	ARG_UNUSED(unused2);
	ARG_UNUSED(unused3);
	const struct device *uart = DEVICE_DT_GET(DT_NODELABEL(usart2));
	uint8_t request[REQUEST_MAX], response[RESPONSE_MAX];
	static const char digits[] = "0123456789abcdef";
	unsigned int nibble = 0U;
	bool valid = true;

	while (true) {
		uint8_t ch;

		if (uart_poll_in(uart, &ch) != 0) {
			k_sleep(K_MSEC(1));
			continue;
		}
		if (ch == '\n') {
			size_t length = valid && nibble % 2U == 0U
						? rpc(request, nibble / 2U, response)
						: 0U;

			for (size_t i = 0; i < length; i++) {
				uart_poll_out(uart, digits[response[i] >> 4]);
				uart_poll_out(uart, digits[response[i] & 15U]);
			}
			uart_poll_out(uart, '\n');
			nibble = 0U;
			valid = true;
		} else if (valid) {
			int value = ch >= '0' && ch <= '9'
					    ? ch - '0'
					    : (ch >= 'a' && ch <= 'f' ? ch - 'a' + 10 : -1);

			if (value < 0 || nibble >= sizeof(request) * 2U) {
				valid = false;
			} else {
				unsigned int index = nibble / 2U;

				request[index] =
					(nibble % 2U == 0U)
						? (uint8_t)(value << 4)
						: (uint8_t)(request[index] | (uint8_t)value);
				nibble++;
			}
		}
	}
}

K_THREAD_STACK_DEFINE(host_stack, 4096);
static struct k_thread host_thread;

int main(void)
{
	uint8_t frame[ROCI_LINK_FRAME_MAX];
	uint64_t last_slot = UINT64_MAX, report_at = 0U;
	bool announced = false;
	if (roci_radio_init() != 0 || roci_link_init(&link, sys_read32(0x1001007C)) != 0) {
		printk("FORWARD_FATAL radio or session init\n");
		return 1;
	}
	k_thread_create(&host_thread, host_stack, K_THREAD_STACK_SIZEOF(host_stack), host_task,
			NULL, NULL, NULL, 5, 0, K_NO_WAIT);
	printk("FORWARD_BOOT endpoint=%d session=%u\n", ENDPOINT, link.session);
	while (true) {
		uint64_t now = (uint64_t)k_uptime_get();
		uint64_t air_clock = sys_read32(0x10010080);
		uint64_t slot = air_clock / SLOT_MS;
		int length = 0;

		k_mutex_lock(&link_lock, K_FOREVER);
		if (link.error != 0) {
			printk("FORWARD_FATAL endpoint=%d error=%d attempts=%u busy=%u tx_seq=%u "
			       "rx_seq=%u tx_frag=%u age_ms=%llu\n",
			       ENDPOINT, link.error, link.attempts, link.busy, link.tx_sequence,
			       link.rx_sequence, link.tx_fragment,
			       (unsigned long long)(now - link.tx_started));
			k_mutex_unlock(&link_lock);
			k_sleep(K_FOREVER);
		}
		if (link.ready && !announced) {
			printk("FORWARD_READY endpoint=%d\n", ENDPOINT);
			announced = true;
		}
		if (now >= report_at) {
			printk("FORWARD_STATS endpoint=%d tx=%u delivered=%u rx=%u retries=%u "
			       "duplicates=%u invalid=%u full=%u radio_errors=%u air_clock=%u\n",
			       ENDPOINT, link.sent, link.delivered, link.received, link.retries,
			       link.duplicates, link.invalid, link.backpressure, radio_errors,
			       sys_read32(0x10010080));
			report_at = now + 1000U;
		}
		k_mutex_unlock(&link_lock);
		if (slot % 2U == ENDPOINT - 1U && slot != last_slot && air_clock % SLOT_MS < 35U &&
		    roci_radio_check_tx_permission() == 0) {
			k_mutex_lock(&link_lock, K_FOREVER);
			length = roci_link_next(&link, now, frame, sizeof(frame));
			k_mutex_unlock(&link_lock);
			last_slot = slot;
			if (length > 0 && roci_radio_send(frame, (size_t)length) != 0) {
				radio_errors++;
			}
		}
		if (length <= 0) {
			air_clock = sys_read32(0x10010080);
			slot = air_clock / SLOT_MS;
			uint64_t next_slot =
				(slot + (slot % 2U == ENDPOINT - 1U ? 2U : 1U)) * SLOT_MS;
			int received = roci_radio_receive(frame, sizeof(frame),
							  K_MSEC(next_slot - air_clock));

			if (received > 0) {
				k_mutex_lock(&link_lock, K_FOREVER);
				(void)roci_link_input(&link, frame, (size_t)received);
				k_mutex_unlock(&link_lock);
			} else if (received != -ETIMEDOUT && received != -EAGAIN) {
				radio_errors++;
			}
		}
		k_sleep(K_MSEC(1));
	}
}
