/* SPDX-License-Identifier: Apache-2.0 */

#ifndef ROCI_T6_H
#define ROCI_T6_H

#include <stdbool.h>
#include <stdint.h>

#include <zephyr/device.h>
#include <zephyr/drivers/can.h>

/** Time of an event that did not happen. */
#define ROCI_T6_NEVER INT64_MAX

enum roci_t6_verdict {
	ROCI_T6_PASS,
	ROCI_T6_NOT_READY,
	ROCI_T6_NO_BASELINE,
	ROCI_T6_NO_BUS_OFF,
	ROCI_T6_NO_SWITCH,
	ROCI_T6_NO_ACK,
	ROCI_T6_ROUTE_LEFT,
	ROCI_T6_SLOW,
};

/** Event times in microseconds from STB high on CAN1. */
struct roci_t6_timeline {
	/* cppcheck-suppress unusedStructMember ; set in roci_t6.c, read by callers */
	int64_t bus_off_us;
	/* cppcheck-suppress unusedStructMember ; set in roci_t6.c, read by callers */
	int64_t switch_us;
	/* cppcheck-suppress unusedStructMember ; set in roci_t6.c, read by callers */
	int64_t ack_us;
	/* cppcheck-suppress unusedStructMember ; set in roci_t6.c, read by callers */
	int64_t left_us;
	/* cppcheck-suppress unusedStructMember ; set in roci_t6.c, read by callers */
	uint32_t bus_off_count;
};

void roci_t6_timeline_init(struct roci_t6_timeline *tl);

/** One sample: the route is on CAN2 alone, and CAN2 has sent a packet since STB high. */
void roci_t6_sample(struct roci_t6_timeline *tl, int64_t now_us, bool on_can2, bool can2_acked);

/** First failed check in timeline order, or ROCI_T6_PASS. */
enum roci_t6_verdict roci_t6_judge(const struct roci_t6_timeline *tl, int64_t target_us);

const char *roci_t6_verdict_str(enum roci_t6_verdict verdict);

/** Takes the CAN1 states that the driver reports to the EPS node; runs in the CAN ISR. */
void roci_t6_can1_state(const struct device *dev, enum can_state state,
			struct can_bus_err_cnt err_cnt, void *user_data);

/** Runs T6 once on the running EPS node and logs the timeline and the verdict. */
enum roci_t6_verdict roci_t6_run(struct roci_t6_timeline *tl);

#endif /* ROCI_T6_H */
