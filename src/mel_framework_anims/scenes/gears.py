"""Interlocked mechanical gears."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line, ring


def _gear(frame: Frame, cx: int, cy: int, radius: int, teeth: int, angle: float, level: int) -> None:
    ring(frame, cx, cy, radius - 1, level)
    ring(frame, cx, cy, 2, level)
    for tooth in range(teeth):
        theta = angle + math.tau * tooth / teeth
        inner = radius - 1
        outer = radius + (1 if tooth % 2 == 0 else 0)
        line(frame, round(cx + math.cos(theta) * inner), round(cy + math.sin(theta) * inner),
             round(cx + math.cos(theta) * outer), round(cy + math.sin(theta) * outer), 255)
    for spoke in range(4):
        theta = angle + math.pi * spoke / 2
        line(frame, cx, cy, round(cx + math.cos(theta) * (radius - 2)),
             round(cy + math.sin(theta) * (radius - 2)), level // 2)


@scene("meshed-gears")
def meshed_gears() -> Iterator[Frame]:
    """Turn a column of alternating, visibly interlocked gears."""
    tick = 0
    while True:
        frame = Frame.blank()
        angle = tick * math.pi / 20
        _gear(frame, 5, 7, 6, 12, angle, 190)
        _gear(frame, 12, 17, 7, 14, -angle * 12 / 14 + math.pi / 14, 230)
        _gear(frame, 4, 29, 5, 10, angle * 12 / 10, 175)
        yield frame
        tick += 1
