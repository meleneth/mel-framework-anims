"""Linux control client for the native matrix firmware (protocol v1)."""
from __future__ import annotations

import argparse
import binascii
import fcntl
import json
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
STAT_FIELDS = ("uptime_us", "rendered", "presented", "changed_frames", "missed", "render_us", "present_us", "i2c_us", "i2c_transactions", "i2c_bytes", "i2c_errors", "decode_errors", "init_failures", "render_max_us", "present_max_us")
STAT_WIRE = struct.Struct("<" + "Q" * len(STAT_FIELDS))


def summarize_stats(before, after):
    delta = {k: after[k] - before[k] for k in STAT_FIELDS}
    cumulative = [k for k in STAT_FIELDS if not k.endswith("_max_us")]
    if any(delta[k] < 0 for k in cumulative) or delta["uptime_us"] <= 0:
        raise RuntimeError("device counters reset or clock did not advance")
    seconds = delta["uptime_us"] / 1_000_000
    rendered = delta["rendered"]
    return {
        "seconds": round(seconds, 3),
        "render_fps": round(rendered / seconds, 2),
        "present_fps": round(delta["presented"] / seconds, 2),
        "changed_fps": round(delta["changed_frames"] / seconds, 2),
        "missed": delta["missed"],
        "mean_render_us": round(delta["render_us"] / rendered, 1) if rendered else None,
        "mean_present_us": round(delta["present_us"] / rendered, 1) if rendered else None,
        "lifetime_max_render_us": after["render_max_us"],
        "lifetime_max_present_us": after["present_max_us"],
        "i2c_busy_pct": round(delta["i2c_us"] / delta["uptime_us"] * 100, 2),
        "i2c_transactions": delta["i2c_transactions"],
        "i2c_bytes": delta["i2c_bytes"],
        "i2c_errors": delta["i2c_errors"],
        "decode_errors": delta["decode_errors"],
        "init_failures": delta["init_failures"],
    }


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

    def stats(self):
        return dict(zip(STAT_FIELDS, STAT_WIRE.unpack(self.request(8))))

    def status(self):
        scene, side, fps, start, pending = struct.unpack("<BBHQB", self.request(3))
        return dict(scene=scene, side=side, fps=fps, start_us=start, pending=bool(pending))


def discover():
    # Only probe the specifically named custom firmware USB product.
    return sorted(str(p) for p in Path("/dev/serial/by-id").glob("*Mel_Matrix*"))


TRANSITIONS = ("cut", "crossfade", "wipe", "slide", "dissolve", "iris", "shutters", "ripple")


def switch(devices, scene, lead_us=500_000, transition="cut", duration_us=1_000_000):
    if transition not in TRANSITIONS or not 1 <= duration_us <= 10_000_000:
        raise ValueError("invalid transition or duration")
    if transition != "cut":
        for d in devices:
            if not (d.request(12)[0] & (4 if TRANSITIONS.index(transition) > 4 else 1)):
                raise RuntimeError(f"{d.path}: transition support unavailable")
    ids = [d.scenes().index(scene) for d in devices]
    clocks = [d.clock() for d in devices]
    target = now_us() + lead_us
    accepted = []
    try:
        for d, ident, (_, offset) in zip(devices, ids, clocks):
            if transition == "cut":
                d.request(2, struct.pack("<BQ", ident, target + offset))
            else:
                d.request(11, struct.pack("<BQBQ", ident, target + offset,
                                         TRANSITIONS.index(transition), duration_us))
            accepted.append(d.path)
    except Exception as exc:
        raise RuntimeError(f"Scene switch may be partial; accepted: {accepted}; reissue to resynchronize") from exc
    return clocks


def load_program(path):
    data = json.loads(Path(path).read_text())
    if not isinstance(data, list) or not 1 <= len(data) <= 32:
        raise ValueError("program must contain 1–32 cues")
    cues = []
    for item in data:
        if not isinstance(item, dict) or set(item) - {"scene", "seconds", "transition", "blend_seconds"}:
            raise ValueError("invalid cue fields")
        scene = item["scene"]
        mode = item.get("transition", "cut")
        if mode not in TRANSITIONS or not isinstance(scene, str):
            raise ValueError("invalid cue scene or transition")
        seconds = item["seconds"]
        blend_seconds = item.get("blend_seconds", 0)
        if (not isinstance(seconds, (int, float)) or not 0.001 <= seconds <= 3600
                or not isinstance(blend_seconds, (int, float)) or not 0 <= blend_seconds <= 10):
            raise ValueError("invalid cue duration")
        duration = round(seconds * 1000)
        blend = round(blend_seconds * 1000)
        if not 1 <= duration <= 3600000 or not 0 <= blend <= min(10000, duration) or (mode == "cut") != (blend == 0):
            raise ValueError("invalid cue duration or blend")
        cues.append((scene, TRANSITIONS.index(mode), duration, blend))
    return cues


