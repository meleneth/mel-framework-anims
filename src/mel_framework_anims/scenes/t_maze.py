"""A maze that carves itself into a field of T-shaped junctions."""

from __future__ import annotations

import random
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene
from .drawing import line

Cell = tuple[int, int]
Wall = tuple[str, int, int]

_COLUMNS = 8
_ROWS = 16


def _walls() -> set[Wall]:
    horizontal = {("h", column, row) for column in range(_COLUMNS) for row in range(_ROWS + 1)}
    vertical = {("v", column, row) for column in range(_COLUMNS + 1) for row in range(_ROWS)}
    return horizontal | vertical


def _shared_wall(first: Cell, second: Cell) -> Wall:
    x0, y0 = first
    x1, y1 = second
    if x0 != x1:
        return ("v", max(x0, x1), y0)
    return ("h", x0, max(y0, y1))


def _draw_maze(walls: set[Wall], visited: set[Cell], cursor: Cell) -> Frame:
    frame = Frame.blank()
    for kind, x, y in walls:
        if kind == "h":
            line(frame, x * 2, y * 2, x * 2 + 2, y * 2, 115)
        else:
            line(frame, x * 2, y * 2, x * 2, y * 2 + 2, 115)
    for x, y in visited:
        frame.dot(x * 2 + 1, y * 2 + 1, 24)
    frame.dot(cursor[0] * 2 + 1, cursor[1] * 2 + 1, 255)
    return frame


@scene("t-maze")
def t_maze() -> Iterator[Frame]:
    """Use depth-first carving to grow a new perfect maze every cycle."""
    generation = 0
    while True:
        rng = random.Random(0x7A6E + generation)
        walls = _walls()
        start = (rng.randrange(_COLUMNS), rng.randrange(_ROWS))
        visited = {start}
        stack = [start]
        yield _draw_maze(walls, visited, start)

        while stack:
            x, y = stack[-1]
            neighbors = [
                cell for cell in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                if 0 <= cell[0] < _COLUMNS and 0 <= cell[1] < _ROWS and cell not in visited
            ]
            if neighbors:
                destination = rng.choice(neighbors)
                walls.remove(_shared_wall((x, y), destination))
                visited.add(destination)
                stack.append(destination)
                yield _draw_maze(walls, visited, destination)
            else:
                stack.pop()

        # Hold the finished maze briefly before constructing a different one.
        finished = _draw_maze(walls, visited, start)
        for pulse in range(18):
            frame = finished.copy()
            frame.dot(start[0] * 2 + 1, start[1] * 2 + 1, 100 + (pulse % 6) * 25)
            yield frame
        generation += 1
