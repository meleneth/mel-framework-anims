"""A sparkling ember consumes a winding fuse."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line


def _path() -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    for y in range(2, 32):
        x = round(8.5 + 6.3 * math.sin(y / 4.2))
        if points:
            segment = Frame.blank()
            line(segment, *points[-1], x, y)
            points.extend((px, py) for py, row in enumerate(segment.pixels) for px, value in enumerate(row) if value)
        else:
            points.append((x, y))
    # Preserve the winding order while removing Bresenham join duplicates.
    return list(dict.fromkeys(points))


_FUSE = _path()


@scene("burning-fuse")
def burning_fuse() -> Iterator[Frame]:
    """Burn down a serpentine cord, throwing deterministic sparks."""
    tick = 0
    while True:
        frame = Frame.blank()
        tip = tick % (len(_FUSE) + 22)
        if tip < len(_FUSE):
            for index, (x, y) in enumerate(_FUSE[tip:]):
                frame.dot(x, y, 42 + (index % 3) * 12)
            x, y = _FUSE[tip]
            frame.dot(x, y, 255)
            for spark in range(7):
                angle = tick * 1.71 + spark * 2.39
                distance = 1 + ((tick + spark * 3) % 5)
                sx = round(x + math.cos(angle) * distance)
                sy = round(y + math.sin(angle) * distance)
                frame.dot(sx, sy, max(35, 230 - distance * 35))
        else:
            # Brief flash before the fuse grows back for another burn.
            amount = len(_FUSE) + 22 - tip
            for radius in range(max(0, amount // 3)):
                level = max(20, 210 - radius * 35)
                frame.rect(8 - radius, 16 - radius, radius * 2 + 1, radius * 2 + 1, level, fill=False)
        yield frame
        tick += 1
