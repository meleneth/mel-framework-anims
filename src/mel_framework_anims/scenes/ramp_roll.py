"""Balls roll down a stack of alternating ramps."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line, ring

Point = tuple[float, float]

_RAMPS = ((1, 5, 16, 8), (16, 11, 1, 14), (1, 17, 16, 20), (16, 23, 1, 26), (1, 29, 16, 32))


def _trajectory() -> list[Point]:
    points: list[Point] = []
    for index, (x0, y0, x1, y1) in enumerate(_RAMPS):
        for step in range(30):
            amount = step / 29
            points.append((x0 + (x1 - x0) * amount, y0 + (y1 - y0) * amount - 2))
        if index + 1 < len(_RAMPS):
            next_x, next_y, _, _ = _RAMPS[index + 1]
            for step in range(1, 7):
                amount = step / 6
                points.append((x1 + (next_x - x1) * amount, y1 - 2 + (next_y - y1) * amount))
    return points


_TRACK = _trajectory()


@scene("ramp-roll")
def ramp_roll() -> Iterator[Frame]:
    """Roll three bright balls across ramps and drop them to the level below."""
    tick = 0
    while True:
        frame = Frame.blank()
        for ramp_index, ramp in enumerate(_RAMPS):
            line(frame, *ramp, 105 + ramp_index * 18)
            x0, y0, x1, y1 = ramp
            line(frame, x0, y0 + 1, x0, y0 + 3, 55)
            line(frame, x1, y1 + 1, x1, y1 + 3, 55)

        for ball, offset in enumerate((0, 61, 122)):
            position = tick * 2 - offset
            if not 0 <= position < len(_TRACK):
                continue
            cx, cy = _TRACK[position]
            ring(frame, cx, cy, 2, 190 + ball * 25)
            angle = position * math.pi / 5
            frame.dot(round(cx + math.cos(angle)), round(cy + math.sin(angle)), 255)
            frame.dot(round(cx), round(cy), 125)
        yield frame
        tick = (tick + 1) % ((len(_TRACK) + 122) // 2 + 10)