def start_program(devices, cues, lead_us=500_000):
    payloads = []
    for device in devices:
        capability = device.request(12)[0]
        if not (capability & 2) or (any(mode > 4 for _, mode, _, _ in cues) and not (capability & 4)):
            raise RuntimeError(f"{device.path}: program capability missing")
        names = device.scenes()
        payloads.append(bytes((len(cues),)) + b"".join(
            struct.pack("<BBII", names.index(scene), mode, duration, blend)
            for scene, mode, duration, blend in cues))
    clocks = [device.clock() for device in devices]
    target = now_us() + lead_us
    accepted = []
    try:
        for device, payload, (_, offset) in zip(devices, payloads, clocks):
            device.request(13, struct.pack("<Q", target + offset) + payload)
            accepted.append(device.path)
    except Exception as exc:
        raise RuntimeError(f"Program may be partial; accepted: {accepted}; reissue to resynchronize") from exc
    return clocks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", action="append", help="Explicit tty or by-id path; repeat for two panels")
    parser.add_argument("--side", type=int, choices=(0, 1), help="Assign viewport on a single device")
    parser.add_argument("--assign-pair", action="store_true", help="Assign explicit device order left then right")
    parser.add_argument("--fps", type=int, choices=range(1, 241), metavar="1..240")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--switch", metavar="SCENE")
    selection.add_argument("--program", metavar="JSON", help="Upload a looping native animation program")
    parser.add_argument("--program-status", action="store_true")
    parser.add_argument("--transition", choices=TRANSITIONS, default="cut")
    parser.add_argument("--duration", type=float, default=1.0, help="Transition seconds (0.001–10)")
    parser.add_argument("--list-scenes", action="store_true")
    parser.add_argument("--stats", action="store_true", help="Read lifetime device counters")
    parser.add_argument("--benchmark", type=float, metavar="SECONDS", help="Measure interval performance")
    recovery = parser.add_mutually_exclusive_group()
    recovery.add_argument("--bootloader", action="store_true", help="Enter ROM BOOTSEL on one explicitly selected custom device")
    recovery.add_argument("--arm", action="store_true", help="Enable display output until reboot")
    recovery.add_argument("--disarm", action="store_true", help="Disable display output")
    args = parser.parse_args()
    if not 0.001 <= args.duration <= 10 or (args.transition != "cut" and not args.switch):
        parser.error("transition requires --switch and duration between 0.001 and 10 seconds")
    if args.bootloader and (not args.device or len(args.device) != 1 or args.side is not None or args.assign_pair or args.fps is not None or args.switch or args.program or args.program_status or args.list_scenes or args.stats or args.benchmark is not None):
        parser.error("--bootloader requires exactly one explicit --device and no other operations")
    if args.benchmark is not None and not 0.1 <= args.benchmark <= 3600:
        parser.error("--benchmark must be between 0.1 and 3600 seconds")
    cues = load_program(args.program) if args.program else None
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
        if args.bootloader:
            devices[0].request(9, b"BOOT")
            print("BOOTSEL requested; verify ROM USB enumeration before any write")
            return
        for d in devices:
            if args.arm or args.disarm:
                d.request(10, bytes((int(args.arm),)))
        for i, d in enumerate(devices):
            if args.assign_pair or args.side is not None:
                d.request(4, bytes((1-i if args.assign_pair else args.side,)))
            if args.fps is not None:
                d.request(5, struct.pack("<H", args.fps))
            if args.list_scenes:
                print(d.path, ", ".join(d.scenes()))
        if args.switch:
            for d, (rtt, offset) in zip(devices, switch(devices, args.switch, transition=args.transition, duration_us=round(args.duration * 1_000_000))):
                print(f"{d.path}: clock RTT={rtt} us offset={offset} us")
        if cues:
            for d, (rtt, offset) in zip(devices, start_program(devices, cues)):
                print(f"{d.path}: program scheduled, clock RTT={rtt} us offset={offset} us")
        if args.benchmark is not None:
            if args.switch or cues:
                time.sleep(0.6 + (args.duration if args.transition != "cut" else 0))
            before = [d.stats() for d in devices]
            time.sleep(args.benchmark)
            for d, first in zip(devices, before):
                print(d.path, summarize_stats(first, d.stats()))
        for d in devices:
            if args.stats:
                print(d.path, d.stats())
            if args.program_status:
                active, pending, epoch, scheduled = struct.unpack("<BBQQ", d.request(14))
                print(d.path, dict(program_active=bool(active), program_pending=bool(pending), epoch_us=epoch, scheduled_us=scheduled))
            print(d.path, d.status())


if __name__ == "__main__":
    main()
