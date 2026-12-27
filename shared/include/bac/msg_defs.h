/* SPDX-License-Identifier: Apache-2.0 */
/**
 * @file msg_defs.h
 * @brief Common message structures shared between MCU firmware and SBC.
 *
 * All structs in this file are packed and use fixed-width types to ensure
 * identical layout on ARM Cortex-M4 (MCU) and ARM Cortex-A76 (SBC).
 * Every packed struct carries a static_assert on its wire size.
 *
 * Integer fixed-point units are used throughout (millivolts, milliamps, etc.)
 * to avoid floating-point representation issues across architectures.
 */

#ifndef BAC_MSG_DEFS_H
#define BAC_MSG_DEFS_H

#include <stdint.h>
#include <assert.h>  /* static_assert: C11 macro / C++ keyword */

/* picolibc's <assert.h> only defines the static_assert macro in C11+ mode (it
 * guards on __STDC_VERSION__ >= 201112L); newlib was more lenient. Fall back to
 * the _Static_assert keyword (a GCC built-in available since gnu99) so this
 * shared header builds under any C standard and either libc. In C++,
 * static_assert is a language keyword, so the guard is skipped there. */
#if !defined(__cplusplus) && !defined(static_assert)
#define static_assert _Static_assert
#endif

/* ------------------------------------------------------------------ */
/*  Enumerations                                                      */
/* ------------------------------------------------------------------ */

/** Node operating states. */
enum bac_node_state {
	BAC_STATE_BOOT    = 0,  /**< Initial boot / self-test            */
	BAC_STATE_NOMINAL = 1,  /**< Normal operation                    */
	BAC_STATE_SAFE    = 2,  /**< Safe mode (reduced function)        */
	BAC_STATE_ERROR   = 3,  /**< Unrecoverable error detected        */
};

/** GNSS fix status. */
enum bac_gnss_fix {
	BAC_GNSS_NO_FIX = 0,
	BAC_GNSS_FIX_2D = 2,
	BAC_GNSS_FIX_3D = 3,
};

/** FDIR alert severity levels. */
enum bac_fdir_severity {
	BAC_FDIR_INFO     = 0,  /**< Informational                      */
	BAC_FDIR_WARNING  = 1,  /**< Warning — degraded but functional   */
	BAC_FDIR_ERROR    = 2,  /**< Error — action required             */
	BAC_FDIR_CRITICAL = 3,  /**< Critical — immediate intervention   */
};

/** Time source identifiers. */
enum bac_time_source {
	BAC_TIME_RTC  = 0,      /**< On-board RTC                        */
	BAC_TIME_GNSS = 1,      /**< GNSS-derived time                   */
	BAC_TIME_GND  = 2,      /**< Ground-uploaded time                */
};

/** Power alert types. */
enum bac_pwr_alert_type {
	BAC_PWR_UNDER_VOLTAGE = 0,
	BAC_PWR_OVER_VOLTAGE  = 1,
	BAC_PWR_OVER_CURRENT  = 2,
	BAC_PWR_OVER_TEMP     = 3,
};

/** Power rail identifiers (bacBus v4r2). */
enum bac_pwr_rail {
	BAC_RAIL_3V3_MAIN = 0,  /**< Regulated 3.3 V (pins 24–29)       */
	BAC_RAIL_3V3_BKP  = 1,  /**< Always-on backup 3.3 V (pin 35)     */
	BAC_RAIL_VBAT     = 2,  /**< Raw battery voltage (pins 38–41)    */
	BAC_RAIL_5V_MAIN  = 3,  /**< Regulated 5 V (pins 64–67)          */
};

/* ------------------------------------------------------------------ */
/*  Heartbeat (BAC_PORT_HEARTBEAT — 11 bytes)                         */
/* ------------------------------------------------------------------ */

/**
 * @brief Heartbeat payload (11 bytes).
 *
 * Sent periodically by each node to announce liveness.
 * Defined in TN-001 §5.3.2.
 */
