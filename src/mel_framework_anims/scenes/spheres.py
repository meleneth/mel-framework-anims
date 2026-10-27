"""Shaded spheres floating through a dark volume."""

from __future__ import annotations

import math
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene


@scene("floating-spheres")
def floating_spheres() -> Iterator[Frame]:
    """Float three softly shaded balls with specular highlights."""
    tick = 0
    spheres = ((4.0, 4.2, 0.0), (12.5, 5.2, 2.1), (8.5, 3.5, 4.4))
    while True:
        frame = Frame.blank()
        centers = []
        for index, (base_x, radius, phase) in enumerate(spheres):
            x = base_x + math.sin(tick / (19 + index * 5) + phase) * 2.5
            y = 17 + math.sin(tick / (27 + index * 4) + phase) * 12
            centers.append((x, y, radius))
        # Back-to-front gives overlaps a convincing sense of depth.
        for cx, cy, radius in sorted(centers, key=lambda item: item[2]):
            for y in range(math.floor(cy - radius), math.ceil(cy + radius) + 1):
                for x in range(math.floor(cx - radius), math.ceil(cx + radius) + 1):
                    nx, ny = (x - cx) / radius, (y - cy) / radius
                    distance = nx * nx + ny * ny
                    if distance <= 1:
                        z = math.sqrt(1 - distance)
                        light = max(0.0, -0.45 * nx - 0.55 * ny + 0.72 * z)
                        rim = (1 - distance) ** 0.25
                        frame.dot(x, y, round(24 + 205 * light * rim))
            frame.dot(round(cx - radius * 0.35), round(cy - radius * 0.4), 255)
        yield frame
        tick += 1
