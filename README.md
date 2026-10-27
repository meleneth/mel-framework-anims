# mel-framework-anims

A small, installable animation engine for the two Framework Laptop 16 LED
Matrix modules. The pair is exposed to scene authors as one 18×34 grayscale
canvas. Animations are Python iterables: a scene draws a frame, yields it, and
keeps going.

```python
from collections.abc import Iterator
from mel_framework_anims import Frame
from mel_framework_anims.registry import scene

@scene("my-scene")
def my_scene() -> Iterator[Frame]:
    x = 0
    while True:
        yield Frame.blank().rect(x, 4, 4, 4, 255, fill=False)
        x = (x + 1) % 18
```

Generators compose with normal Python:

```python
from mel_framework_anims import hold, sequence, transition

animation = sequence(
    hold(first, 12),
    transition(first, second, 8),
    hold(second, 12),
)
```

## Install and run

Python 3.11 or newer is required.

```sh
python -m pip install .
mel-framework-anims --list-scenes
mel-framework-anims panels --brightness 72 --fps 12
```

The built-in scenes are `aurora`, `barber-pole`, `burning-fuse`, `electric-storm`,
`floating-spheres`, `lava-lamp`, `lightning-strike`, `matrix-rain`, `meshed-gears`,
`pachinko`, `panels`, `pinball`, `ramp-roll`, `rotating-checkerboard`,
`square-painter`, `squares`, `star-wars-kid`, `t-maze`, `tactical-map`,
`tetris`, and `water-wheel`.

`water-wheel` uses a lightweight particle model: gravity and drag move two
fluids, impacts add torque to the wheel, and denser water settles below oil.
It is an LED-scale animation, not a numerical fluid solver.

The running player exposes a user-only Unix socket. Switch it from another
terminal without restarting the hardware process:

```sh
mel-framework-anims --status
mel-framework-anims --switch squares
mel-framework-anims --next
```

Scene changes cross-fade by default. Use `--transition-frames 0` for hard cuts,
or choose another duration when starting the player. The socket defaults to
`$XDG_RUNTIME_DIR/mel-framework-anims.sock` and can be overridden with
`--socket PATH` for both the player and control commands.

Transitions are independent from scenes. The built-ins are `crossfade`,
`dissolve`, `slide`, and `wipe`:

```sh
mel-framework-anims --list-transitions
mel-framework-anims panels --transition slide
mel-framework-anims --set-transition dissolve
```

Run a timed playlist by naming scenes and a dwell time. The first listed scene
starts immediately; transition frames do not consume its dwell budget.

```sh
mel-framework-anims --playlist panels,squares --scene-seconds 20 --transition wipe
mel-framework-anims --set-playlist squares,panels --scene-seconds 12
```

For development:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

## User service

The repository includes a source-checkout launcher and a systemd user unit. On
this workstation they are installed as `~/.local/bin/mel-framework-anims` and
`~/.config/systemd/user/framework-matrix.service`. The service keeps the
existing unit name so an enabled legacy installation can be upgraded in place.

```sh
systemctl --user daemon-reload
systemctl --user restart framework-matrix.service
mel-framework-anims --status
```

The package uses Framework's documented USB serial protocol. It does not flash
or replace module firmware. Scene code lives in `src/mel_framework_anims/scenes`;
hardware concerns stay in `hardware.py`, and frame scheduling stays in
`player.py`.
