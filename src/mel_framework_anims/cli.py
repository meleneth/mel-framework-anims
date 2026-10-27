"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import scenes  # noqa: F401
from .control import default_socket_path, send
from .hardware import Display, compatible_ports
from .player import play
from .registry import names
from .transitions import names as transition_names


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--list-ports", action="store_true")
    result.add_argument("--list-scenes", action="store_true")
    result.add_argument("--list-transitions", action="store_true")
    result.add_argument("--socket", type=Path, default=default_socket_path())
    result.add_argument("--brightness", type=int, default=72, choices=range(256), metavar="0-255")
    result.add_argument(
        "--reverse-panels", action="store_true",
        help="map the logical left panel to the second enumerated USB module",
    )
    result.add_argument("--fps", type=float, default=12.0)
    result.add_argument("--transition-frames", type=int, default=8)
    result.add_argument("--transition", default="crossfade", choices=transition_names())
    result.add_argument("--playlist", help="comma-separated scenes to rotate through")
    result.add_argument("--scene-seconds", type=float, help="advance through the playlist after this duration")
    result.add_argument("--shuffle", action="store_true", help="shuffle the playlist for each traversal")
    result.add_argument(
        "--random-transitions", action="store_true",
        help="choose a random transition for every scene change",
    )
    controls = result.add_mutually_exclusive_group()
    controls.add_argument("--switch", metavar="SCENE")
    controls.add_argument("--next", action="store_true")
    controls.add_argument("--status", action="store_true")
    controls.add_argument("--set-transition", metavar="TRANSITION", choices=transition_names())
    controls.add_argument("--set-playlist", metavar="SCENES", help="replace the live comma-separated playlist")
    result.add_argument("scene", nargs="?", default="squares")
    return result


def main() -> None:
    args = parser().parse_args()
    if args.list_ports:
        print("\n".join(compatible_ports()))
        return
    if args.list_scenes:
        print("\n".join(names()))
        return
    if args.list_transitions:
        print("\n".join(transition_names()))
        return
    request = None
    if args.switch:
        request = {"command": "switch", "scene": args.switch}
    elif args.next:
        request = {"command": "next"}
    elif args.status:
        request = {"command": "status"}
    elif args.set_transition:
        request = {"command": "transition", "transition": args.set_transition}
    elif args.set_playlist:
        request = {
            "command": "playlist",
            "scenes": list(filter(None, args.set_playlist.split(","))),
            "scene_seconds": args.scene_seconds,
        }
    if request is not None:
        response = send(args.socket, request)
        if not response.get("ok"):
            raise SystemExit(response.get("error", "control command failed"))
        print(json.dumps(response, sort_keys=True))
        return
    playlist = tuple(filter(None, args.playlist.split(","))) if args.playlist else ()
    unknown = set(playlist) - set(names())
    if unknown:
        raise SystemExit(f"unknown playlist scenes: {', '.join(sorted(unknown))}")
    scene_frames = round(args.scene_seconds * args.fps) if args.scene_seconds is not None else None
    if scene_frames is not None and scene_frames < 1:
        raise SystemExit("--scene-seconds must produce at least one frame")
    initial_scene = playlist[0] if playlist else args.scene
    ports = compatible_ports()
    play(
        Display(ports, args.brightness, args.reverse_panels),
        initial_scene,
        args.fps,
        args.socket,
        args.transition_frames,
        args.transition,
        playlist,
        scene_frames,
        args.shuffle,
        args.random_transitions,
    )


if __name__ == "__main__":
    main()
