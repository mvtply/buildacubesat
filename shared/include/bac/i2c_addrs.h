/* SPDX-License-Identifier: Apache-2.0 */
/**
 * @file i2c_addrs.h
 * @brief I2C device addresses for the CM5 carrier board.
 *
 * LOCAL ONLY — bacBus v4r2 uses CAN exclusively for inter-node
 * communication.  I2C is used only for on-board sensors on the CM5
 * carrier board (BNO086 IMU).
 *
 * These addresses must match the hardware pull-up/pull-down configuration
 * on the carrier board schematic. Verify against bac-hardware before use.
 *
 * All devices share I2C bus 1 on the CM5.
 */

#ifndef BAC_I2C_ADDRS_H
#define BAC_I2C_ADDRS_H

/* --- BNO086 IMU (orientation + temperature) --- */
#define BAC_I2C_BNO086       0x4A  /**< IMU (SA0=0, default I2C address)  */

#endif /* BAC_I2C_ADDRS_H */
