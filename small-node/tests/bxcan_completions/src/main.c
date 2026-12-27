/* SPDX-License-Identifier: Apache-2.0 */
/* Fills the three transmit mailboxes of the bxCAN and counts the callbacks. */

#include <zephyr/device.h>
#include <zephyr/drivers/can.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/printk.h>

#define MAILBOXES 3

static atomic_t completed;

static void on_sent(const struct device *dev, int error, void *user_data)
{
	atomic_inc(&completed);
}

int main(void)
{
	const struct device *const can = DEVICE_DT_GET(DT_CHOSEN(zephyr_canbus));
	const struct can_frame frame = {.id = 0x100};
	enum can_state state;
	int queued = 0;

	can_start(can);
	for (int i = 0; i < MAILBOXES; i++) {
		if (can_send(can, &frame, K_NO_WAIT, on_sent, NULL) == 0) {
			queued++;
		}
	}
	printk("%d frames queued\n", queued);

	/* BacStmCan sends a held frame at a register access. */
	for (int i = 0; i < 2000 && atomic_get(&completed) < MAILBOXES; i++) {
		can_get_state(can, &state, NULL);
		k_msleep(10);
	}
	printk("%ld of %d callbacks\n", atomic_get(&completed), MAILBOXES);
	return 0;
}
