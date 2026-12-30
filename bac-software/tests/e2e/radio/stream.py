#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Explicit lab TCP/CSP and TCP/UART adapters. No direct SBC/GDS connection.

Streaming zlib compression is a lab workaround for CCSDS idle padding versus
Renode's slower virtual clock, not the proposed flight encoding.
"""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import select
import socket
import struct
import time
import zlib


def connect(host, port):
    deadline = time.monotonic() + 120
    while True:
        try:
            return socket.create_connection((host, port), timeout=5)
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.5)


def decode_reply(reply, sequence, received, pending):
    """Validate a single host-RPC reply before acknowledging or delivering bytes."""
    if len(reply) < 7:
        raise RuntimeError('Short RPC response')
    accepted, incoming, length, error = struct.unpack('<HHBh', reply[:7])
    if error or length > 200 or len(reply) != 7 + length:
        raise RuntimeError(f'RPC failed or malformed: status={error} length={length}')
    if accepted > sequence:
        raise RuntimeError('Unexpected host acceptance sequence')
    if length and incoming == 0:
        raise RuntimeError('Unexpected host delivery sequence')
    minimum = sequence - 1 if pending else sequence
    if accepted < minimum or incoming < received:
        return None  # A delayed reply must not roll progress back or deliver twice.
    if length:
        if incoming != received and (received == 65535 or incoming != received + 1):
            raise RuntimeError('Unexpected host delivery sequence')
    elif incoming != received:
        raise RuntimeError('Host delivery sequence advanced without payload')
    return accepted, incoming, reply[7:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['sbc', 'ground'])
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--library', default='/work/build/forward-adapter/libforward_csp.so')
    parser.add_argument('--vcan', default='vcan0')
    parser.add_argument('--address', type=int, default=8)
    parser.add_argument('--gds-host', default='bac-gds')
    args = parser.parse_args()
    if args.mode == 'sbc':
        library = ctypes.CDLL(args.library)
        library.forward_lab_init.argtypes = [ctypes.c_char_p, ctypes.c_uint16]
        library.forward_lab_rpc.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p]
        if library.forward_lab_init(args.vcan.encode(), args.address) != 0:
            raise RuntimeError('CSP endpoint 26 initialization failed')
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(('127.0.0.1', 50010))
            listener.listen(1)
            stream, _ = listener.accept()
        def exchange(request):
            response = ctypes.create_string_buffer(207)
            count = library.forward_lab_rpc(request, len(request), response)
            return response.raw[:count] if count >= 7 else None
    else:
        serial = connect('127.0.0.1', 3462)
        serial.settimeout(30)
        reader = serial.makefile('rb')
        stream = connect(args.gds_host, 50000)
        def exchange(request):
            serial.sendall(request.hex().encode() + b'\n')
            line = reader.readline(416)
            if not line:
                raise RuntimeError('Ground data UART disconnected')
            return bytes.fromhex(line.decode().strip())
    stream.settimeout(30)
    print(f'FORWARD_ADAPTER_READY mode={args.mode}', flush=True)
    encoder, decoder = zlib.compressobj(), zlib.decompressobj()
    source_hash, received_hash = hashlib.sha256(), hashlib.sha256()
    source_count = received_count = sent_count = retries = 0
    sequence = received = 0
    pending = backlog = b''
    last_report = 0.0
    last_reply = time.monotonic()
    checkpoints = (args.out / f'{args.mode}-checkpoints.jsonl').open('a', buffering=1)
    def checkpoint(direction, count, digest):
        checkpoints.write(json.dumps(dict(direction=direction, count=count, sha256=digest)) + '\n')
    while True:
        if not pending:
            if not backlog and select.select([stream], [], [], 0)[0]:
                raw = stream.recv(1024)
                if not raw:
                    raise RuntimeError('TCP session closed; restart the entire bench')
                source_count += len(raw)
                source_hash.update(raw)
                checkpoint('source', source_count, source_hash.hexdigest())
                backlog = encoder.compress(raw) + encoder.flush(zlib.Z_SYNC_FLUSH)
            if backlog:
                pending, backlog = backlog[:200], backlog[200:]
                if sequence == 65535:
                    raise RuntimeError("Host sequence exhausted; restart both endpoints")
                sequence += 1
        reply = exchange(struct.pack('<HHB', sequence, received, len(pending)) + pending)
        decoded = None if reply is None else decode_reply(reply, sequence, received, bool(pending))
        if decoded is None:
            if time.monotonic() - last_reply > 60:
                raise RuntimeError("Host RPC has made no valid reply for 60 host seconds")
            retries += 1
            time.sleep(0.02)
            continue
        last_reply = time.monotonic()
        accepted, incoming, payload = decoded
        if pending and accepted == sequence:
            sent_count += len(pending)
            pending = b''
        if payload:
            if incoming != received:
                raw = decoder.decompress(payload, 4096)
                if decoder.unconsumed_tail:
                    raise RuntimeError('Lab decompression limit exceeded')
                stream.sendall(raw)
                received_count += len(raw)
                received_hash.update(raw)
                received = incoming
                checkpoint('received', received_count, received_hash.hexdigest())
        if time.monotonic() - last_report > 1:
            status = dict(mode=args.mode, source_bytes=source_count, received_bytes=received_count,
                          accepted_compressed_bytes=sent_count, rpc_retries=retries)
            temporary = args.out / f'{args.mode}-status.tmp'
            temporary.write_text(json.dumps(status))
            temporary.replace(args.out / f'{args.mode}-status.json')
            last_report = time.monotonic()
        time.sleep(0.005)


if __name__ == '__main__':
    main()
