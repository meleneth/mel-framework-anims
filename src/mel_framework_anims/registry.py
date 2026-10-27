"""Named scene registry."""

from __future__ import annotations

from collections.abc import Callable, Iterable

from .frame import Frame

SceneFactory = Callable[[], Iterable[Frame]]
_SCENES: dict[str, SceneFactory] = {}


def scene(name: str) -> Callable[[SceneFactory], SceneFactory]:
    def register(factory: SceneFactory) -> SceneFactory:
        if name in _SCENES:
            raise ValueError(f"scene already registered: {name}")
        _SCENES[name] = factory
        return factory

    return register


def names() -> tuple[str, ...]:
    return tuple(sorted(_SCENES))


def create(name: str) -> Iterable[Frame]:
    try:
        return _SCENES[name]()
    except KeyError:
        raise KeyError(f"unknown scene {name!r}; available: {', '.join(names())}") from None

