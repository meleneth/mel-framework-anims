"""Two fluid particle streams turn a small water wheel."""

from __future__ import annotations

import math
import random
from collections.abc import Iterator
from dataclasses import dataclass

from ..frame import Frame
from ..registry import scene
from .drawing import line, ring

_CX, _CY = 9.0, 16.0
_RADIUS = 5.0


@dataclass
class Drop:
    x: float
    y: float
    vx: float
    vy: float
    oil: bool


def _advance(drops: list[Drop]) -> float:
    """Integrate gravity, viscosity, wheel contact and a simple settling tank."""
    torque = 0.0
    for drop in drops[:]:
        drop.vy = min(1.1 if drop.oil else 1.7, drop.vy + (0.06 if drop.oil else 0.15))
        drop.vx *= 0.93 if drop.oil else 0.985
        drop.x += drop.vx
        drop.y += drop.vy
        dx, dy = drop.x - _CX, drop.y - _CY
        distance = math.hypot(dx, dy)
        if 3.5 < distance < _RADIUS + 0.7 and drop.y < _CY + 4:
            nx, ny = dx / distance, dy / distance
            drop.x = _CX + nx * (_RADIUS + 0.8)
            drop.y = _CY + ny * (_RADIUS + 0.8)
            # Falling liquid on the left pushes clockwise; oil carries less impulse.
            torque += max(0.0, drop.vy) * max(0.0, -nx) * (0.35 if drop.oil else 1.0)
            drop.vx += nx * (0.13 if drop.oil else 0.27)
            drop.vy = max(0.15, drop.vy * (0.5 if drop.oil else 0.75))
        if drop.y >= 29:
            # Oil floats at the surface while water fills the lower tank.
            surface = 29.0 if drop.oil else 32.0
            drop.y = min(surface, drop.y)
            drop.vy *= -0.15
            drop.vx += (0.012 if drop.x < 9 else -0.012)
        if drop.x < 1 or drop.x > 16:
            drop.x = min(16, max(1, drop.x))
            drop.vx *= -0.3
        if drop.y > 33 or drop.x < 0 or drop.x > 17:
            drops.remove(drop)
    return torque


@scene("water-wheel")
def water_wheel() -> Iterator[Frame]:
    """Pour viscous oil and faster water against paddles and watch them separate."""
    rng = random.Random(0x0A11)
    drops: list[Drop] = []
    angle = 0.0
    speed = 0.055
    tick = 0
    while True:
        if tick % 2 == 0:
            oil = tick % 10 in (0, 2)
            drops.append(Drop(5.2 + rng.uniform(-0.5, 0.5), 1.0,
                              rng.uniform(-0.1, 0.1), 0.2, oil))
        if len(drops) > 95:
            drops = drops[-95:]
        torque = _advance(drops)
        speed = min(0.17, max(0.035, speed * 0.985 + torque * 0.006))
        angle += speed

        frame = Frame.blank()
        line(frame, 4, 0, 6, 0, 140)
        line(frame, 4, 1, 4, 3, 140)
        ring(frame, _CX, _CY, _RADIUS, 90)
        for paddle in range(8):
            direction = angle + paddle * math.tau / 8
            outer_x = _CX + _RADIUS * math.cos(direction)
            outer_y = _CY + _RADIUS * math.sin(direction)
            line(frame, 9, 16, round(outer_x), round(outer_y), 115)
            tangent = direction + math.pi / 2
            line(frame, round(outer_x - math.cos(tangent)), round(outer_y - math.sin(tangent)),
                 round(outer_x + math.cos(tangent)), round(outer_y + math.sin(tangent)), 175)
        frame.dot(9, 16, 255)
        frame.rect(0, 28, 18, 6, 65, fill=False)
        for drop in drops:
            frame.dot(round(drop.x), round(drop.y), 105 if drop.oil else 245)
        yield frame
        tick += 1
