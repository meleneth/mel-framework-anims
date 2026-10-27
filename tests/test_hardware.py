import unittest

from mel_framework_anims.frame import Frame
from mel_framework_anims.hardware import Display


class FakeMatrix:
    def __init__(self):
        self.pixels = None

    def display(self, pixels):
        self.pixels = pixels


class DisplayTests(unittest.TestCase):
    def test_reverse_panels_swaps_logical_halves(self):
        display = object.__new__(Display)
        display.matrices = [FakeMatrix(), FakeMatrix()]
        display.reverse_panels = True
        frame = Frame.blank().dot(0, 0, 10).dot(9, 0, 20)

        display.show(frame)

        self.assertEqual(display.matrices[0].pixels[0][0], 20)
        self.assertEqual(display.matrices[1].pixels[0][0], 10)


if __name__ == "__main__":
    unittest.main()
