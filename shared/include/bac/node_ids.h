/* SPDX-License-Identifier: Apache-2.0 */
/**
 * @file node_ids.h
 * @brief CSP node address assignments for the BAC CubeSat bus.
 *
 * Every node on the CAN bus has a unique CSP address. This file is the
 * single source of truth — included by both MCU firmware and SBC software.
 *
 * Both transports run CSP 2.0: csp_conf.version defaults to 2 and neither the
 * MCU (csp_setup.c) nor the SBC (CspInterface.cpp) changes it, so both frame
 * with CFP2. The CAN identifier carries a 14-bit destination and the full
 * 14-bit source travels in the header extension at the head of the first
 * frame's payload.
 *
 * Address 0 is reserved by libcsp for internal routing.
 *
 * Broadcast is netmask-dependent. csp_id_is_broadcast() derives a host mask
 * from the receiving interface's netmask, so the broadcast address of a
 * subnet is the all-ones host part of that subnet. Under the 8-bit netmask
 * this allocation assumes, that is address 63, and 0x3FFF is the all-subnets
 * broadcast.
 *
 * Note that neither CAN driver sets iface.netmask today. Both allocate their
 * context with calloc, so the field is 0, which collapses the host mask to
 * the full 14 bits and leaves 0x3FFF as the only address the stack treats as
 * broadcast. Reserving 63 is therefore policy that the transport does not yet
 * enforce; making it real means setting the netmask on both interfaces, which
 * also changes the subnet-broadcast filter the SocketCAN driver installs when
 * it is not promiscuous.
 *
 * One CFP2 field is narrower than the address: the sender field in the CAN
 * identifier is 6 bits (CFP2_SENDER_MASK). Delivery does not depend on it,
 * since that uses the destination and the header extension, but the receiver
 * keys its fragment reassembly on the identifier, so two nodes whose
 * addresses differ only above bit 5 would alias there. Keep node addresses
 * inside 1 to 62.
 */

#ifndef BAC_NODE_IDS_H
#define BAC_NODE_IDS_H

#define BAC_NODE_SBC    1   /**< CM5 Single Board Computer (F Prime)           */
#define BAC_NODE_MCU1   2   /**< STM32F405 MCU-1 carrier board                */
#define BAC_NODE_MCU2   3   /**< STM32F405 MCU-2 carrier board                */
#define BAC_NODE_EPS    4   /**< EPS MCU on the EPS Main Board v2r3           */
#define BAC_NODE_GND    16  /**< Ground station (via radio link)              */

#endif /* BAC_NODE_IDS_H */