struct __attribute__((packed)) bac_heartbeat_msg {
	uint8_t  node_state;   /**< FSM state of the sending node              */
	uint16_t error_count;  /**< Cumulative error counter                   */
	uint32_t uptime_s;     /**< Seconds since last boot                    */
	uint32_t seq;          /**< Monotonic sequence number                  */
};

static_assert(sizeof(struct bac_heartbeat_msg) == 11, "bac_heartbeat_msg must be exactly 11 bytes (TN-001 §5.3.2 wire format)");

/* ------------------------------------------------------------------ */
/*  Housekeeping — full MCU packet (BAC_PORT_HK — 64 bytes)           */
/* ------------------------------------------------------------------ */

/**
 * @brief Full MCU housekeeping packet (64 bytes).
 *
 * Comprehensive HK including GNSS, IMU, power, and subsystem status.
 * Forces CSP fragmentation over CAN (CFP v2, ~9 CAN frames at 8-byte MTU).
 *
 * Fields ordered by descending alignment for efficient packed access.
 * All floating-point values from sensors are converted to integer
 * fixed-point on the MCU side before transmission.
 */
struct __attribute__((packed)) bac_mcu_hk_pkt {
	/* Timing (8 bytes) */
	uint32_t uptime_s;      /**< Seconds since boot                       */
	uint32_t rtc_epoch;     /**< UNIX epoch from RTC                      */

	/* Power — INA219 (6 bytes) */
	uint16_t vbus_mV;       /**< Bus voltage in millivolts                */
	int16_t  ibus_mA;       /**< Bus current in milliamps (signed: reverse current on charging) */
	uint16_t power_mW;      /**< Bus power in milliwatts                  */

	/* Temperature (4 bytes) */
	int16_t  mcu_temp_dC;   /**< MCU temperature in deci-Celsius (0.1 C)  */
	int16_t  imu_temp_dC;   /**< IMU temperature in deci-Celsius (0.1 C), 0 on a node without it */

	/* GNSS (12 bytes), 0 with BAC_GNSS_NO_FIX on a node without it */
	int32_t  gnss_lat_udeg; /**< Latitude in microdegrees                 */
	int32_t  gnss_lon_udeg; /**< Longitude in microdegrees                */
	int32_t  gnss_alt_mm;   /**< Altitude in millimeters                  */

	/* IMU — BNO086 quaternion, Q14 fixed-point (8 bytes), all four 0 on a node without it */
	int16_t  imu_quat_w;    /**< Quaternion W component (Q14)             */
	int16_t  imu_quat_x;    /**< Quaternion X component (Q14)             */
	int16_t  imu_quat_y;    /**< Quaternion Y component (Q14)             */
	int16_t  imu_quat_z;    /**< Quaternion Z component (Q14)             */

	/* CAN bus statistics (10 bytes) */
	uint32_t can_tx_count;  /**< CAN frames transmitted                   */
	uint32_t can_rx_count;  /**< CAN frames received                      */
	uint16_t can_err_count; /**< CAN error counter                        */

	/* Subsystem status (8 bytes) */
	uint16_t error_count;   /**< Cumulative error counter                 */
	uint16_t fram_usage;    /**< FRAM usage in bytes, 0 on a node without it */
	uint8_t  node_state;    /**< Operating mode (enum bac_node_state)     */
	uint8_t  gnss_fix;      /**< GNSS fix status (enum bac_gnss_fix)      */
	uint16_t seq;           /**< Monotonic sequence number                */

	/* EPS power-rail, inhibit and sensor state (8 bytes) */
	uint8_t  pwr_rail_state; /**< EPS rail enable+PGOOD bitfield (see BAC_PWR_ST_* below); 0 on non-EPS nodes */
	uint8_t  inhibit_state;  /**< EPS inhibit lines (BAC_INHIBIT_ST_* below); 0 on non-EPS nodes */
	uint16_t rf_inhibit_left_s; /**< Uptime left before RF_EN may rise (s); 0 once over */
	uint16_t hdrm_inhibit_left_s; /**< Uptime left before HDRM_EN may rise (s); 0 once over */
	uint8_t  eps_status;     /**< EPS input, RTC and BOR state (BAC_EPS_ST_* below); 0 on non-EPS nodes */
	uint8_t  sensor_stale;   /**< Sensors without a reading for this packet (BAC_HK_STALE_* below) */
};

