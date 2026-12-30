/* SPDX-License-Identifier: Apache-2.0 */
/* E2E-only TCP/CSP client, address 26 avoids the native SBC at 24. */
#include <csp/csp.h>
#include <bac/csp_ports.h>
#include <csp/drivers/can_socketcan.h>
#include <pthread.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

static uint16_t destination;

static void *route(void *unused)
{
	(void)unused;
	for (;;) {
		csp_route_work();
	}
	return NULL;
}

int forward_lab_init(const char *device, uint16_t address)
{
	csp_iface_t *iface = NULL;
	pthread_t thread;

	destination = address;
	csp_init();
	int result =
		csp_can_socketcan_open_and_add_interface(device, "FWD26", 26, 0, false, &iface);

	if (result != 0 || iface == NULL) {
		return -1;
	}
	iface->is_default = 1;
	return pthread_create(&thread, NULL, route, NULL);
}

int forward_lab_rpc(const uint8_t *request, int length, uint8_t *response)
{
	if (request == NULL || response == NULL || length < 5 || length > 205) {
		return -1;
	}
	csp_conn_t *connection = csp_connect(CSP_PRIO_NORM, destination, ROCI_PORT_RADIO_FORWARD, 1000, CSP_O_NONE);

	if (connection == NULL) {
		return -1;
	}
	csp_packet_t *packet = csp_buffer_get((size_t)length);

	if (packet == NULL) {
		csp_close(connection);
		return -1;
	}
	memcpy(packet->data, request, (size_t)length);
	packet->length = (uint16_t)length;
	csp_send(connection, packet);
	packet = csp_read(connection, 500);
	int result = -1;

	if (packet != NULL) {
		if (packet->length >= 7 && packet->length <= 207) {
			result = packet->length;
			memcpy(response, packet->data, (size_t)result);
		}
		csp_buffer_free(packet);
	}
	csp_close(connection);
	return result;
}

/* vCAN has no wire bitrate. This fixture paces writes to the simulated bxCAN
 * FIFO; it does not model actual CAN bit timing or impose flight pacing. */
ssize_t forward_lab_can_write(int fd, const void *data, size_t length)
{
	ssize_t result = write(fd, data, length);

	usleep(2000);
	return result;
}
