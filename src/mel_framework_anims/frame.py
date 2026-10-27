"""Logical canvas and drawing operations."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Frame:
    """A mutable grayscale canvas stored as rows of 0..255 values."""

    width: int
    height: int
    pixels: list[list[int]]

    @classmethod
    def blank(cls, width: int = 18, height: int = 34) -> Frame:
        return cls(width, height, [[0] * width for _ in range(height)])

    def copy(self) -> Frame:
        return Frame(self.width, self.height, [row.copy() for row in self.pixels])

    def dot(self, x: int, y: int, level: int = 255) -> Frame:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixels[y][x] = max(self.pixels[y][x], max(0, min(255, level)))
        return self

    def rect(self, x: int, y: int, width: int, height: int, level: int = 255, *, fill: bool = True) -> Frame:
        for py in range(y, y + height):
            for px in range(x, x + width):
                if fill or px in (x, x + width - 1) or py in (y, y + height - 1):
                    self.dot(px, py, level)
        return self

    def split(self, panel_width: int = 9) -> tuple[list[list[int]], ...]:
        if self.width % panel_width:
            raise ValueError("canvas width must be divisible by panel width")
        return tuple(
            [row[start : start + panel_width] for row in self.pixels]
            for start in range(0, self.width, panel_width)
        )

    @classmethod
    def blend(cls, first: Frame, second: Frame, amount: float) -> Frame:
        if (first.width, first.height) != (second.width, second.height):
            raise ValueError("frames must have matching dimensions")
        amount = max(0.0, min(1.0, amount))
        result = cls.blank(first.width, first.height)
        for y in range(first.height):
            for x in range(first.width):
                result.pixels[y][x] = round(
                    first.pixels[y][x] * (1 - amount) + second.pixels[y][x] * amount
                )
        return result

