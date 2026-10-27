"""A checkerboard rotating beneath the display window."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene


@scene("rotating-checkerboard")
def rotating_checkerboard() -> Iterator[Frame]:
    """Rotate a crisp, high-contrast checkerboard around the canvas center."""
    tick = 0
    cell_size = 5
    while True:
        frame = Frame.blank()
        angle = math.tau * tick / 96
        cosine, sine = math.cos(angle), math.sin(angle)
        center_x = (frame.width - 1) / 2
        center_y = (frame.height - 1) / 2

        for y in range(frame.height):
            for x in range(frame.width):
                # Inverse-map each LED into the unrotated checkerboard.
                dx, dy = x - center_x, y - center_y
                source_x = cosine * dx + sine * dy
                source_y = -sine * dx + cosine * dy
                square_x = math.floor(source_x / cell_size)
                square_y = math.floor(source_y / cell_size)
                if (square_x + square_y) % 2 == 0:
                    frame.dot(x, y, 255)

        yield frame
        tick += 1
