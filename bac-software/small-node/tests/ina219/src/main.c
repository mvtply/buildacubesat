/* SPDX-License-Identifier: Apache-2.0 */

#define DT_DRV_COMPAT ti_ina219

#include <zephyr/device.h>
#include <zephyr/drivers/sensor.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/ztest.h>

#include "sensors/ina219.h"

/* Longest a held fetch waits for release. */
#define HOLD_MAX_MS 500

struct fake_ina219 {
	atomic_t inside;
	atomic_t most;
	atomic_t hold;
	struct k_sem entered;
	struct k_sem release;
};

static int fake_init(const struct device *dev)
{
	struct fake_ina219 *f = dev->data;

	k_sem_init(&f->entered, 0, 1);
	k_sem_init(&f->release, 0, 1);
	return 0;
}

static int fake_fetch(const struct device *dev, enum sensor_channel chan)
{
	struct fake_ina219 *f = dev->data;
	const atomic_val_t now = atomic_inc(&f->inside) + 1;

	ARG_UNUSED(chan);
	if (now > atomic_get(&f->most)) {
		atomic_set(&f->most, now);
	}
	k_sem_give(&f->entered);
	if (atomic_get(&f->hold) != 0) {
		(void)k_sem_take(&f->release, K_MSEC(HOLD_MAX_MS));
	}
	(void)atomic_dec(&f->inside);
	return 0;
}

static int fake_get(const struct device *dev, enum sensor_channel chan, struct sensor_value *val)
{
	ARG_UNUSED(dev);
	val->val1 = (chan == SENSOR_CHAN_VOLTAGE) ? 3 : 0;
	val->val2 = (chan == SENSOR_CHAN_VOLTAGE) ? 300000 : 500000;
	return 0;
}

static const struct sensor_driver_api fake_api = {
	.sample_fetch = fake_fetch,
	.channel_get = fake_get,
};

#define FAKE_INA219(inst)                                                                          \
	static struct fake_ina219 fake_##inst;                                                     \
	DEVICE_DT_INST_DEFINE(inst, fake_init, NULL, &fake_##inst, NULL, POST_KERNEL,              \
			      CONFIG_SENSOR_INIT_PRIORITY, &fake_api);

#define FAKE(label) ((struct fake_ina219 *)DEVICE_DT_GET(DT_NODELABEL(label))->data)

static K_THREAD_STACK_DEFINE(reader_stack, 2048);
static struct k_thread reader;
static bool reader_started;
static int reader_ret;

static void read_3v3(void *p1, void *p2, void *p3)
{
	struct bac_ina219_reading r;

	ARG_UNUSED(p1);
	ARG_UNUSED(p2);
	ARG_UNUSED(p3);
	reader_ret = bac_ina219_read(BAC_INA219_RAIL_3V3, &r);
}

/* A reader thread inside the fetch of the 3V3 sensor, held there until release is given. */
static void start_held_reader(void)
{
	atomic_set(&FAKE(ina219_3v3)->hold, 1);
	reader_ret = 1;
	reader_started = true;
	k_thread_create(&reader, reader_stack, K_THREAD_STACK_SIZEOF(reader_stack), read_3v3, NULL,
			NULL, NULL, K_PRIO_PREEMPT(1), 0, K_NO_WAIT);
	zassert_ok(k_sem_take(&FAKE(ina219_3v3)->entered, K_MSEC(100)), "the reader never fetched");
}

static void finish_reader(void)
{
	atomic_set(&FAKE(ina219_3v3)->hold, 0);
	k_sem_give(&FAKE(ina219_3v3)->release);
	zassert_ok(k_thread_join(&reader, K_MSEC(100)));
	reader_started = false;
	zassert_ok(reader_ret);
}

static void release_cb(struct k_timer *timer)
{
	ARG_UNUSED(timer);
	atomic_set(&FAKE(ina219_3v3)->hold, 0);
	k_sem_give(&FAKE(ina219_3v3)->release);
}

static K_TIMER_DEFINE(release_timer, release_cb, NULL);

static void reset(void *fixture)
{
	struct fake_ina219 *const all[] = {FAKE(ina219_3v3), FAKE(ina219_chg), FAKE(ina219_5v)};

	ARG_UNUSED(fixture);
	for (size_t i = 0; i < ARRAY_SIZE(all); i++) {
		atomic_set(&all[i]->hold, 0);
		atomic_set(&all[i]->most, 0);
		k_sem_reset(&all[i]->entered);
		k_sem_reset(&all[i]->release);
	}
}

ZTEST(roci_ina219, test_read_converts_the_sample)
{
	struct bac_ina219_reading r;

	zassert_ok(bac_ina219_read(BAC_INA219_RAIL_CHG, &r));
	zassert_equal(r.bus_mV, 3300);
	zassert_equal(r.current_mA, 500);
	zassert_equal(r.power_mW, 500);
	zassert_equal(r.status_bits, 0);
}

ZTEST(roci_ina219, test_second_read_of_a_held_sensor_gives_up_busy)
{
	struct bac_ina219_reading r;
	int64_t t0;
	int64_t waited;

	start_held_reader();
	t0 = k_uptime_get();
	zassert_equal(bac_ina219_read(BAC_INA219_RAIL_3V3, &r), -EBUSY);
	waited = k_uptime_get() - t0;
	zassert_true(waited >= 50 && waited < 100, "waited %lld ms", (long long)waited);
	zassert_equal(atomic_get(&FAKE(ina219_3v3)->most), 1,
		      "two fetches of one sensor overlapped");
	finish_reader();
}

ZTEST(roci_ina219, test_read_waits_for_a_short_fetch_of_the_same_sensor)
{
	struct bac_ina219_reading r;

	start_held_reader();
	k_timer_start(&release_timer, K_MSEC(20), K_NO_WAIT);
	zassert_ok(bac_ina219_read(BAC_INA219_RAIL_3V3, &r));
	zassert_equal(atomic_get(&FAKE(ina219_3v3)->most), 1,
		      "two fetches of one sensor overlapped");
	zassert_ok(k_thread_join(&reader, K_MSEC(100)));
	reader_started = false;
	zassert_ok(reader_ret);
}

ZTEST(roci_ina219, test_other_sensors_read_while_one_is_held)
{
	struct bac_ina219_reading r;

	start_held_reader();
	zassert_ok(bac_ina219_read(BAC_INA219_RAIL_5V, &r));
	zassert_ok(bac_ina219_read(BAC_INA219_RAIL_CHG, &r));
	finish_reader();
}

ZTEST(roci_ina219, test_bad_arguments)
{
	struct bac_ina219_reading r;

	zassert_equal(bac_ina219_read(BAC_INA219_RAIL_3V3, NULL), -EINVAL);
	zassert_equal(bac_ina219_read(BAC_INA219_RAIL_COUNT, &r), -EINVAL);
}

/* Joins a reader that a failed assertion left behind. */
static void join_reader(void *fixture)
{
	ARG_UNUSED(fixture);
	if (reader_started) {
		atomic_set(&FAKE(ina219_3v3)->hold, 0);
		k_sem_give(&FAKE(ina219_3v3)->release);
		(void)k_thread_join(&reader, K_MSEC(2 * HOLD_MAX_MS));
		reader_started = false;
	}
}

ZTEST_SUITE(roci_ina219, NULL, NULL, reset, join_reader, NULL);

DT_INST_FOREACH_STATUS_OKAY(FAKE_INA219)
