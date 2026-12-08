import unittest
from mel_framework_anims.firmware_control import Decoder, encode, switch
from unittest.mock import patch
import struct


class ProtocolTest(unittest.TestCase):
    def test_fragmentation_and_coalescing(self):
        a, b = encode(2, 7, b"hello"), encode(3, 8)
        decoder = Decoder()
        self.assertEqual(list(decoder.feed(a[:5])), [])
        self.assertEqual(list(decoder.feed(a[5:] + b)), [(2, 7, b"hello"), (3, 8, b"")])

    def test_crc_recovery(self):
        bad = bytearray(encode(2, 7, b"hello"))
        bad[-1] ^= 1
        self.assertEqual(list(Decoder().feed(b"noise" + bad + encode(3, 8))), [(3, 8, b"")])

    def test_known_wire(self):
        self.assertEqual(encode(1, 0)[:8], bytes.fromhex("4d46010100000000"))

    def test_shared_target(self):
        class Device:
            path = "fake"
            def __init__(self, offset):
                self.offset = offset
            def scenes(self):
                return ["panels"]
            def clock(self):
                return 100, self.offset
            def request(self, op, payload):
                self.sent = op, struct.unpack("<BQ", payload)
        a, b = Device(100), Device(200)
        with patch("mel_framework_anims.firmware_control.now_us", return_value=1000):
            switch([a,b], "panels")
        self.assertEqual(a.sent, (2, (0, 501100)))
        self.assertEqual(b.sent, (2, (0, 501200)))


    def test_benchmark(self):
        from mel_framework_anims.firmware_control import STAT_FIELDS, summarize_stats
        before = dict.fromkeys(STAT_FIELDS, 0)
        after = dict(before, uptime_us=2_000_000, rendered=240, presented=239,
                     changed_frames=12, missed=1, render_us=24000,
                     present_us=48000, i2c_us=100000)
        result = summarize_stats(before, after)
        self.assertEqual(result["render_fps"], 120)
        self.assertEqual(result["present_fps"], 119.5)
        self.assertEqual(result["changed_fps"], 6)
        self.assertEqual(result["mean_render_us"], 100)
        self.assertEqual(result["i2c_busy_pct"], 5)
        with self.assertRaises(RuntimeError):
            summarize_stats(after, before)

    def test_transition_wire(self):
        class Device:
            path = "fake"
            def scenes(self): return ["panels"]
            def clock(self): return 100, 200
            def request(self, op, payload=b""):
                if op == 12: return bytes((1,))
                self.sent = op, struct.unpack("<BQBQ", payload)
        d = Device()
        with patch("mel_framework_anims.firmware_control.now_us", return_value=1000):
            switch([d], "panels", transition="wipe", duration_us=2000000)
        self.assertEqual(d.sent, (11, (0, 501200, 2, 2000000)))
