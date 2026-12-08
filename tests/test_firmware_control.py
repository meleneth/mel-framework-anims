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
