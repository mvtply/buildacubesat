/* SPDX-License-Identifier: Apache-2.0 */

#ifndef BAC_TEST_T6_FAILOVER_H
#define BAC_TEST_T6_FAILOVER_H

/**
 * T6: CAN_1 → CAN_2 failover test (DEFERRED).
 *
 * Requires bacBus v4r2 and a node with dual CAN transceivers. The EPS Main
 * Board v2r3 provides them (2x TCAN334G), so this is deferred on the test
 * procedure rather than on hardware.
 * Will be implemented when MCU carrier boards are available.
 */
void test_t6_run(void);

#endif /* BAC_TEST_T6_FAILOVER_H */
