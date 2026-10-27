"""Named transitions that compose two complete scene frames."""

from __future__ import annotations

from collections.abc import Callable, Iterator

from .frame import Frame

Transition = Callable[[Frame, Frame, float], Frame]
_TRANSITIONS: dict[str, Transition] = {}


def register(name: str) -> Callable[[Transition], Transition]:
    def decorator(function: Transition) -> Transition:
        _TRANSITIONS[name] = function
        return function

    return decorator


def names() -> tuple[str, ...]:
    return tuple(sorted(_TRANSITIONS))


def create(name: str, first: Frame, second: Frame, frames: int) -> Iterator[Frame]:
    _validate(first, second, frames)
    for index in range(1, frames + 1):
        yield render(name, first, second, index / frames)


def create_dynamic(
    name: str,
    first: Iterator[Frame],
    second: Iterator[Frame],
    frames: int,
) -> Iterator[Frame]:
    """Transition between two live animation streams, advancing both per frame."""
    if frames < 1:
        raise ValueError("transition requires at least one frame")
    for index in range(1, frames + 1):
        yield render(name, next(first), next(second), index / frames)


def render(name: str, first: Frame, second: Frame, amount: float) -> Frame:
    try:
        function = _TRANSITIONS[name]
    except KeyError:
        raise KeyError(f"unknown transition {name!r}; available: {', '.join(names())}") from None
    if (first.width, first.height) != (second.width, second.height):
        raise ValueError("frames must have matching dimensions")
    return function(first, second, max(0.0, min(1.0, amount)))


def _validate(first: Frame, second: Frame, frames: int) -> None:
    if frames < 1:
        raise ValueError("transition requires at least one frame")
    if (first.width, first.height) != (second.width, second.height):
        raise ValueError("frames must have matching dimensions")


@register("crossfade")
def crossfade(first: Frame, second: Frame, amount: float) -> Frame:
    return Frame.blend(first, second, amount)


@register("wipe")
def wipe(first: Frame, second: Frame, amount: float) -> Frame:
    """Replace columns from left to right on exact pixel boundaries."""
    boundary = round(first.width * amount)
    frame = first.copy()
    for y in range(frame.height):
        frame.pixels[y][:boundary] = second.pixels[y][:boundary]
    return frame


@register("slide")
def slide(first: Frame, second: Frame, amount: float) -> Frame:
    """Push the old canvas left while the new canvas enters from the right."""
    shift = round(first.width * amount)
    frame = Frame.blank(first.width, first.height)
    for y in range(frame.height):
        for x in range(frame.width):
            old_x = x + shift
            new_x = x - (first.width - shift)
            if 0 <= new_x < second.width:
                frame.pixels[y][x] = second.pixels[y][new_x]
            elif 0 <= old_x < first.width:
                frame.pixels[y][x] = first.pixels[y][old_x]
    return frame


_BAYER_4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


@register("dissolve")
def dissolve(first: Frame, second: Frame, amount: float) -> Frame:
    """A deterministic ordered-pixel dissolve with no random scene state."""
    threshold = 16 * amount
    frame = first.copy()
    for y in range(frame.height):
        for x in range(frame.width):
            if _BAYER_4[y % 4][x % 4] < threshold:
                frame.pixels[y][x] = second.pixels[y][x]
    return frame
