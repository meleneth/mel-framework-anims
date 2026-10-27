"""Autonomous falling blocks on a narrow Tetris board."""

from __future__ import annotations

import random
from collections.abc import Iterator

from ..frame import Frame
from ..registry import scene

Shape = tuple[tuple[int, int], ...]
_SHAPES: tuple[Shape, ...] = (
    ((0, 0), (1, 0), (2, 0), (3, 0)),
    ((0, 0), (0, 1), (1, 0), (1, 1)),
    ((0, 0), (1, 0), (2, 0), (1, 1)),
    ((0, 0), (0, 1), (1, 1), (2, 1)),
    ((2, 0), (0, 1), (1, 1), (2, 1)),
    ((0, 0), (1, 0), (1, 1), (2, 1)),
    ((1, 0), (2, 0), (0, 1), (1, 1)),
)
_WIDTH = 8
_HEIGHT = 16


def _rotations(shape: Shape) -> list[Shape]:
    result: list[Shape] = []
    for _ in range(4):
        min_x = min(x for x, _ in shape)
        min_y = min(y for _, y in shape)
        shape = tuple(sorted((x - min_x, y - min_y) for x, y in shape))
        if shape not in result:
            result.append(shape)
        shape = tuple((-y, x) for x, y in shape)
    return result


def _fits(board: list[list[int]], shape: Shape, x: int, y: int) -> bool:
    return all(0 <= x + dx < _WIDTH and y + dy < _HEIGHT and
               (y + dy < 0 or not board[y + dy][x + dx]) for dx, dy in shape)


def _choose(board: list[list[int]], shape: Shape, rng: random.Random) -> tuple[Shape, int, int]:
    candidates = []
    for rotation in _rotations(shape):
        for x in range(_WIDTH - max(px for px, _ in rotation)):
            y = -max(py for _, py in rotation) - 1
            if not _fits(board, rotation, x, y):
                continue
            while _fits(board, rotation, x, y + 1):
                y += 1
            if any(y + dy < 0 for _, dy in rotation):
                continue
            trial = [row.copy() for row in board]
            for dx, dy in rotation:
                if y + dy >= 0:
                    trial[y + dy][x + dx] = 1
            remaining = [row for row in trial if not all(row)]
            lines = _HEIGHT - len(remaining)
            remaining = [[0] * _WIDTH for _ in range(lines)] + remaining
            heights = [next(((_HEIGHT - row) for row in range(_HEIGHT) if remaining[row][col]), 0)
                       for col in range(_WIDTH)]
            holes = sum(remaining[row][col] == 0 for col, height in enumerate(heights)
                        for row in range(_HEIGHT - height, _HEIGHT))
            bumpiness = sum(abs(a - b) for a, b in zip(heights, heights[1:]))
            score = lines * 12 - holes * 7 - sum(heights) * 0.55 - bumpiness * 0.8
            candidates.append((score + rng.random() * 1.5, rotation, x, y))
    if not candidates:
        raise ValueError("board is full")
    _, rotation, x, y = max(candidates)
    return rotation, x, y


def _draw(board: list[list[int]], piece: Shape = (), x: int = 0, y: int = 0,
          clearing: tuple[int, ...] = ()) -> Frame:
    frame = Frame.blank()
    frame.rect(0, 0, 18, 34, 35, fill=False)
    for row in range(_HEIGHT):
        for col in range(_WIDTH):
            if board[row][col]:
                frame.rect(col * 2 + 1, row * 2 + 1, 2, 2,
                           255 if row in clearing else 115 + (col + row) % 3 * 30)
    for dx, dy in piece:
        if y + dy >= 0:
            frame.rect((x + dx) * 2 + 1, (y + dy) * 2 + 1, 2, 2, 240)
    return frame


@scene("tetris")
def tetris() -> Iterator[Frame]:
    """Choose placements, drop tetrominoes, clear lines, and start a new game."""
    rng = random.Random(0x7E71)
    board = [[0] * _WIDTH for _ in range(_HEIGHT)]
    while True:
        shape = rng.choice(_SHAPES)
        try:
            piece, x, destination = _choose(board, shape, rng)
        except ValueError:
            for _ in range(8):
                yield _draw(board, clearing=tuple(range(_HEIGHT)))
            board = [[0] * _WIDTH for _ in range(_HEIGHT)]
            continue
        start = -max(py for _, py in piece) - 1
        for y in range(start, destination + 1):
            yield _draw(board, piece, x, y)
        for dx, dy in piece:
            board[destination + dy][x + dx] = 1
        full = tuple(row for row in range(_HEIGHT) if all(board[row]))
        if full:
            for _ in range(3):
                yield _draw(board, clearing=full)
            board = [[0] * _WIDTH for _ in full] + [row for row in board if not all(row)]
        yield _draw(board)
