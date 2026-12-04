/* SPDX-License-Identifier: Apache-2.0 */
#include "roci_radio_link.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

static struct roci_link a, b;
static uint64_t now;
static uint8_t frame[ROCI_LINK_FRAME_MAX];

static void step(struct roci_link *from, struct roci_link *to, bool drop, bool corrupt)
{
	int length = roci_link_next(from, now, frame, sizeof(frame));

	assert(length >= 0);
	if (length > 0 && !drop) {
		if (corrupt) {
			frame[(size_t)length - 1U] ^= 0x80U;
			assert(roci_link_input(to, frame, (size_t)length) == -EBADMSG);
		} else {
			int result = roci_link_input(to, frame, (size_t)length);

			assert(result == 0 || result == -ENOBUFS);
		}
	}
}

static void pump(unsigned int milliseconds)
{
	uint64_t end = now + milliseconds;

	while (now < end) {
		step(&a, &b, false, false);
		step(&b, &a, false, false);
		now += 10U;
	}
}

static void setup(void)
{
	now = 0;
	assert(roci_link_init(&a, 111U) == 0);
	assert(roci_link_init(&b, 222U) == 0);
	pump(600);
	assert(a.ready && b.ready);
}

static void boundaries(void)
{
	const size_t sizes[] = {1, 191, 192, 193, ROCI_LINK_MESSAGE_MAX};
	uint8_t input[ROCI_LINK_MESSAGE_MAX], output[ROCI_LINK_MESSAGE_MAX];

	for (size_t i = 0; i < sizeof(input); i++) {
		input[i] = (uint8_t)i;
	}
	setup();
	for (size_t i = 0; i < sizeof(sizes) / sizeof(sizes[0]); i++) {
		assert(roci_link_submit(&a, input, sizes[i]) == 0);
		pump(300);
		assert(roci_link_receive(&b, output, sizes[i] - 1U) == -EMSGSIZE);
		assert(roci_link_receive(&b, output, sizeof(output)) == (int)sizes[i]);
		assert(memcmp(input, output, sizes[i]) == 0);
		assert(a.tx_count == 0U);
	}
	assert(a.delivered == 5U && b.received == 5U);
	assert(a.sent == 7U); /* 1+1+1+2+2 fragments, not one packet per message. */
	assert(roci_link_submit(&a, input, ROCI_LINK_MESSAGE_MAX + 1U) == -EMSGSIZE);
	puts("PASS boundaries, fragmentation and exact reassembly");
}

static void loss_and_duplicates(void)
{
	uint8_t input[ROCI_LINK_MESSAGE_MAX], output[ROCI_LINK_MESSAGE_MAX];

	memset(input, 0xA5, sizeof(input));
	setup();
	assert(roci_link_submit(&a, input, sizeof(input)) == 0);
	step(&a, &b, true, false); /* First DATA disappears. */
	pump(ROCI_LINK_RETRY_MS + 30U);
	assert(a.retries == 1U);
	pump(200);
	assert(roci_link_receive(&b, output, sizeof(output)) == (int)sizeof(input));
	assert(memcmp(input, output, sizeof(input)) == 0);
	assert(roci_link_receive(&b, output, sizeof(output)) == -EAGAIN);

	setup();
	assert(roci_link_submit(&a, input, 3) == 0);
	step(&a, &b, false, false);
	step(&b, &a, true, false); /* Commit happened, but its final ACK disappears. */
	pump(ROCI_LINK_RETRY_MS + 50U);
	assert(a.retries == 1U && b.duplicates == 1U);
	assert(a.delivered == 1U && b.received == 1U);
	assert(roci_link_receive(&b, output, sizeof(output)) == 3);
	assert(roci_link_receive(&b, output, sizeof(output)) == -EAGAIN);
	puts("PASS lost DATA, lost final ACK, retries and duplicate suppression");
}

