"""Linux control client for the native matrix firmware (protocol v1)."""
from __future__ import annotations

import argparse
import binascii
import fcntl
import os
import select
import struct
import time
import tty
from contextlib import ExitStack
from pathlib import Path

MAGIC = b"MF"
MAX_PAYLOAD = 640
HEADER = struct.Struct("<2sBBHH")


def encode(op: int, seq: int, payload: bytes = b"") -> bytes:
    if len(payload) > MAX_PAYLOAD:
        raise ValueError("payload too large")
    frame = HEADER.pack(MAGIC, 1, op, seq, len(payload)) + payload
    return frame + struct.pack("<H", binascii.crc_hqx(frame[2:], 0xffff))


class Decoder:
    def __init__(self):
        self.buffer = bytearray()

    def feed(self, data: bytes):
        self.buffer.extend(data)
        while len(self.buffer) >= 2:
            if self.buffer[:2] != MAGIC:
                del self.buffer[0]
                continue
            if len(self.buffer) < HEADER.size:
                break
            _, version, op, seq, size = HEADER.unpack_from(self.buffer)
            if version != 1 or size > MAX_PAYLOAD:
                del self.buffer[0]
                continue
            total = HEADER.size + size + 2
            if len(self.buffer) < total:
                break
            frame = bytes(self.buffer[:total])
            if binascii.crc_hqx(frame[2:-2], 0xffff) != int.from_bytes(frame[-2:], "little"):
                del self.buffer[0]
                continue
            del self.buffer[:total]
            yield op, seq, frame[HEADER.size:-2]


def now_us():
    return time.monotonic_ns() // 1000


class Device:
    def __init__(self, path: str):
        self.path = path
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            tty.setraw(self.fd)
        except BaseException:
            os.close(self.fd)
            raise
        self.seq = int.from_bytes(os.urandom(2), "little")
        self.decoder = Decoder()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        os.close(self.fd)

    def request(self, op: int, payload: bytes = b"", timeout: float = 1.0) -> bytes:
        self.seq = (self.seq + 1) & 0xffff
        pending = memoryview(encode(op, self.seq, payload))
        deadline = time.monotonic() + timeout
        while pending:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([], [self.fd], [], remaining)[1]:
                raise TimeoutError(f"{self.path}: write timeout")
            try:
                pending = pending[os.write(self.fd, pending):]
            except BlockingIOError:
                continue
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([self.fd], [], [], remaining)[0]:
                raise TimeoutError(f"{self.path}: opcode {op} timeout")
            try:
                data = os.read(self.fd, 1024)
            except BlockingIOError:
                continue
            if not data:
                raise OSError(f"{self.path}: disconnected")
            for response, seq, body in self.decoder.feed(data):
                if response == (op | 0x80) and seq == self.seq:
                    if not body or body[0]:
                        raise RuntimeError(f"{self.path}: opcode {op} rejected: {body[:1].hex()}")
                    return body[1:]

    def identify(self):
        if self.request(1) != bytes((1, 18, 34)):
            raise RuntimeError(f"{self.path}: incompatible firmware")

    def scenes(self):
        return self.request(7).decode("ascii").rstrip("\0").split("\0")

    def clock(self, samples=8):
        measurements = []
        for _ in range(samples):
            start = now_us()
            remote, = struct.unpack("<Q", self.request(6))
            end = now_us()
            measurements.append((end - start, remote - (start + end) // 2))
        return min(measurements)

    def status(self):
        scene, side, fps, start, pending = struct.unpack("<BBHQB", self.request(3))
        return dict(scene=scene, side=side, fps=fps, start_us=start, pending=bool(pending))


def discover():
    # Only probe the specifically named custom firmware USB product.
    return sorted(str(p) for p in Path("/dev/serial/by-id").glob("*Mel_Matrix*"))


def switch(devices, scene, lead_us=500_000):
    ids = [d.scenes().index(scene) for d in devices]
    clocks = [d.clock() for d in devices]
    target = now_us() + lead_us
    accepted = []
    try:
        for d, ident, (_, offset) in zip(devices, ids, clocks):
            d.request(2, struct.pack("<BQ", ident, target + offset))
            accepted.append(d.path)
    except Exception as exc:
        raise RuntimeError(f"Scene switch may be partial; accepted: {accepted}; reissue to resynchronize") from exc
    return clocks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", action="append", help="Explicit tty or by-id path; repeat for two panels")
    parser.add_argument("--side", type=int, choices=(0, 1), help="Assign viewport on a single device")
    parser.add_argument("--assign-pair", action="store_true", help="Assign explicit device order left then right")
    parser.add_argument("--fps", type=int, choices=range(1, 241), metavar="1..240")
    parser.add_argument("--switch", metavar="SCENE")
    parser.add_argument("--list-scenes", action="store_true")
    args = parser.parse_args()
    paths = args.device or discover()
    if not paths:
        parser.error("no Mel Matrix devices found; specify --device")
    if len(paths) > 2 or len({os.path.realpath(p) for p in paths}) != len(paths):
        parser.error("expected one or two distinct devices")
    if args.side is not None and (len(paths) != 1 or args.assign_pair):
        parser.error("--side requires one device")
    if args.assign_pair and (not args.device or len(paths) != 2):
        parser.error("--assign-pair requires two explicit --device paths in left/right order")
    with ExitStack() as stack:
        devices = [stack.enter_context(Device(path)) for path in paths]
        for d in devices:
            d.identify()
        for i, d in enumerate(devices):
            if args.assign_pair or args.side is not None:
                d.request(4, bytes((i if args.assign_pair else args.side,)))
            if args.fps is not None:
                d.request(5, struct.pack("<H", args.fps))
            if args.list_scenes:
                print(d.path, ", ".join(d.scenes()))
        if args.switch:
            for d, (rtt, offset) in zip(devices, switch(devices, args.switch)):
                print(f"{d.path}: clock RTT={rtt} us offset={offset} us")
        for d in devices:
            print(d.path, d.status())


if __name__ == "__main__":
    main()
