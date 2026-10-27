"""An autonomous miniature pinball table."""

from __future__ import annotations

import math
import random
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line, ring

_BUMPERS = ((5.0, 9.0), (12.0, 11.0), (8.5, 18.0))


@scene("pinball")
def pinball() -> Iterator[Frame]:
    """Bounce a ball off bumpers and flick it back up with two flippers."""
    rng = random.Random(0xF11B)
    x, y, vx, vy = 14.0, 28.0, -0.6, -2.5
    flash = [0, 0, 0]
    while True:
        for _ in range(2):
            vy = min(1.4, vy + 0.075)
            x += vx * 0.5
            y += vy * 0.5
            if x <= 2 or x >= 15:
                x = min(15, max(2, x))
                vx = -vx * 0.9
            if y <= 2:
                y = 2
                vy = abs(vy) * 0.8
            for index, (bx, by) in enumerate(_BUMPERS):
                dx, dy = x - bx, y - by
                distance = math.hypot(dx, dy)
                if 0 < distance < 2.4:
                    x = bx + dx / distance * 2.4
                    y = by + dy / distance * 2.4
                    vx = dx / distance * 1.1 + rng.uniform(-0.2, 0.2)
                    vy = dy / distance * 1.3
                    flash[index] = 5
            # A contact near the drain triggers the corresponding flipper.
            if y >= 28 and vy > 0 and 3 <= x <= 14:
                vx = (9 - x) * 0.22 + rng.uniform(-0.3, 0.3)
                vy = -rng.uniform(2.2, 3.0)
                y = 28
            if y > 33:
                x, y = 14.0, 27.0
                vx, vy = -rng.uniform(0.4, 0.9), -2.7
        frame = Frame.blank()
        frame.rect(1, 1, 16, 32, 62, fill=False)
        line(frame, 2, 25, 6, 29, 95)
        line(frame, 15, 25, 11, 29, 95)
        for index, (bx, by) in enumerate(_BUMPERS):
            ring(frame, bx, by, 2, 250 if flash[index] else 135)
            frame.dot(round(bx), round(by), 75)
            flash[index] = max(0, flash[index] - 1)
        active = y > 23 and vy > 0
        line(frame, 3, 30, 8, 28 if active and x < 9 else 31, 225)
        line(frame, 14, 30, 9, 28 if active and x >= 9 else 31, 225)
        frame.dot(round(x), round(y), 255)
        frame.dot(round(x - vx), round(y - vy), 80)
        yield frame
