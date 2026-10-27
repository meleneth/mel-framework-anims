"""A scrolling virtual terrain map with active beacons."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line, ring

_BEACONS = ((7, 8, 0), (25, 19, 19), (41, 27, 37), (54, 6, 53))


@scene("tactical-map")
def tactical_map() -> Iterator[Frame]:
    """Fly over contour lines, a route, and pulsing mapped contacts."""
    tick = 0
    while True:
        frame = Frame.blank()
        offset_x, offset_y = tick / 5, tick / 9
        for y in range(frame.height):
            world_y = y + offset_y
            for x in range(frame.width):
                world_x = x + offset_x
                terrain = math.sin(world_x * 0.42) + math.cos(world_y * 0.29) + math.sin((world_x + world_y) * 0.18)
                contour = abs((terrain * 2.4) % 1.0 - 0.5)
                if contour < 0.075:
                    frame.dot(x, y, 35 + round((terrain + 3) * 10))
        # A surveyed route scrolls beneath the viewport.
        route = [(x, round(18 + 7 * math.sin((x + offset_x) / 5) - offset_y % 9)) for x in range(-1, 19)]
        for first, second in zip(route, route[1:]):
            line(frame, *first, *second, 105)
        for bx, by, phase in _BEACONS:
            x = round((bx - offset_x) % 62) - 22
            y = round((by - offset_y) % 48) - 7
            if -5 <= x < frame.width + 5 and -5 <= y < frame.height + 5:
                pulse = (tick + phase) % 28
                radius = 1 + pulse // 7
                ring(frame, x, y, radius, max(35, 180 - pulse * 5))
                frame.dot(x, y, 255 if pulse < 14 else 170)
        # Fixed navigation reticle over the moving map.
        frame.dot(9, 17, 255)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            frame.dot(9 + dx, 17 + dy, 140)
        yield frame
        tick += 1
