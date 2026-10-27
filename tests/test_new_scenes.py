import unittest

from mel_framework_anims.scenes.tetris import _choose, _SHAPES, _WIDTH, _HEIGHT
from mel_framework_anims.scenes.water_wheel import Drop, _advance


class NewSceneMechanicsTests(unittest.TestCase):
    def test_water_striking_left_paddle_delivers_more_torque_than_oil(self):
        water = [Drop(5.2, 11.2, 0.0, 0.8, False)]
        oil = [Drop(5.2, 11.2, 0.0, 0.8, True)]
        self.assertGreater(_advance(water), _advance(oil))
        self.assertLess(water[0].x, 5.2)

    def test_tetris_placement_stays_inside_board(self):
        import random
        board = [[0] * _WIDTH for _ in range(_HEIGHT)]
        for shape in _SHAPES:
            rotated, x, y = _choose(board, shape, random.Random(1))
            self.assertTrue(all(0 <= x + dx < _WIDTH and 0 <= y + dy < _HEIGHT
                                for dx, dy in rotated))

    def test_tetris_resets_when_board_has_no_legal_placement(self):
        import random
        board = [[1] * _WIDTH for _ in range(_HEIGHT)]
        with self.assertRaises(ValueError):
            _choose(board, _SHAPES[0], random.Random(1))


if __name__ == "__main__":
    unittest.main()
