"""Layered aurora curtains."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene


@scene("aurora")
def aurora() -> Iterator[Frame]:
    """Fold luminous ribbons through one another like polar light."""
    tick = 0
    while True:
        frame = Frame.blank()
        for y in range(frame.height):
            for x in range(frame.width):
                value = 0.0
                for band, level in ((0, 180), (1, 125), (2, 80)):
                    center = 7 + band * 8 + 4 * math.sin(x / 3.2 + tick / (20 + band * 7) + band)
                    center += 2 * math.sin(x / 1.7 - tick / 31)
                    distance = abs(y - center)
                    value += max(0, level - distance * (48 - band * 7))
                shimmer = 0.65 + 0.35 * math.sin(x * 1.9 + y * 0.7 + tick / 3) ** 2
                level = round(min(255, value * shimmer))
                if level > 14:
                    frame.dot(x, y, level)
        yield frame
        tick += 1