static_assert(sizeof(struct bac_mcu_hk_pkt) == 64, "bac_mcu_hk_pkt must be exactly 64 bytes (forces CSP fragmentation over CAN)");

/*
 * Power-rail state bitfield carried in bac_mcu_hk_pkt.pwr_rail_state (0 on
 * non-EPS nodes). "EN" bits reflect the commanded enable state; "PGOOD" bits
 * are sampled live from the regulator modules when the byte is built. Shared
 * here (not in the EPS-only power.h) so the SBC can decode the field too.
 */
#define BAC_PWR_ST_VREG1_EN    (1U << 0) /* VREG_1 (5V) enable commanded   */
#define BAC_PWR_ST_VREG1_PGOOD (1U << 1) /* VREG_1 PGOOD asserted          */
#define BAC_PWR_ST_VREG2_EN    (1U << 2) /* VREG_2 (3V3) enable commanded  */
#define BAC_PWR_ST_VREG2_PGOOD (1U << 3) /* VREG_2 PGOOD asserted          */
#define BAC_PWR_ST_BKP_EN      (1U << 4) /* 3V3_BKP enable commanded       */
#define BAC_PWR_ST_CHG_EN      (1U << 5) /* Battery charger enabled        */
#define BAC_PWR_ST_CHARGING    (1U << 6) /* Charger STAT low (charging)    */

/* Inhibit line bitfield carried in bac_mcu_hk_pkt.inhibit_state (0 on non-EPS nodes). */
#define BAC_INHIBIT_ST_RF_EN         (1U << 0) /* RF_EN driven high              */
#define BAC_INHIBIT_ST_RF_FORCED_LOW (1U << 1) /* RF_EN forced low by command    */
#define BAC_INHIBIT_ST_HDRM_EN         (1U << 2) /* HDRM_EN driven high           */
#define BAC_INHIBIT_ST_HDRM_FORCED_LOW (1U << 3) /* HDRM_EN forced low by command */

/* EPS status bitfield carried in bac_mcu_hk_pkt.eps_status (0 on non-EPS nodes). */
#define BAC_EPS_ST_VIN_USB       (1U << 0) /* Power mux on USB (VIN_STAT), else on VPV  */
#define BAC_EPS_ST_RTC_SRC_SHIFT 1U        /* 2 bits: 0 no clock, 1 LSE, 2 LSI, 3 HSE   */
#define BAC_EPS_ST_RTC_SRC_MASK  (3U << BAC_EPS_ST_RTC_SRC_SHIFT)
#define BAC_EPS_ST_RTC_KEPT      (1U << 3) /* RTC time survived the last reset          */
#define BAC_EPS_ST_BOR_SHIFT     4U        /* 2 bits: BOR level, 0 off, 1 to 3          */
#define BAC_EPS_ST_BOR_MASK      (3U << BAC_EPS_ST_BOR_SHIFT)

/* Bits of bac_mcu_hk_pkt.sensor_stale: no reading, the field repeats the last good one or is 0. */
#define BAC_HK_STALE_TEMP    (1U << 0) /* mcu_temp_dC, TMP1075              */
#define BAC_HK_STALE_VBUS    (1U << 1) /* vbus_mV, ADS1115                  */
#define BAC_HK_STALE_CHARGER (1U << 2) /* ibus_mA and power_mW, charger INA219 */
#define BAC_HK_STALE_3V3     (1U << 3) /* 3.3 V rail INA219, no field in the packet */
#define BAC_HK_STALE_5V      (1U << 4) /* 5 V rail INA219, no field in the packet */

/* ------------------------------------------------------------------ */
/*  FDIR alert (BAC_PORT_FDIR — 12 bytes)                             */
/* ------------------------------------------------------------------ */

/**
 * @brief FDIR anomaly alert message (12 bytes).
 *
 * Sent by any node when an anomaly is detected. The SBC logs
 * these and may trigger autonomous safing actions.
 */
