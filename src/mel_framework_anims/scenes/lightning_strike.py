"""A single branching lightning strike builds, flashes, and fades."""

from __future__ import annotations

import random
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line

Segment = tuple[int, int, int, int]


def _bolt(rng: random.Random) -> tuple[list[Segment], list[Segment]]:
    trunk: list[Segment] = []
    branches: list[Segment] = []
    x, y = rng.randrange(5, 14), -1
    while y < 34:
        next_y = min(34, y + rng.randrange(3, 6))
        next_x = max(2, min(15, x + rng.choice((-2, -1, 0, 1, 2))))
        trunk.append((x, y, next_x, next_y))
        if y > 5 and rng.random() < 0.48:
            direction = rng.choice((-1, 1))
            length = rng.randrange(3, 7)
            branches.append((next_x, next_y, next_x + direction * length, next_y + length + 1))
        x, y = next_x, next_y
    return trunk, branches


def _draw(segments: list[Segment], count: int, level: int, glow: int = 0) -> Frame:
    frame = Frame.blank()
    visible = segments[:count]
    if glow:
        for x0, y0, x1, y1 in visible:
            line(frame, x0 - 1, y0, x1 - 1, y1, glow)
            line(frame, x0 + 1, y0, x1 + 1, y1, glow)
    for segment in visible:
        line(frame, *segment, level)
    return frame


@scene("lightning-strike")
def lightning_strike() -> Iterator[Frame]:
    """Send a stepped leader downward, then illuminate its branching return stroke."""
    rng = random.Random(0xB017)
    while True:
        trunk, branches = _bolt(rng)
        for step in range(1, len(trunk) + 1):
            yield _draw(trunk, step, 105 + step * 9)

        complete = trunk + branches
        yield _draw(complete, len(complete), 255, 75)
        yield Frame.blank().rect(0, 0, 18, 34, 92)
        yield _draw(complete, len(complete), 255, 45)
        for level in (190, 135, 90, 55, 28, 12):
            yield _draw(complete, len(complete), level)
        for _ in range(rng.randrange(8, 17)):
            yield Frame.blank()
