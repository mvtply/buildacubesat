/* SPDX-License-Identifier: Apache-2.0 */

#include <string.h>

#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/ztest.h>

#include <csp/csp.h>

#include "csp_setup.h"
#include "services/fdir.h"

#define DEPTH      CONFIG_ROCI_FDIR_QUEUE_DEPTH
#define EARLY_CODE 0x0BEFU

static K_SEM_DEFINE(entered, 0, 1);
static K_SEM_DEFINE(release, 0, 1);
static atomic_t holding;
static atomic_t sent_count;
static struct bac_fdir_alert sent[2 * DEPTH + 4];
static bool early_went_out;

/* The bus of the test: while `holding`, a send waits until the test releases it. */
void roci_csp_send(csp_conn_t *conn, csp_packet_t *packet)
{
	ARG_UNUSED(conn);
	k_sem_give(&entered);
	if (atomic_get(&holding) != 0) {
		(void)k_sem_take(&release, K_FOREVER);
	}

	const atomic_val_t n = atomic_inc(&sent_count);

	if (n < (atomic_val_t)ARRAY_SIZE(sent)) {
		(void)memcpy(&sent[n], packet->data, sizeof(sent[0]));
	}
	csp_buffer_free(packet);
}

static bool wait_sent(atomic_val_t count)
{
	for (int i = 0; i < 200; i++) {
		if (atomic_get(&sent_count) >= count) {
			return true;
		}
		k_msleep(5);
	}
	return false;
}

static void *suite_setup(void)
{
	csp_init();
	bac_fdir_send(BAC_FDIR_INFO, 0x01, EARLY_CODE, 7U);
	roci_fdir_start();
	early_went_out = wait_sent(1) && (sent[0].error_code == EARLY_CODE);
	return NULL;
}

static void before_each(void *fixture)
{
	ARG_UNUSED(fixture);
	atomic_set(&holding, 0);
	atomic_set(&sent_count, 0);
	k_sem_reset(&entered);
	k_sem_reset(&release);
}

ZTEST(roci_fdir, test_alert_queued_before_start_goes_out)
{
	zassert_true(early_went_out,
		     "an alert raised before roci_fdir_start() must go out once it runs");
}

ZTEST(roci_fdir, test_alert_keeps_its_fields)
{
	const uint32_t raised_s = k_uptime_get_32() / 1000U;

	bac_fdir_send(BAC_FDIR_ERROR, 0x33, 0x1234, 0xA5A5A5A5U);
	zassert_true(wait_sent(1), "the alert must reach the bus");
	zassert_equal(sent[0].severity, BAC_FDIR_ERROR);
	zassert_equal(sent[0].subsystem, 0x33);
	zassert_equal(sent[0].error_code, 0x1234);
	zassert_equal(sent[0].context, 0xA5A5A5A5U);
	zassert_true(sent[0].timestamp_s >= raised_s, "timestamped when raised");
}

ZTEST(roci_fdir, test_send_returns_while_the_bus_holds)
{
	const uint16_t dropped = roci_fdir_dropped();
	const uint16_t raised = roci_fdir_error_count();

	atomic_set(&holding, 1);
	bac_fdir_send(BAC_FDIR_WARNING, 0x02, 100U, 0U);
	zassert_ok(k_sem_take(&entered, K_SECONDS(1)), "the sender must take the first alert");

	/* Each call must return while the sender holds; this thread owns the release. */
	for (uint16_t i = 0; i < DEPTH + 2U; i++) {
		bac_fdir_send(BAC_FDIR_WARNING, 0x02, (uint16_t)(101U + i), i);
	}
	zassert_equal((uint16_t)(roci_fdir_dropped() - dropped), 2U,
		      "the queue keeps DEPTH alerts and drops the rest");
	zassert_equal((uint16_t)(roci_fdir_error_count() - raised), DEPTH + 3U,
		      "every alert counts as raised, dropped or not");

	atomic_set(&holding, 0);
	k_sem_give(&release);
	zassert_true(wait_sent(1 + DEPTH), "the queued alerts go out once the bus frees");
	for (int i = 0; i <= DEPTH; i++) {
		zassert_equal(sent[i].error_code, 100U + (uint16_t)i, "alert %d out of order", i);
	}
}

ZTEST_SUITE(roci_fdir, NULL, suite_setup, before_each, NULL, NULL);
