import unittest

from mel_framework_anims.animation import hold, repeat, sequence, transition
from mel_framework_anims.frame import Frame


class FrameTests(unittest.TestCase):
    def test_split_preserves_panel_pixels(self):
        frame = Frame.blank().dot(0, 0, 10).dot(9, 0, 20).dot(17, 33, 30)
        left, right = frame.split()
        self.assertEqual(left[0][0], 10)
        self.assertEqual(right[0][0], 20)
        self.assertEqual(right[33][8], 30)

    def test_blend(self):
        dark = Frame.blank(1, 1)
        bright = Frame.blank(1, 1).dot(0, 0)
        self.assertEqual(Frame.blend(dark, bright, 0.5).pixels, [[128]])

    def test_composition(self):
        a = Frame.blank(1, 1).dot(0, 0, 10)
        b = Frame.blank(1, 1).dot(0, 0, 20)
        frames = list(sequence(hold(a, 2), hold(b, 1)))
        self.assertEqual([frame.pixels[0][0] for frame in frames], [10, 10, 20])

    def test_repeat_uses_fresh_generator(self):
        frame = Frame.blank(1, 1).dot(0, 0, 7)
        self.assertEqual(len(list(repeat(lambda: hold(frame, 2), times=3))), 6)

    def test_transition_reaches_destination(self):
        a = Frame.blank(1, 1)
        b = Frame.blank(1, 1).dot(0, 0, 255)
        self.assertEqual([f.pixels[0][0] for f in transition(a, b, 2)], [128, 255])


if __name__ == "__main__":
    unittest.main()

