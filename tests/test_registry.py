import unittest

from mel_framework_anims import scenes  # noqa: F401
from mel_framework_anims.registry import create, names


class RegistryTests(unittest.TestCase):
    def test_built_in_scene_is_registered_and_yields_frames(self):
        self.assertEqual(
            names(),
            (
                "aurora",
                "barber-pole",
                "burning-fuse",
                "electric-storm",
                "floating-spheres",
                "lava-lamp",
                "lightning-strike",
                "matrix-rain",
                "meshed-gears",
                "pachinko",
                "panels",
                "pinball",
                "ramp-roll",
                "rotating-checkerboard",
                "square-painter",
                "squares",
                "star-wars-kid",
                "t-maze",
                "tactical-map",
                "tetris",
                "water-wheel",
            ),
        )
        for name in names():
            frame = next(iter(create(name)))
            self.assertEqual((frame.width, frame.height), (18, 34))

    def test_lava_lamp_moves_and_uses_grayscale(self):
        frames = iter(create("lava-lamp"))
        first = next(frames)
        later = first
        for _ in range(24):
            later = next(frames)
        self.assertNotEqual(first.pixels, later.pixels)
        self.assertTrue(any(0 < value < 255 for row in first.pixels for value in row))

    def test_barber_pole_is_strictly_black_and_white(self):
        frame = next(iter(create("barber-pole")))
        self.assertEqual({value for row in frame.pixels for value in row}, {0, 255})

    def test_all_scenes_animate_and_stay_in_grayscale_range(self):
        for name in names():
            frames = iter(create(name))
            first = next(frames)
            later = first
            for _ in range(12):
                later = next(frames)
            self.assertNotEqual(first.pixels, later.pixels, name)
            self.assertTrue(all(0 <= value <= 255 for row in later.pixels for value in row), name)

    def test_new_scenes_remain_active_over_a_full_playlist_slot(self):
        for name in ("t-maze", "lightning-strike", "square-painter", "ramp-roll",
                     "tetris", "pachinko", "pinball", "water-wheel"):
            with self.subTest(name=name):
                frames = iter(create(name))
                lit_counts = []
                distinct = set()
                for _ in range(240):
                    frame = next(frames)
                    pixels = tuple(value for row in frame.pixels for value in row)
                    lit_counts.append(sum(value > 0 for value in pixels))
                    distinct.add(pixels)
                self.assertGreater(len(distinct), 12)
                self.assertGreater(max(lit_counts), 8)


if __name__ == "__main__":
    unittest.main()
