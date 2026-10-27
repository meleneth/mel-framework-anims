"""Twin scrolling barber poles, one on each physical LED module."""

from __future__ import annotations

from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene


@scene("barber-pole")
def barber_pole() -> Iterator[Frame]:
    """Scroll hard black-and-white diagonal bands inside bright end caps."""
    tick = 0
    while True:
        frame = Frame.blank()
        for origin in (0, 9):
            # Heavy top and bottom caps make each 9-pixel module read as a
            # complete pole instead of one continuous abstract stripe field.
            frame.rect(origin, 0, 9, 3, 255)
            frame.rect(origin + 1, 1, 7, 1, 255)
            frame.rect(origin, 31, 9, 3, 255)
            frame.rect(origin + 1, 32, 7, 1, 255)

            for y in range(3, 31):
                frame.dot(origin, y, 255)
                frame.dot(origin + 8, y, 255)
                for local_x in range(1, 8):
                    band = (local_x + y + tick // 2) % 10
                    frame.dot(origin + local_x, y, 255 if band < 5 else 0)
        yield frame
        tick += 1