struct __attribute__((packed)) bac_fdir_alert {
	uint8_t  severity;     /**< Alert level (enum bac_fdir_severity)      */
	uint8_t  subsystem;    /**< Originating subsystem identifier          */
	uint16_t error_code;   /**< Error identifier                          */
	uint32_t timestamp_s;  /**< Seconds since boot                        */
	uint32_t context;      /**< Error-specific context value              */
};

static_assert(sizeof(struct bac_fdir_alert) == 12, "bac_fdir_alert must be exactly 12 bytes (SBC/MCU wire format)");

/* ------------------------------------------------------------------ */
/*  Time distribution (BAC_PORT_TIME — 10 bytes)                      */
/* ------------------------------------------------------------------ */

/**
 * @brief Time distribution message (10 bytes).
 *
 * Broadcast by the SBC to synchronize time across MCU nodes.
 */
struct __attribute__((packed)) bac_time_msg {
	uint32_t epoch;        /**< UNIX epoch seconds                        */
	uint32_t subsec_us;    /**< Sub-second microseconds                   */
	uint8_t  source;       /**< Time source (enum bac_time_source)        */
	uint8_t  accuracy;     /**< Estimated accuracy class (0 = best)       */
};

static_assert(sizeof(struct bac_time_msg) == 10, "bac_time_msg must be exactly 10 bytes (SBC/MCU wire format)");

/*
 * Epoch validity floor shared by producer and consumer of bac_time_msg: the
 * MCU time server rejects any epoch below this (a corrupt or zeroed packet
 * must not set the RTC to a nonsense past date), and the SBC skips sending
 * time while its own clock is still below it (i.e. not yet NTP/GNSS-set).
 * Floor only, no upper bound: real time is always after this, and not capping
 * the future avoids artificially limiting a long mission clock.
 */
#define BAC_TIME_EPOCH_MIN 1704067200U /* 2024-01-01T00:00:00Z */

/* ------------------------------------------------------------------ */
/*  Power alert (BAC_PORT_PWR_ALERT — 10 bytes)                       */
/* ------------------------------------------------------------------ */

/**
 * @brief Power alert notification (10 bytes).
 *
 * Sent by EPS node when a power rail exceeds configured thresholds.
 *
 * The unit of @c measured and @c threshold follows @c alert_type:
 * @li BAC_PWR_UNDER_VOLTAGE, BAC_PWR_OVER_VOLTAGE: millivolts
 * @li BAC_PWR_OVER_CURRENT: milliamps
 * @li BAC_PWR_OVER_TEMP: 0.1 C
 */
struct __attribute__((packed)) bac_pwr_alert {
	uint8_t  alert_type;   /**< Alert type (enum bac_pwr_alert_type)      */
	uint8_t  rail_id;      /**< Power rail (enum bac_pwr_rail)             */
	uint16_t measured;     /**< Measured value, unit per alert_type       */
	uint16_t threshold;    /**< Configured limit, same unit as measured   */
	uint32_t timestamp_s;  /**< Seconds since boot                        */
};

static_assert(sizeof(struct bac_pwr_alert) == 10, "bac_pwr_alert must be exactly 10 bytes (SBC/MCU wire format)");

/* ------------------------------------------------------------------ */
/*  Telecommand (BAC_PORT_CMD — 20 bytes)                             */
/* ------------------------------------------------------------------ */

/**
 * @brief Telecommand message (20 bytes).
 *
 * Forwarded by SBC (from ground uplink) to target MCU nodes.
 */
struct __attribute__((packed)) bac_cmd_msg {
	uint8_t  cmd_id;       /**< Command identifier (enum bac_cmd_id)      */
	uint8_t  target_node;  /**< Target CSP node address                   */
	uint16_t seq;          /**< Command sequence number                   */
	uint8_t  payload[16];  /**< Command-specific payload                  */
};

static_assert(sizeof(struct bac_cmd_msg) == 20, "bac_cmd_msg must be 20 bytes");

