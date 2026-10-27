"""Small drawing helpers shared by built-in scenes."""

from __future__ import annotations

import math

from ..frame import Frame


def line(frame: Frame, x0: int, y0: int, x1: int, y1: int, level: int = 255) -> None:
    """Draw a clipped Bresenham line."""
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    error = dx + dy
    while True:
        frame.dot(x0, y0, level)
        if x0 == x1 and y0 == y1:
            return
        twice = 2 * error
        if twice >= dy:
            error += dy
            x0 += sx
        if twice <= dx:
            error += dx
            y0 += sy


def ring(frame: Frame, cx: float, cy: float, radius: float, level: int = 255) -> None:
    steps = max(12, round(math.tau * radius * 1.6))
    for step in range(steps):
        angle = math.tau * step / steps
        frame.dot(round(cx + math.cos(angle) * radius), round(cy + math.sin(angle) * radius), level)