static void corruption_and_ordering(void)
{
	uint8_t input[ROCI_LINK_MESSAGE_MAX] = {1};
	uint8_t second[ROCI_LINK_FRAME_MAX];

	setup();
	assert(roci_link_submit(&a, input, sizeof(input)) == 0);
	step(&a, &b, false, true);
	assert(b.rx_fragment == 0U && !b.ack_pending && b.invalid == 1U);
	pump(ROCI_LINK_RETRY_MS + 100U);
	assert(a.delivered == 1U && b.received == 1U);

	setup();
	assert(roci_link_submit(&a, input, sizeof(input)) == 0);
	step(&a, &b, false, false);
	step(&b, &a, false, false);
	int length = roci_link_next(&a, now, second, sizeof(second));

	assert(length > 0 && second[14] == 1U);
	b.rx_fragment = 0U; /* Same peer/session, but fragment zero has not arrived. */
	b.ack_pending = false;
	assert(roci_link_input(&b, second, (size_t)length) == -EPROTO);
	assert(b.rx_count == 0U && b.rx_fragment == 0U && !b.ack_pending);
	for (size_t i = 0; i < (size_t)length; i++) {
		assert(roci_link_input(&b, second, i) == -EBADMSG);
	}
	puts("PASS corruption, truncation and out-of-order fragments rejected");
}

static void backpressure(void)
{
	uint8_t data[ROCI_LINK_MESSAGE_MAX] = {1}, out[ROCI_LINK_MESSAGE_MAX];

	setup();
	for (unsigned int i = 0; i < ROCI_LINK_QUEUE_DEPTH; i++) {
		data[0] = (uint8_t)i;
		assert(roci_link_submit(&a, data, sizeof(data)) == 0);
	}
	assert(roci_link_submit(&a, data, sizeof(data)) == -ENOBUFS);
	pump(300);
	assert(b.rx_count == ROCI_LINK_QUEUE_DEPTH && a.tx_count == 0U);
	data[0] = 99U;
	assert(roci_link_submit(&a, data, sizeof(data)) == 0);
	pump(5000);
	assert(a.busy > 0U && a.error == 0);
	assert(a.tx_count == 1U && a.delivered == ROCI_LINK_QUEUE_DEPTH);
	assert(b.rx_count == ROCI_LINK_QUEUE_DEPTH && b.backpressure != 0U);
	assert(roci_link_receive(&b, out, sizeof(out)) == (int)sizeof(data) && out[0] == 0U);
	pump(ROCI_LINK_RETRY_MS + 100U);
	assert(a.delivered == ROCI_LINK_QUEUE_DEPTH + 1U);
	for (unsigned int i = 1; i < ROCI_LINK_QUEUE_DEPTH; i++) {
		assert(roci_link_receive(&b, out, sizeof(out)) == (int)sizeof(data) && out[0] == i);
	}
	assert(roci_link_receive(&b, out, sizeof(out)) == (int)sizeof(data) && out[0] == 99U);
	puts("PASS bounded queues, receiver backpressure and ordered delivery");
}

static void duplex(void)
{
	uint8_t left[ROCI_LINK_MESSAGE_MAX], right[ROCI_LINK_MESSAGE_MAX];
	uint8_t out[ROCI_LINK_MESSAGE_MAX];

	memset(left, 0x11, sizeof(left));
	memset(right, 0x22, sizeof(right));
	setup();
	for (unsigned int i = 0; i < ROCI_LINK_QUEUE_DEPTH; i++) {
		assert(roci_link_submit(&a, left, sizeof(left)) == 0);
		assert(roci_link_submit(&b, right, sizeof(right)) == 0);
	}
	pump(1000);
	assert(a.delivered == 4U && b.delivered == 4U);
	for (unsigned int i = 0; i < ROCI_LINK_QUEUE_DEPTH; i++) {
		assert(roci_link_receive(&a, out, sizeof(out)) == (int)sizeof(out));
		assert(memcmp(out, right, sizeof(out)) == 0);
		assert(roci_link_receive(&b, out, sizeof(out)) == (int)sizeof(out));
		assert(memcmp(out, left, sizeof(out)) == 0);
	}
	puts("PASS simultaneous bidirectional traffic and piggyback acknowledgements");
}

