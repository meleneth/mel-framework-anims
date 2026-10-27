"""Animation playback loop."""

from __future__ import annotations

import signal
import time
from pathlib import Path

from .control import ControlServer
from .engine import SceneEngine
from .hardware import Display
from .registry import create, names
from .transitions import names as transition_names


def play(
    display: Display,
    initial_scene: str,
    fps: float,
    socket_path: Path,
    transition_frames: int = 8,
    transition: str = "crossfade",
    playlist: tuple[str, ...] = (),
    scene_frames: int | None = None,
    shuffle: bool = False,
    random_transitions: bool = False,
) -> None:
    if fps <= 0:
        raise ValueError("fps must be positive")
    stopping = False

    def stop(_signum: int, _frame: object) -> None:
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    engine = SceneEngine(
        initial_scene, create, transition_frames, transition, playlist, scene_frames,
        shuffle, random_transitions,
    )
    available = names()

    def command(request: dict[str, object]) -> dict[str, object]:
        action = request.get("command")
        if action == "status":
            return {
                "ok": True,
                "scene": engine.scene_name,
                "scenes": available,
                "transition": engine.transition_name,
                "transitions": transition_names(),
                "playlist": engine.playlist,
                "play_order": engine.play_order,
                "shuffle": engine.shuffle,
                "random_transitions": engine.random_transitions,
            }
        if action == "switch":
            name = request.get("scene")
            if not isinstance(name, str) or name not in available:
                return {"ok": False, "error": f"unknown scene: {name}"}
            engine.request(name)
            return {"ok": True, "scene": name}
        if action == "next":
            if not engine.playlist:
                engine.set_playlist(available)
            destination = engine.request_next()
            return {"ok": True, "scene": destination}
        if action == "transition":
            name = request.get("transition")
            if not isinstance(name, str) or name not in transition_names():
                return {"ok": False, "error": f"unknown transition: {name}"}
            engine.set_transition(name)
            return {"ok": True, "transition": name}
        if action == "playlist":
            requested = request.get("scenes")
            seconds = request.get("scene_seconds")
            if not isinstance(requested, list) or not requested or not all(isinstance(name, str) for name in requested):
                return {"ok": False, "error": "playlist must contain at least one scene"}
            unknown = set(requested) - set(available)
            if unknown:
                return {"ok": False, "error": f"unknown playlist scenes: {', '.join(sorted(unknown))}"}
            if seconds is not None and (not isinstance(seconds, (int, float)) or seconds <= 0):
                return {"ok": False, "error": "scene_seconds must be positive"}
            engine.set_playlist(tuple(requested))
            if seconds is not None:
                engine.scene_frames = max(1, round(seconds * fps))
            engine.request(requested[0])
            return {"ok": True, "playlist": requested, "scene_seconds": seconds}
        return {"ok": False, "error": f"unknown command: {action}"}

    controller = ControlServer(socket_path, command)
    controller.start()
    deadline = time.monotonic()
    try:
        while not stopping:
            controller.poll()
            display.show(engine.next_frame())
            deadline += 1 / fps
            time.sleep(max(0, deadline - time.monotonic()))
    finally:
        controller.close()
        display.close()
