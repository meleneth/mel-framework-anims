"""Large square panels moving between calculated layouts."""

from __future__ import annotations

from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene

Point = tuple[int, int]

LAYOUTS: tuple[tuple[Point, ...], ...] = (
    ((1, 3), (10, 3), (1, 20), (10, 20)),
    ((5, 3), (5, 11), (5, 19), (5, 27)),
    ((-3, 7), (5, 7), (13, 7), (5, 23)),
    ((1, 12), (10, 12), (1, 21), (10, 21)),
)


def smoothstep(value: float) -> float:
    return value * value * (3 - 2 * value)


def interpolate(start: Point, end: Point, amount: float) -> Point:
    return (
        round(start[0] + (end[0] - start[0]) * amount),
        round(start[1] + (end[1] - start[1]) * amount),
    )


@scene("panels")
def panels() -> Iterator[Frame]:
    """Four 7×7 panels lock into successive geometric arrangements."""
    motion_frames = 24
    while True:
        for layout_index, start in enumerate(LAYOUTS):
            end = LAYOUTS[(layout_index + 1) % len(LAYOUTS)]
            for tick in range(motion_frames):
                amount = smoothstep(tick / (motion_frames - 1))
                frame = Frame.blank()
                for panel_index, (origin, destination) in enumerate(zip(start, end)):
                    x, y = interpolate(origin, destination, amount)
                    level = 110 + panel_index * 40
                    frame.rect(x, y, 7, 7, level, fill=False)
                    frame.rect(x + 2, y + 2, 3, 3, level // 2)
                yield frame
