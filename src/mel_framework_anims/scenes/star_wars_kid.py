"""A tiny stick-figure homage to the Star Wars Kid staff routine."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line, ring


@scene("star-wars-kid")
def star_wars_kid() -> Iterator[Frame]:
    """Loop an energetic two-handed stick-figure staff flourish."""
    tick = 0
    while True:
        frame = Frame.blank()
        phase = math.tau * tick / 48
        sway = round(1.5 * math.sin(phase))
        center_x = 9 + sway

        # Head, body, and a wide stance keep the figure readable at 18x34.
        ring(frame, center_x, 7, 3, 210)
        line(frame, center_x, 10, center_x - sway // 2, 21, 190)
        hip_x = center_x - sway // 2
        line(frame, hip_x, 21, hip_x - 5, 31, 220)
        line(frame, hip_x, 21, hip_x + 5, 31, 220)
        line(frame, hip_x - 7, 32, hip_x - 3, 32, 140)
        line(frame, hip_x + 3, 32, hip_x + 7, 32, 140)

        # Both hands chase the rotating staff, suggesting the famous flourish.
        staff_angle = phase * 1.5 + math.sin(phase) * 0.45
        grip_x = center_x + round(2 * math.cos(phase))
        grip_y = 16 + round(2 * math.sin(phase * 2))
        hand_gap = 2
        along_x = math.cos(staff_angle)
        along_y = math.sin(staff_angle)
        hand_a = (round(grip_x - along_x * hand_gap), round(grip_y - along_y * hand_gap))
        hand_b = (round(grip_x + along_x * hand_gap), round(grip_y + along_y * hand_gap))
        line(frame, center_x, 12, hand_a[0], hand_a[1], 200)
        line(frame, center_x, 13, hand_b[0], hand_b[1], 200)

        staff_radius = 13
        x0 = round(grip_x - along_x * staff_radius)
        y0 = round(grip_y - along_y * staff_radius)
        x1 = round(grip_x + along_x * staff_radius)
        y1 = round(grip_y + along_y * staff_radius)
        line(frame, x0, y0, x1, y1, 255)
        frame.dot(x0, y0, 120).dot(x1, y1, 120)

        yield frame
        tick += 1