static void failure_and_reset(void)
{
	uint8_t data[] = {1, 2, 3};
	uint8_t old_ack[ROCI_LINK_FRAME_MAX];

	setup();
	assert(roci_link_submit(&a, data, sizeof(data)) == 0);
	for (unsigned int i = 0; i < ROCI_LINK_ATTEMPTS; i++) {
		assert(roci_link_next(&a, now, frame, sizeof(frame)) > 0);
		now += ROCI_LINK_RETRY_MS;
	}
	assert(roci_link_next(&a, now, frame, sizeof(frame)) == -ETIMEDOUT);
	assert(a.tx_count == 1U && a.delivered == 0U);
	assert(roci_link_submit(&a, data, sizeof(data)) == -ETIMEDOUT);

	setup();
	assert(roci_link_submit(&a, data, sizeof(data)) == 0);
	step(&a, &b, false, false);
	int length = roci_link_next(&b, now, old_ack, sizeof(old_ack));

	assert(length > 0);
	assert(roci_link_init(&a, 333U) == 0);
	assert(roci_link_input(&a, old_ack, (size_t)length) == -EPROTO);
	assert(a.delivered == 0U);
	assert(roci_link_next(&a, now, frame, sizeof(frame)) > 0);
	assert(roci_link_input(&b, frame, ROCI_LINK_HEADER_SIZE) == -ECONNRESET);
	assert(roci_link_receive(&b, data, sizeof(data)) == -ECONNRESET);
	puts("PASS bounded retries, explicit failure and stale-session rejection");
}

static void sequence_limit(void)
{
	uint8_t data = 42U, output = 0U;

	setup();
	a.tx_sequence = UINT16_MAX;
	b.rx_sequence = UINT16_MAX;
	assert(roci_link_submit(&a, &data, 1) == 0);
	step(&a, &b, false, false);
	step(&b, &a, true, false);
	now += ROCI_LINK_RETRY_MS;
	step(&a, &b, false, false);
	step(&b, &a, false, false);
	assert(b.duplicates == 1U && b.received == 1U);
	assert(a.delivered == 1U && a.error == -EOVERFLOW);
	assert(roci_link_receive(&b, &output, 1) == 1 && output == data);
	puts("PASS sequence exhaustion cannot alias a message or lose the final ACK");
}

static void wire_vector(void)
{
	static const uint8_t expected[] = {0x52, 0x4c, 0x01, 0x04, 0x6f, 0,    0,    0,   0, 0,
					   0,    0,    0,    0,    0,    0,    0,    0,   0, 0,
					   0,    0,    0,    0,    0x65, 0x98, 0x28, 0x70};
	roci_link_init(&a, 111U);
	assert(roci_link_next(&a, 0U, frame, sizeof(frame)) == (int)sizeof(expected));
	assert(memcmp(frame, expected, sizeof(expected)) == 0);
	puts("PASS canonical little-endian wire vector with independently calculated CRC-32");
}

static void stalled_consumer(void)
{
	uint8_t data = 1U;
	setup();
	for (unsigned int i = 0; i < ROCI_LINK_QUEUE_DEPTH; i++) {
		assert(roci_link_submit(&a, &data, 1) == 0);
	}
	pump(200);
	assert(b.rx_count == ROCI_LINK_QUEUE_DEPTH);
	assert(roci_link_submit(&a, &data, 1) == 0);
	for (unsigned int i = 0; i < ROCI_LINK_MESSAGE_TIMEOUT_MS / 10U + 100U; i++) {
		int length = roci_link_next(&a, now, frame, sizeof(frame));
		if (length < 0) {
			assert(length == -ETIMEDOUT);
			break;
		}
		if (length > 0) {
			assert(roci_link_input(&b, frame, (size_t)length) == -ENOBUFS);
		}
		step(&b, &a, false, false);
		now += 10U;
	}
	assert(a.error == -ETIMEDOUT && a.busy > 0U && a.delivered == ROCI_LINK_QUEUE_DEPTH);
	puts("PASS a permanently blocked consumer reaches the message deadline");
}

