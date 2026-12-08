"""Framework LED Matrix USB serial transport."""

from __future__ import annotations

import glob
import os
import termios
from pathlib import Path

from .frame import Frame

PANEL_WIDTH = 9
PANEL_HEIGHT = 34
MAGIC = bytes((0x32, 0xAC))
STAGE_COLUMN = 0x07
FLUSH = 0x08
BRIGHTNESS = 0x00
SLEEP = 0x03


def compatible_ports() -> list[str]:
    ports: list[tuple[str, str]] = []
    for device in glob.glob("/dev/ttyACM*"):
        tty = Path("/sys/class/tty") / Path(device).name / "device"
        try:
            usb = tty.resolve().parent
            ids = (
                (usb / "idVendor").read_text().strip().lower(),
                (usb / "idProduct").read_text().strip().lower(),
            )
            if ids == ("32ac", "0020"):
                ports.append((str(usb), device))
        except (FileNotFoundError, OSError):
            continue
    return [device for _, device in sorted(ports)]


class Matrix:
    def __init__(self, path: str, brightness: int = 72):
        self.path = path
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY)
        attrs = termios.tcgetattr(self.fd)
        attrs[0] &= ~(
            termios.IGNBRK
            | termios.BRKINT
            | termios.PARMRK
            | termios.ISTRIP
            | termios.INLCR
            | termios.IGNCR
            | termios.ICRNL
            | termios.IXON
        )
        attrs[1] &= ~termios.OPOST
        attrs[2] = (
            (attrs[2] & ~(termios.CSIZE | termios.PARENB))
            | termios.CS8
            | termios.CLOCAL
            | termios.CREAD
        )
        attrs[3] &= ~(
            termios.ECHO
            | termios.ECHONL
            | termios.ICANON
            | termios.ISIG
            | termios.IEXTEN
        )
        attrs[4] = attrs[5] = termios.B115200
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        self.command(BRIGHTNESS, brightness)
        self.command(SLEEP, 0)

    def write_all(self, payload: bytes) -> None:
        view = memoryview(payload)
        while view:
            view = view[os.write(self.fd, view) :]

    def command(self, command: int, *values: int) -> None:
        self.write_all(MAGIC + bytes((command, *values)))

    def display(self, pixels: list[list[int]]) -> None:
        if len(pixels) != PANEL_HEIGHT or any(
            len(row) != PANEL_WIDTH for row in pixels
        ):
            raise ValueError(f"panel frame must be {PANEL_WIDTH}x{PANEL_HEIGHT}")
        for x in range(PANEL_WIDTH):
            values = bytes(max(0, min(255, pixels[y][x])) for y in range(PANEL_HEIGHT))
            self.write_all(MAGIC + bytes((STAGE_COLUMN, x)) + values)
        self.command(FLUSH, 0)

    def close(self) -> None:
        try:
            self.command(BRIGHTNESS, 0)
        finally:
            os.close(self.fd)


class Display:
    def __init__(
        self, ports: list[str], brightness: int = 72, reverse_panels: bool = False
    ):
        if len(ports) != 2:
            raise ValueError(f"expected 2 matrix modules, found {len(ports)}: {ports}")
        self.matrices = [Matrix(port, brightness) for port in ports]
        self.reverse_panels = reverse_panels

    def show(self, frame: Frame) -> None:
        panels = frame.split(PANEL_WIDTH)
        if self.reverse_panels:
            panels = tuple(reversed(panels))
        if len(panels) != len(self.matrices):
            raise ValueError("logical frame does not match physical panel count")
        for matrix, panel in zip(self.matrices, panels):
            matrix.display(panel)

    def close(self) -> None:
        for matrix in self.matrices:
            matrix.close()
