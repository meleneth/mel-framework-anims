"""Slow, luminous blobs rising through a lava lamp."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene

# (horizontal center, vertical phase, speed, horizontal sway, blob radius)
_BLOBS = (
    (4.0, 0.05, 0.115, 1.5, 3.7),
    (9.0, 0.38, 0.083, 2.2, 4.5),
    (14.0, 0.68, 0.101, 1.7, 3.9),
    (6.5, 0.86, 0.069, 1.2, 3.2),
)


@scene("lava-lamp")
def lava_lamp() -> Iterator[Frame]:
    """Render soft metaballs that drift upward and merge as they pass."""
    tick = 0
    while True:
        frame = Frame.blank()
        for y in range(frame.height):
            for x in range(frame.width):
                field = 0.0
                for center, phase, speed, sway, radius in _BLOBS:
                    progress = (phase - tick * speed / frame.height) % 1.0
                    blob_y = progress * (frame.height + 12) - 6
                    blob_x = center + sway * math.sin(tick / 23 + phase * math.tau)
                    dx = (x - blob_x) / radius
                    dy = (y - blob_y) / (radius * 1.35)
                    field += 1.0 / (0.32 + dx * dx + dy * dy)

                level = round(max(0.0, min(1.0, (field - 0.72) / 1.5)) * 235)
                if level:
                    frame.dot(x, y, 20 + level)
                elif x in (0, frame.width - 1) and 3 <= y < frame.height - 3:
                    # A faint glass edge keeps the lamp silhouette visible.
                    frame.dot(x, y, 12)
        yield frame
        tick += 1
