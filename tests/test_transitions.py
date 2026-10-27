import unittest

from mel_framework_anims.frame import Frame
from mel_framework_anims.transitions import create, names


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.first = Frame.blank(4, 4).rect(0, 0, 4, 4, 10)
        self.second = Frame.blank(4, 4).rect(0, 0, 4, 4, 210)

    def test_all_transitions_reach_destination(self):
        self.assertEqual(names(), ("crossfade", "dissolve", "slide", "wipe"))
        for name in names():
            with self.subTest(name=name):
                frames = list(create(name, self.first, self.second, 3))
                self.assertEqual(len(frames), 3)
                self.assertEqual(frames[-1].pixels, self.second.pixels)

    def test_wipe_moves_on_column_boundaries(self):
        frame = next(create("wipe", self.first, self.second, 4))
        self.assertEqual(frame.pixels[0], [210, 10, 10, 10])


if __name__ == "__main__":
    unittest.main()
