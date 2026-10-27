"""Generator-based animation composition."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from typing import TypeAlias

from .frame import Frame
from .transitions import create as create_transition

Animation: TypeAlias = Iterable[Frame]
AnimationFactory: TypeAlias = Callable[[], Animation]


def hold(frame: Frame, frames: int) -> Iterator[Frame]:
    for _ in range(frames):
        yield frame.copy()


def sequence(*animations: Animation) -> Iterator[Frame]:
    for animation in animations:
        yield from animation


def repeat(factory: AnimationFactory, times: int | None = None) -> Iterator[Frame]:
    completed = 0
    while times is None or completed < times:
        yield from factory()
        completed += 1


def transition(first: Frame, second: Frame, frames: int) -> Iterator[Frame]:
    """Cross-fade between two frames, including the destination frame."""
    yield from create_transition("crossfade", first, second, frames)


def last(animation: Animation) -> Frame | None:
    result = None
    for result in animation:
        pass
    return result
