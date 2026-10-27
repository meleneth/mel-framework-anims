"""Composable animations for Framework LED Matrix modules."""

from .animation import Animation, hold, repeat, sequence, transition
from .frame import Frame

__all__ = ["Animation", "Frame", "hold", "repeat", "sequence", "transition"]
__version__ = "0.1.0"