static void oversized_peer(void)
{
	/* Valid first fragment of a 500-byte message from session 111 to 222.
	 * CRC independently generated with Python zlib over bytes 0..23 + payload.
	 * It must be rejected before the first ACK, not left blocking the host RPC.
	 */
	uint8_t oversized[ROCI_LINK_FRAME_MAX] = {
		'R', 'L', 1,    1, 111, 0, 0, 0, 222, 0, 0,    0,    1,    0,
		0,   3,   0xf4, 1, 192, 0, 0, 0, 0,   0, 0x94, 0x9c, 0x32, 0x9f,
	};
	uint8_t data[200], output[200];

	memset(oversized + ROCI_LINK_HEADER_SIZE, 0xa5, ROCI_LINK_PAYLOAD_MAX);
	memset(data, 0x42, sizeof(data));
	setup();
	assert(roci_link_input(&b, oversized, sizeof(oversized)) == -EBADMSG);
	assert(!b.ack_pending && b.rx_count == 0U && b.rx_fragment == 0U);
	assert(b.partial_total == 0U && b.error == 0 && b.invalid == 1U);
	/* A bad peer message must not poison subsequent valid traffic. */
	assert(roci_link_submit(&a, data, sizeof(data)) == 0);
	pump(300);
	assert(roci_link_receive(&b, output, sizeof(output)) == (int)sizeof(data));
	assert(memcmp(data, output, sizeof(data)) == 0);
	assert(a.delivered == 1U && b.received == 1U);
	puts("PASS oversized peer rejected before acknowledgement; host-sized traffic still flows");
}

static void absent_peer(void)
{
	assert(roci_link_init(&a, 111U) == 0);
	for (unsigned int i = 0; i < ROCI_LINK_ATTEMPTS; i++) {
		/* Model the worker's one-second receive opportunities. */
		now = (uint64_t)i * 1000U;
		assert(roci_link_next(&a, now, frame, sizeof(frame)) == ROCI_LINK_HEADER_SIZE);
		assert(frame[3] == 4U); /* HELLO */
		assert(roci_link_next(&a, now + ROCI_LINK_RETRY_MS - 1U, frame, sizeof(frame)) ==
		       0);
	}
	assert(a.hello_attempts == ROCI_LINK_ATTEMPTS && !a.ready);
	now = ROCI_LINK_ATTEMPTS * 1000U;
	assert(roci_link_next(&a, now, frame, sizeof(frame)) == -ENOTCONN);
	assert(roci_link_next(&a, now + 1000U, frame, sizeof(frame)) == -ENOTCONN);
	assert(roci_link_submit(&a, (const uint8_t *)"x", 1) == -ENOTCONN);
	/* Only explicit reinitialization clears the terminal session state. */
	assert(roci_link_init(&a, 333U) == 0);
	assert(roci_link_next(&a, now, frame, sizeof(frame)) == ROCI_LINK_HEADER_SIZE);
	puts("PASS eight unanswered HELLOs end the session until explicit restart");
}

int main(int argc, char **argv)
{
	static const struct {
		const char *name;
		void (*run)(void);
	} tests[] = {{"boundaries", boundaries},
		     {"loss", loss_and_duplicates},
		     {"corruption", corruption_and_ordering},
		     {"backpressure", backpressure},
		     {"duplex", duplex},
		     {"reset", failure_and_reset},
		     {"sequence", sequence_limit},
		     {"wire", wire_vector},
		     {"stalled", stalled_consumer},
		     {"oversized", oversized_peer},
		     {"hello", absent_peer}};
	assert(roci_link_init(NULL, 1) == -EINVAL);
	assert(roci_link_init(&a, 0) == -EINVAL);
	bool found = false;
	for (size_t i = 0; i < sizeof(tests) / sizeof(tests[0]); i++) {
		if (argc == 1 || strcmp(argv[1], tests[i].name) == 0) {
			tests[i].run();
			found = true;
		}
	}
	assert(found);
	return 0;
}
