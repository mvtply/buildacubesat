/* SPDX-License-Identifier: Apache-2.0 */
#include <zephyr/drivers/emul.h>
#include <zephyr/drivers/i2c_emul.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/sys/byteorder.h>
#include <zephyr/ztest.h>

#define NODE        DT_NODELABEL(monitor)
#define REG_CONFIG  0
#define REG_BUS     2
#define REG_CALIB   5
#define CNVR        BIT(1)
#define WATCHDOG_MS 500

static const struct device *const sensor = DEVICE_DT_GET(NODE);
static uint16_t regs[REG_CALIB + 1];
static unsigned int bus_reads;
static bool fail_retry;
static bool preempt;

static int transfer(const struct emul *target, struct i2c_msg *msgs, int count, int addr)
{
	if (count < 1 || !msgs[0].len || (msgs[0].flags & I2C_MSG_READ)) {
		return -EINVAL;
	}

	uint8_t reg = msgs[0].buf[0];

	if (count == 1 && msgs[0].len == 3 && (reg == REG_CONFIG || reg == REG_CALIB)) {
		regs[reg] = sys_get_be16(&msgs[0].buf[1]);
		return 0;
	}

	if (count != 2 || msgs[0].len != 1 || !(msgs[1].flags & I2C_MSG_READ) || msgs[1].len != 2 ||
	    reg >= ARRAY_SIZE(regs)) {
		return -EINVAL;
	}

	if (reg == REG_BUS) {
		bus_reads++;
		if (bus_reads == 2 && fail_retry) {
			return -EIO;
		}
	}
	sys_put_be16(regs[reg], msgs[1].buf);
	if (reg == REG_BUS && bus_reads == 1 && preempt) {
		/* The conversion ends while the thread is off the CPU. */
		regs[REG_BUS] |= CNVR;
		k_sleep(K_MSEC(5));
	}
	return 0;
}

static int init_emul(const struct emul *target, const struct device *parent)
{
	return 0;
}

static const struct i2c_emul_api api = {.transfer = transfer};
EMUL_DT_DEFINE(NODE, init_emul, NULL, NULL, &api, NULL);

static struct k_thread worker;
static K_THREAD_STACK_DEFINE(stack, 2048);
static int fetch_rc;

static void fetch(void *a, void *b, void *c)
{
	int64_t start = k_uptime_get();

	fetch_rc = sensor_sample_fetch(sensor);
	printk("CNVR=%d rc=%d duration=%lld ms bus_reads=%u\n", !!(regs[REG_BUS] & CNVR), fetch_rc,
	       (long long)(k_uptime_get() - start), bus_reads);
}

static void check_fetch(bool ready, int expected)
{
	zassert_true(device_is_ready(sensor));
	bus_reads = 0;
	fail_retry = expected == -EIO;
	/* 1000 counts at 4 mV per count. Only CNVR varies between cases. */
	regs[REG_BUS] = (1000U << 3) | (ready ? CNVR : 0);
	k_thread_create(&worker, stack, K_THREAD_STACK_SIZEOF(stack), fetch, NULL, NULL, NULL,
			K_PRIO_PREEMPT(0), 0, K_NO_WAIT);
	int rc = k_thread_join(&worker, K_MSEC(WATCHDOG_MS));

	if (rc != 0) {
		k_thread_abort(&worker);
		zassert_equal(rc, -EAGAIN);
		zassert_true(bus_reads > 1);
		zassert_unreachable("Fetch still pending after %d ms, CNVR=%d, %u bus reads",
				    WATCHDOG_MS, ready, bus_reads);
	}
	zassert_equal(fetch_rc, expected);
	if (!ready) {
		zassert_true(bus_reads > 1);
	}
}

ZTEST(ina219_timeout, test_normal)
{
	struct sensor_value voltage;

	check_fetch(true, 0);
	zassert_ok(sensor_channel_get(sensor, SENSOR_CHAN_VOLTAGE, &voltage));
	zassert_equal(voltage.val1, 4);
	zassert_equal(voltage.val2, 0);
}

ZTEST(ina219_timeout, test_stuck)
{
	check_fetch(false, -ETIMEDOUT);
}

ZTEST(ina219_timeout, test_retry_error)
{
	check_fetch(false, -EIO);
}

ZTEST(ina219_timeout, test_recovery)
{
	check_fetch(false, -ETIMEDOUT);
	check_fetch(true, 0);
}

ZTEST(ina219_timeout, test_ready_while_preempted)
{
	preempt = true;
	check_fetch(false, 0);
}

/* cppcheck-suppress constParameterCallback */
static void after(void *fixture)
{
	preempt = false;
}

ZTEST_SUITE(ina219_timeout, NULL, NULL, NULL, after, NULL);