/** Telecommand identifiers carried in bac_cmd_msg.cmd_id. */
enum bac_cmd_id {
	BAC_CMD_NOP          = 0,  /**< No-op; just acknowledged             */
	BAC_CMD_SET_RAIL     = 1,  /**< payload[0]=rail (bac_pwr_rail), [1]=on */
	BAC_CMD_SET_CHARGER  = 2,  /**< payload[0]=enable                    */
	BAC_CMD_SET_LSW_DIAG = 3,  /**< payload[0]=enable                    */
	BAC_CMD_ENTER_SAFE   = 4,  /**< Enter safe mode                      */
	BAC_CMD_EXIT_SAFE    = 5,  /**< Return to nominal                    */
	BAC_CMD_REBOOT       = 6,  /**< Reboot the MCU                       */
	BAC_CMD_SET_RF_EN    = 7,  /**< payload[0]=0 forces RF_EN low, 1 lifts it */
	BAC_CMD_SET_HDRM_EN  = 8,  /**< payload[0]=0 forces HDRM_EN low, 1 lifts it */
};

/**
 * @brief Telecommand response (4 bytes), MCU -> SBC reply on the command
 * connection. `status` is 0 on success or a negative errno-style code.
 */
struct __attribute__((packed)) bac_cmd_resp {
	uint8_t  cmd_id;       /**< Echoed command identifier                 */
	uint16_t seq;          /**< Echoed command sequence number            */
	int8_t   status;       /**< 0 = OK, negative on failure               */
};

static_assert(sizeof(struct bac_cmd_resp) == 4, "bac_cmd_resp must be 4 bytes");

/* ------------------------------------------------------------------ */
/*  Parameter read (BAC_PORT_PARAM)                                   */
/* ------------------------------------------------------------------ */

/*
 * Parameter identifiers for bac_param_req (SBC reads back MCU configuration).
 * Parameters are compile-time config constants only; runtime state (node mode,
 * rail-state bitfield, uptime) is telemetry and lives in bac_mcu_hk_pkt, not
 * here, so ground reads it from housekeeping rather than the param port.
 */
enum bac_param_id {
	/* Service config (0x10..) */
	BAC_PARAM_RAIL_MON_MS = 0x10,  /**< Rail monitor interval (ms)          */
	BAC_PARAM_RAIL_RETRIES = 0x11, /**< Rail recovery retries               */
	BAC_PARAM_PGOOD_TO_MS = 0x12,  /**< Rail PGOOD timeout (ms)             */
	BAC_PARAM_HK_PUB_MS = 0x13,    /**< HK publish interval (ms)            */
	/* Power thresholds (0x20..) */
	BAC_PARAM_3V3_UV_MV = 0x20,
	BAC_PARAM_3V3_OV_MV = 0x21,
	BAC_PARAM_3V3_OC_MA = 0x22,
	BAC_PARAM_5V_UV_MV = 0x23,
	BAC_PARAM_5V_OV_MV = 0x24,
	BAC_PARAM_5V_OC_MA = 0x25,
	BAC_PARAM_BAT_UV_MV = 0x26,
	BAC_PARAM_BAT_OV_MV = 0x27,
	BAC_PARAM_OT_MC = 0x28,
	/* INA219 current-sense range (0x30..), full scale in mA */
	BAC_PARAM_RANGE_3V3_MA = 0x30,
	BAC_PARAM_RANGE_CHG_MA = 0x31,
	BAC_PARAM_RANGE_5V_MA = 0x32,
};

/** Parameter read request (2 bytes), SBC -> MCU on BAC_PORT_PARAM. */
struct __attribute__((packed)) bac_param_req {
	uint16_t param_id; /**< Parameter identifier (enum bac_param_id) */
};

static_assert(sizeof(struct bac_param_req) == 2, "bac_param_req must be 2 bytes");

/** Parameter read response (8 bytes), MCU -> SBC reply. */
struct __attribute__((packed)) bac_param_resp {
	uint16_t param_id; /**< Echoed parameter identifier               */
	int8_t   status;   /**< 0 = OK, negative if unknown/unsupported    */
	uint8_t  _pad;     /**< Reserved (alignment)                       */
	int32_t  value;    /**< Parameter value                           */
};

static_assert(sizeof(struct bac_param_resp) == 8, "bac_param_resp must be 8 bytes");

#endif /* BAC_MSG_DEFS_H */
