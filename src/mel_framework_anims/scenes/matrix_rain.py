"""Cascading character streams inspired by phosphor terminals."""

from __future__ import annotations

from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene

_SPEEDS = (2, 3, 2, 4, 3, 2, 5, 3, 4)
_OFFSETS = (5, 21, 12, 30, 1, 17, 26, 9, 33)


@scene("matrix-rain")
def matrix_rain() -> Iterator[Frame]:
    """Drop bright character heads with flickering segmented tails."""
    tick = 0
    while True:
        frame = Frame.blank()
        for x in range(frame.width):
            speed = _SPEEDS[x % len(_SPEEDS)]
            head = (_OFFSETS[x % len(_OFFSETS)] + tick * speed // 2) % (frame.height + 18) - 9
            length = 7 + (x * 5) % 9
            for distance in range(length):
                y = head - distance
                if 0 <= y < frame.height:
                    # Gaps turn each stream into changing pseudo-glyph strokes.
                    glyph = (x * 13 + y * 7 + tick // 3) % 6
                    if distance == 0:
                        level = 255
                    elif glyph == 0:
                        continue
                    else:
                        level = max(18, 190 - distance * 18)
                    frame.dot(x, y, level)
                    if glyph in (2, 4) and x + 1 < frame.width and distance > 1:
                        frame.dot(x + 1, y, level // 3)
        yield frame
        tick += 1
