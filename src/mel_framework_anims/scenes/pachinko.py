"""Marbles scatter through a triangular peg board."""

from __future__ import annotations

import random
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene

_PEGS = tuple((float(x), float(y)) for row, y in enumerate(range(6, 27, 4))
              for x in range(3 + row % 2 * 2, 17, 4))


@scene("pachinko")
def pachinko() -> Iterator[Frame]:
    """Drop marbles through fixed pins into bins with repeatable collisions."""
    rng = random.Random(0xCA11)
    marbles: list[list[float]] = []
    bins = [0, 0, 0, 0]
    tick = 0
    while True:
        if tick % 9 == 0:
            marbles.append([8.5 + rng.uniform(-1.5, 1.5), 0.0, rng.uniform(-0.16, 0.16), 0.0])
        for marble in marbles[:]:
            marble[3] = min(1.0, marble[3] + 0.12)
            marble[0] += marble[2]
            marble[1] += marble[3]
            for px, py in _PEGS:
                dx, dy = marble[0] - px, marble[1] - py
                if dx * dx + dy * dy < 1.25 and dy > -0.5:
                    direction = 1 if dx > 0 else -1 if dx < 0 else rng.choice((-1, 1))
                    marble[2] = direction * rng.uniform(0.35, 0.65)
                    marble[3] = max(0.05, marble[3] * 0.45)
                    marble[1] = py + 1
            marble[2] *= 0.985
            if marble[0] < 1 or marble[0] > 16:
                marble[0] = min(16, max(1, marble[0]))
                marble[2] *= -0.7
            if marble[1] >= 30:
                bin_index = min(3, max(0, int((marble[0] - 1) / 4)))
                bins[bin_index] = min(3, bins[bin_index] + 1)
                marbles.remove(marble)
        if tick % 70 == 0:
            bins = [max(0, count - 1) for count in bins]

        frame = Frame.blank()
        frame.dot(8, 0, 150).dot(9, 0, 150)
        for px, py in _PEGS:
            frame.dot(round(px), round(py), 150)
        for x in (0, 4, 8, 12, 17):
            for y in range(29, 34):
                frame.dot(x, y, 75)
        for index, count in enumerate(bins):
            for y in range(33 - count, 33):
                frame.rect(index * 4 + 1, y, 3, 1, 105 + count * 40)
        for x, y, _, _ in marbles:
            frame.dot(round(x), round(y), 255)
            frame.dot(round(x), round(y) - 1, 100)
        yield frame
        tick += 1
