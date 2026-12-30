/* SPDX-License-Identifier: Apache-2.0 */

#include "roci_csp_can.h"

#include <errno.h>
#include <string.h>

#include <zephyr/drivers/can.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/util.h>

#include <csp/csp_error.h>
#include <csp/drivers/can_zephyr.h>
#include <csp/interfaces/csp_if_can.h>

LOG_MODULE_REGISTER(roci_csp_can, CONFIG_LOG_DEFAULT_LEVEL);

/* A frame given up on in each of the three bxCAN mailboxes, and five senders at once. */
#define TX_WAITS 8

enum {
	TX_PENDING,
	TX_DONE,
	TX_ABANDONED,
};

struct tx_wait {
	struct k_sem done;
	atomic_t state;
	int status;
};

struct bound_iface {
	const void *driver_data;
	const struct device *dev;
	const char *name;
	atomic_t silent;
};

K_MEM_SLAB_DEFINE_STATIC(tx_waits, sizeof(struct tx_wait), TX_WAITS, sizeof(void *));

/* CAN and CAN2 on the EPS. */
static struct bound_iface bound[2];
static size_t bound_count;

static void tx_done(const struct device *dev, int error, void *user_data)
{
	struct tx_wait *wait = user_data;

	ARG_UNUSED(dev);
	wait->status = error;
	if (atomic_cas(&wait->state, TX_PENDING, TX_DONE)) {
		k_sem_give(&wait->done);
	} else {
		k_mem_slab_free(&tx_waits, wait);
	}
}

static int send_frame(const struct device *dev, const struct can_frame *frame)
{
	const k_timepoint_t end = sys_timepoint_calc(K_MSEC(CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS));
	void *mem;

	if (k_mem_slab_alloc(&tx_waits, &mem, sys_timepoint_timeout(end)) != 0) {
		return CSP_ERR_NOBUFS;
	}

	struct tx_wait *wait = mem;

	k_sem_init(&wait->done, 0, 1);
	atomic_set(&wait->state, TX_PENDING);

	int ret = can_send(dev, frame, sys_timepoint_timeout(end), tx_done, wait);

	if (ret != 0) {
		k_mem_slab_free(&tx_waits, wait);
		return ret;
	}
	if (k_sem_take(&wait->done, sys_timepoint_timeout(end)) != 0 &&
	    atomic_cas(&wait->state, TX_PENDING, TX_ABANDONED)) {
		/* tx_done frees the wait once the frame completes or the controller stops. */
		return CSP_ERR_TIMEDOUT;
	}
	ret = wait->status;
	k_mem_slab_free(&tx_waits, wait);
	return ret;
}

static struct bound_iface *bound_of(const void *driver_data)
{
	for (size_t i = 0; i < bound_count; i++) {
		if (bound[i].driver_data == driver_data) {
			return &bound[i];
		}
	}
	return NULL;
}

/* cppcheck-suppress constParameterCallback ; the csp_can_driver_tx_t of libcsp */
static int tx_frame(void *driver_data, uint32_t id, const uint8_t *data, uint8_t dlc)
{
	struct bound_iface *const iface = bound_of(driver_data);
	struct can_frame frame = {.id = id, .dlc = dlc, .flags = CAN_FRAME_IDE};

	__ASSERT_NO_MSG(iface != NULL);
	if (dlc > CAN_MAX_DLEN) {
		return CSP_ERR_INVAL;
	}
	(void)memcpy(frame.data, data, dlc);

	const int ret = send_frame(iface->dev, &frame);

	if (ret == 0) {
		if (atomic_set(&iface->silent, 0) != 0) {
			LOG_INF("[%s] CAN frames complete again", iface->name);
		}
	} else if (ret == CSP_ERR_TIMEDOUT || ret == CSP_ERR_NOBUFS || ret == -EAGAIN) {
		if (atomic_set(&iface->silent, 1) == 0) {
			LOG_WRN("[%s] no CAN frame completed in %d ms, sends fail until one does",
				iface->name, CONFIG_ROCI_CSP_CAN_TX_TIMEOUT_MS);
		}
	} else {
		LOG_ERR("[%s] CAN frame failed, errno %d", iface->name, ret);
	}
	return ret;
}

int roci_csp_can_open(const struct device *dev, const char *name, uint16_t addr, uint32_t bitrate,
		      uint16_t filter_addr, uint16_t filter_mask, csp_iface_t **iface)
{
	__ASSERT_NO_MSG(iface != NULL);
	if (bound_count == ARRAY_SIZE(bound)) {
		return CSP_ERR_NOMEM;
	}

	const int ret = csp_can_open_and_add_interface(dev, name, addr, bitrate, filter_addr,
						       filter_mask, iface);

	if (ret != CSP_ERR_NONE) {
		return ret;
	}

	struct bound_iface *const slot = &bound[bound_count];
	csp_can_interface_data_t *const ifdata = (*iface)->interface_data;

	slot->driver_data = (*iface)->driver_data;
	slot->dev = dev;
	slot->name = (*iface)->name;
	bound_count++;
	ifdata->tx_func = tx_frame;
	return CSP_ERR_NONE;
}
