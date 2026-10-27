"""Stateful scene selection and transition composition."""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable, Iterator
from itertools import chain

from .frame import Frame
from .transitions import create_dynamic as create_transition
from .transitions import names as transition_names

SceneLoader = Callable[[str], Iterable[Frame]]


class SceneEngine:
    """Advance scenes one frame at a time and switch them with a cross-fade."""

    def __init__(
        self,
        scene: str,
        loader: SceneLoader,
        transition_frames: int = 8,
        transition: str = "crossfade",
        playlist: tuple[str, ...] = (),
        scene_frames: int | None = None,
        shuffle: bool = False,
        random_transitions: bool = False,
        rng: random.Random | None = None,
    ):
        if transition_frames < 0:
            raise ValueError("transition frames cannot be negative")
        self._loader = loader
        self.transition_frames = transition_frames
        self.set_transition(transition)
        self.scene_name = scene
        self._frames = iter(loader(scene))
        self._current: Frame | None = None
        self._pending: str | None = None
        self._transition: Iterator[Frame] | None = None
        self._rng = rng or random.Random()
        self.shuffle = shuffle
        self.random_transitions = random_transitions
        self.playlist: tuple[str, ...] = ()
        self._play_order: tuple[str, ...] = ()
        self.set_playlist(playlist)
        self.scene_frames = scene_frames
        self._scene_age = 0

    def request(self, scene: str) -> None:
        """Request a scene change; the latest request wins before the next frame."""
        self._pending = None if scene == self.scene_name else scene

    def set_transition(self, transition: str) -> None:
        if transition not in transition_names():
            raise KeyError(f"unknown transition {transition!r}; available: {', '.join(transition_names())}")
        self.transition_name = transition

    @property
    def play_order(self) -> tuple[str, ...]:
        """The order being used for the current traversal."""
        return self._play_order

    def set_playlist(self, playlist: tuple[str, ...]) -> None:
        self.playlist = playlist
        self._play_order = self._new_play_order(self.scene_name)

    def _new_play_order(self, first: str | None = None) -> tuple[str, ...]:
        order = list(self.playlist)
        if self.shuffle:
            self._rng.shuffle(order)
        if first in order:
            order.remove(first)
            order.insert(0, first)
        return tuple(order)

    def request_next(self) -> str:
        if not self.playlist:
            return self.scene_name
        if self.scene_name in self._play_order:
            index = self._play_order.index(self.scene_name) + 1
        else:
            index = 0
        if index >= len(self._play_order):
            self._play_order = self._new_play_order()
            # A new traversal should never visibly repeat the boundary scene.
            if len(self._play_order) > 1 and self._play_order[0] == self.scene_name:
                order = list(self._play_order)
                order[0], order[1] = order[1], order[0]
                self._play_order = tuple(order)
            index = 0
        destination = self._play_order[index]
        self.request(destination)
        return destination

    def next_frame(self) -> Frame:
        if self.scene_frames is not None and self._scene_age >= self.scene_frames:
            self.request_next()
        if self._pending is not None:
            self._begin_switch(self._pending)
            self._pending = None
        if self._transition is not None:
            try:
                self._current = next(self._transition)
                return self._current
            except StopIteration:
                self._transition = None
        self._current = self._next_scene_frame()
        self._scene_age += 1
        return self._current

    def _next_scene_frame(self) -> Frame:
        try:
            return next(self._frames)
        except StopIteration:
            self._frames = iter(self._loader(self.scene_name))
            try:
                return next(self._frames)
            except StopIteration:
                raise RuntimeError(f"scene {self.scene_name!r} yielded no frames") from None

    def _begin_switch(self, scene: str) -> None:
        old_scene = self.scene_name
        old_frames = self._frames
        new_frames = iter(self._loader(scene))
        try:
            destination = next(new_frames)
        except StopIteration:
            raise RuntimeError(f"scene {scene!r} yielded no frames") from None
        self.scene_name = scene
        self._scene_age = 0
        if self.transition_frames:
            if self.random_transitions:
                self.transition_name = self._rng.choice(transition_names())
            source_frames = self._continuous_frames(old_scene, old_frames)
            self._frames = self._continuous_frames(scene, chain((destination,), new_frames))
            self._transition = create_transition(
                self.transition_name, source_frames, self._frames, self.transition_frames,
            )
        else:
            self._frames = new_frames
            self._current = destination
            self._transition = iter((destination,))

    def _continuous_frames(self, scene: str, frames: Iterator[Frame]) -> Iterator[Frame]:
        """Continue a scene forever, restarting finite generators when needed."""
        while True:
            try:
                yield next(frames)
            except StopIteration:
                frames = iter(self._loader(scene))
                try:
                    yield next(frames)
                except StopIteration:
                    raise RuntimeError(f"scene {scene!r} yielded no frames") from None
