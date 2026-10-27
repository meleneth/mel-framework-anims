"""Driving rain periodically split by branching lightning."""

from __future__ import annotations

from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line


@scene("electric-storm")
def electric_storm() -> Iterator[Frame]:
    """Sweep diagonal rain across the panels and flash forked bolts."""
    tick = 0
    while True:
        frame = Frame.blank()
        for drop in range(23):
            x = (drop * 11 + tick * 2) % 29 - 6
            y = (drop * 17 + tick * 3) % 41 - 4
            line(frame, x, y, x - 1, y + 3, 35 + (drop % 4) * 16)
        flash = tick % 73
        if flash in (0, 1, 4):
            bolt = [(12, -1), (10, 7), (12, 10), (8, 17), (9, 21), (5, 28), (6, 34)]
            for index, (first, second) in enumerate(zip(bolt, bolt[1:])):
                line(frame, *first, *second, 255 if flash == 0 else 180)
                if index in (2, 4):
                    line(frame, *second, second[0] + 4, second[1] + 4, 145)
        yield frame
        tick += 1
