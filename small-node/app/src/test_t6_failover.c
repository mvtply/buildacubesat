/* SPDX-License-Identifier: Apache-2.0 */

#include "test_t6_failover.h"

#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(test_t6, CONFIG_LOG_DEFAULT_LEVEL);

void test_t6_run(void)
{
	LOG_INF("=== T6: CAN Pair Failover Test ===");
	LOG_WRN("DEFERRED — requires dual CAN transceiver hardware");
	LOG_WRN("This test needs:");
	LOG_WRN("  - bacBus v4r2 with CAN_2 per bacBus connector");
	LOG_WRN("  - a node with dual CAN transceivers (EPS v2r3: 2x TCAN334G)");
	LOG_WRN("  - CAN1 (PB8/PB9) + CAN2 (PB12/PB13) on STM32F405");
	LOG_INF("T6 SKIPPED");
}
