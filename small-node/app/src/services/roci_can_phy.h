/* SPDX-License-Identifier: Apache-2.0 */

#ifndef ROCI_SERVICES_CAN_PHY_H
#define ROCI_SERVICES_CAN_PHY_H

/**
 * Put both EPS CAN transceivers in standby and shutdown (STB and SHDN high).
 * @return 0, -ENODEV while a GPIO port is not ready, or the configure error.
 */
int roci_can_phy_quiet(void);

#endif /* ROCI_SERVICES_CAN_PHY_H */
