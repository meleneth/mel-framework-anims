"""Geometric square-panel studies."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene


def ease_in_out(value: float) -> float:
    return -(math.cos(math.pi * value) - 1) / 2


@scene("squares")
def squares() -> Iterator[Frame]:
    """A precise grid of square cells that shifts between the two modules."""
    period = 48
    while True:
        for tick in range(period):
            frame = Frame.blank()
            phase = ease_in_out(tick / (period - 1))
            offset = round(phase * 3)
            for row in range(0, frame.height, 5):
                for column in range(-4, frame.width + 4, 4):
                    x = column + (offset if (row // 5) % 2 == 0 else -offset)
                    pulse = (tick + column * 3 + row * 2) % period
                    level = 70 + round(185 * math.sin(math.pi * pulse / period) ** 2)
                    frame.rect(x, row, 3, 3, level, fill=False)
            yield frame

