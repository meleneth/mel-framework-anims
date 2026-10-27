"""A luminous brush paints interlocking geometric squares."""

from __future__ import annotations

from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene

Point = tuple[int, int]


def _perimeter(x: int, y: int, size: int) -> list[Point]:
    top = [(px, y) for px in range(x, x + size)]
    right = [(x + size - 1, py) for py in range(y + 1, y + size)]
    bottom = [(px, y + size - 1) for px in range(x + size - 2, x - 1, -1)]
    left = [(x, py) for py in range(y + size - 2, y, -1)]
    return top + right + bottom + left


_SQUARES = (
    (1, 1, 7), (10, 1, 7), (5, 6, 8), (1, 13, 7), (10, 13, 7),
    (5, 18, 8), (1, 26, 7), (10, 26, 7),
)
_PATH = [point for square in _SQUARES for point in _perimeter(*square)]


@scene("square-painter")
def square_painter() -> Iterator[Frame]:
    """Trace overlapping square outlines, retaining a softly fading painted history."""
    tick = 0
    trail = 112
    while True:
        frame = Frame.blank()
        head = (tick * 3) % (len(_PATH) + trail)
        for index, point in enumerate(_PATH):
            age = head - index
            if 0 <= age < trail:
                level = max(24, 220 - age * 2)
                frame.dot(*point, level)
        if head < len(_PATH):
            x, y = _PATH[head]
            frame.dot(x, y, 255)
            frame.dot(x - 1, y, 85).dot(x + 1, y, 85)
            frame.dot(x, y - 1, 85).dot(x, y + 1, 85)
        yield frame
        tick += 1
