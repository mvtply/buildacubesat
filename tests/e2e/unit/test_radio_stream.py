# SPDX-License-Identifier: Apache-2.0
"""Host stream adapter rejects impossible acknowledgements before delivery."""
import importlib.util
from pathlib import Path
import struct
import unittest

PATH = Path(__file__).resolve().parents[1] / 'radio/stream.py'
SPEC = importlib.util.spec_from_file_location('radio_stream', PATH)
stream = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(stream)


def reply(accepted=1, incoming=0, payload=b'', error=0):
    return struct.pack('<HHBh', accepted, incoming, len(payload), error) + payload


class RadioStreamTests(unittest.TestCase):
    def test_backpressure_and_acceptance_of_one_pending_request(self):
        for accepted in (0, 1):
            self.assertEqual(stream.decode_reply(reply(accepted), 1, 0, True), (accepted, 0, b''))

    def test_future_acceptance_is_rejected_and_stale_replies_are_ignored(self):
        with self.assertRaisesRegex(RuntimeError, 'acceptance'):
            stream.decode_reply(reply(accepted=3), 2, 0, False)
        self.assertIsNone(stream.decode_reply(reply(accepted=0), 2, 0, False))
        self.assertIsNone(stream.decode_reply(reply(accepted=2, incoming=1, payload=b'x'),
                                             2, 2, False))

    def test_valid_new_delivery_and_duplicate(self):
        data = reply(incoming=1, payload=b'compressed bytes')
        self.assertEqual(stream.decode_reply(data, 1, 0, False)[1:], (1, b'compressed bytes'))
        self.assertEqual(stream.decode_reply(data, 1, 1, False)[1], 1)

    def test_zero_sequence_payload_and_wrap_are_rejected(self):
        for received in (0, 65535):
            with self.subTest(received=received), self.assertRaisesRegex(RuntimeError, 'delivery'):
                stream.decode_reply(reply(incoming=0, payload=b'x'), 1, received, False)

    def test_missing_payload_cannot_advance_delivery(self):
        with self.assertRaisesRegex(RuntimeError, 'without payload'):
            stream.decode_reply(reply(incoming=1), 1, 0, False)

    def test_error_short_and_malformed_replies(self):
        for data in (b'abc', reply(error=-5), reply(payload=b'x')[:-1]):
            with self.subTest(data=data), self.assertRaises(RuntimeError):
                stream.decode_reply(data, 1, 0, False)
