"""A tiny newline-delimited JSON protocol over a local Unix socket."""

from __future__ import annotations

import json
import os
import socket
from collections.abc import Callable
from pathlib import Path
from typing import Any


def default_socket_path() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    return Path(runtime) / "mel-framework-anims.sock" if runtime else Path("/tmp") / f"mel-framework-anims-{os.getuid()}.sock"


class ControlServer:
    def __init__(self, path: Path, handler: Callable[[dict[str, Any]], dict[str, Any]]):
        self.path = path
        self.handler = handler
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)

    def start(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass
        self.socket.bind(str(self.path))
        self.path.chmod(0o600)
        self.socket.listen(4)
        self.socket.setblocking(False)

    def poll(self) -> None:
        while True:
            try:
                connection, _ = self.socket.accept()
            except BlockingIOError:
                return
            with connection:
                connection.settimeout(0.1)
                try:
                    payload = connection.recv(4096)
                    request = json.loads(payload.decode("utf-8"))
                    response = self.handler(request)
                except (json.JSONDecodeError, UnicodeDecodeError, OSError, ValueError) as error:
                    response = {"ok": False, "error": str(error)}
                connection.sendall(json.dumps(response).encode("utf-8") + b"\n")

    def close(self) -> None:
        self.socket.close()
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


def send(path: Path, request: dict[str, Any]) -> dict[str, Any]:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.connect(str(path))
        connection.sendall(json.dumps(request).encode("utf-8") + b"\n")
        response = bytearray()
        while not response.endswith(b"\n"):
            chunk = connection.recv(4096)
            if not chunk:
                break
            response.extend(chunk)
    return json.loads(response.decode("utf-8"))

