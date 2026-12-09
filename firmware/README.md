# Portable firmware core

Native-testable C++20 core, experimental RP2040 build target, not yet hardware verified. Two scenes: barber-pole and panels. Panels uses continuous fixed-point interpolation. The Python application remains unchanged.

    ./firmware/build.sh native

The logical canvas is 18x34 with two 9x34 viewports. Rendering depends on elapsed time, not frame count.

## Protocol v1

Transport-independent byte stream intended for USB CDC. Frame: magic 4d 46, version 01, opcode u8, sequence LE16, payload length LE16 (max 640), payload, CRC16-CCITT-FALSE LE16 covering version through payload. Responses echo sequence and set opcode bit 7; first payload byte is status (0 success, 1 length, 2 value, 3 unknown opcode, 4 late timestamp).

| Opcode | Request | Success response after status |
|---|---|---|
| 1 | empty | version, width, height (u8 each) |
| 2 | scene u8, local start time LE64 microseconds (0 immediate) | empty |
| 3 | empty | scene u8, side u8, fps LE16, start LE64, pending u8 |
| 4 | side u8 (0 left, 1 right) | empty |
| 5 | fps LE16 (1–240) | empty |
| 6 | empty | local monotonic time LE64 microseconds |
| 7 | empty | NUL-terminated scene names in ID order |

Latest valid scene selection replaces pending selection. Future changes activate only when advance(now) reaches the deadline, preserving elapsed time after late rendering. The host client estimates each device clock from the minimum round-trip sample and translates a common future deadline into local time. Continuous drift correction and atomic two-device commitment are not yet implemented. Decoder has bounded memory and CRC validation; a truncated frame may delay resynchronization until its declared length is received. Physical adapter is experimental; transitions and remaining scenes are pending.

## Experimental RP2040 build

    ./firmware/build.sh

Docker is the only host build dependency. The Debian Trixie image contains ARM GCC, native GCC, CMake, Ninja and Pico SDK 2.3.1 pinned to its commit with recursive submodules. The default build runs native tests before cross-compiling. Use `./firmware/build.sh pico` for a cross-build alone. Outputs are owned by the calling user, under `build/docker-pico/`; expected output `mel_matrix.uf2`. No USB passthrough or privileged container is used. The base image and Debian package versions are not digest-pinned. Do not flash until cross-build and module revision have been verified. Supports DVT/later wiring only, not EVT. Uses GPIO 26/27 I2C1 at 1 MHz, address 0x30, GPIO29 shutdown, GPIO0 sleep detection. Scaling is fixed at 50, unused channels zero. Initialization blanks PWM before enabling software output. I2C failures disable hardware and retry after a second. USB uses SDK CDC stdio; runs while USB is configured and not suspended, regardless of whether a serial client is open. No DMA, dual core or measured FPS yet. Verify binary transparency and USB suspend behavior before deployment. Physical DIP2 boot recovery is retained; use official Framework recovery documentation.

Register mapping and initialization referenced from FrameworkComputer/is31fl3741-rs src/devices.rs and src/lib.rs, and FrameworkComputer/inputmodule-rs ledmatrix/src/main.rs and fl16-inputmodules/src/led_hal.rs. Mapping is the DVT CALC_PIXEL table expressed as linear register offsets; not EVT. The upstream sources should be pinned and license notices reviewed before distributing firmware.

The previous revision produced a UF2 on the owner's Docker host. Rebuild this revision before flashing.

## Linux controller

Install the package normally with pip, which provides the mel-matrix executable.
For an uninstalled checkout use PYTHONPATH=src python3 -m mel_framework_anims.firmware_control.

    mel-matrix --device /dev/ttyACM0 --list-scenes
    mel-matrix --device /dev/ttyACM0 --side 0 --fps 120 --switch panels
    mel-matrix --device LEFT --device RIGHT --assign-pair --switch barber-pole

Explicit device paths are recommended for initial testing. Automatic discovery uses /dev/serial/by-id product naming, which still needs verification on hardware. Side assignment is volatile. The controller closes the ports after each invocation; the animation continues while USB remains configured. Clock synchronization is an initial offset estimate, not a continuous drift discipline. A partial switch is reported rather than silently accepted. Stop the old Python streaming service before testing.

## Performance counters

Opcode 8 (empty request) returns status followed by 15 little-endian uint64 values in this order:

uptime_us, rendered, presented, changed_frames, missed, render_us, present_us, i2c_us, i2c_transactions, i2c_bytes, i2c_errors, decode_errors, init_failures, render_max_us, present_max_us.

Counters are lifetime cumulative since boot, except maxima (lifetime peak) and uptime. Rendered counts attempts, presented counts successful logical presents including no-op frames, changed_frames counts successful presents with actual I2C writes. Missed counts skipped scheduled presentation slots while active. I2C time, transaction attempts and positively acknowledged byte counts include initialization, exclude slave address bytes and do not count partial bytes when the SDK returns an error. Present duration includes mapping and bus writes. Render duration includes viewport extraction. Neither counter proves optical refresh or atomic updates.

    mel-matrix --device /dev/ttyACM0 --stats
    mel-matrix --device /dev/ttyACM0 --switch panels --fps 120 --benchmark 10
    mel-matrix --device /dev/ttyACM0 --switch panels --fps 240 --benchmark 10

Benchmarks use differences in device counters, not host polling frequency. The two current scenes have deliberately slow visual motion, so changed FPS is expected to be lower than render FPS; a dense stress scene is still pending. Native build now runs the Python regression suite too.

## Recovery-first firmware (mandatory preflight)

Do not install this image until independent hardware BOOTSEL access has been identified and tested, or you explicitly accept that a failure before application startup can strand the module. Software recovery is not equivalent to hardware BOOTSEL.

On every normal boot the LED driver stays physically disabled until an explicit arm command. USB remains available while disarmed. Opcode 10 takes one byte (0 disarm, 1 arm). Opcode 9 takes exactly ASCII BOOT and requests ROM bootloader after acknowledging. Both retain protocol v1 framing. A 3-second hardware watchdog is fed only in the main loop. A watchdog timeout that restarts into main immediately enters ROM BOOTSEL. Three consecutive matrix initialization/presentation failures also enter BOOTSEL. No activity LED is configured for ROM reset (GPIO29 is driver shutdown). The SDK additionally supports 1200-baud CDC reset and its vendor reset interface independently of our command parser, but both depend on working USB firmware.

    mel-matrix --device /dev/ttyACM0 --bootloader
    stty -F /dev/ttyACM0 1200

Use one explicit custom device path at a time, never both. The 1200 baud command is a fallback for custom firmware only, not a documented stock reset. Verify disappearance of the selected CDC device and enumeration of the ROM bootloader before copying anything. No automatic flashing is implemented. Do not flash if the correct stock image is unavailable or board compatibility is unresolved. First prove stock -> ROM -> stock recovery using the correct board-specific official image, then test independent hardware recovery. After installing custom firmware, test both software bootloader paths while still disarmed before arming LED output. Keep the other module stock.

    mel-matrix --device /dev/ttyACM0 --arm --switch panels
    mel-matrix --device /dev/ttyACM0 --disarm

The watchdog cannot protect against broken boot2, invalid startup code, loss of USB hardware or failure before watchdog setup. No hardware test of this recovery implementation has been performed yet.

## USB recovery utility

The container builds a separate USB-enabled picotool 2.3.0 pinned to its commit. The SDK-generated picotool is intentionally file-only and cannot access devices. The wrapper exposes USB character devices without privileged mode, mounts the checkout read-only and the host backup directory at /backups. Backup files may be root-owned.

With exactly one RP2040 in ROM mode:

    ./firmware/picotool.sh info -a
    ./firmware/picotool.sh save -a /backups/matrix-port-3.2-stock.uf2
    ./firmware/picotool.sh verify /backups/matrix-port-3.2-stock.uf2

Do not load or erase flash during backup. Confirm physical flash capacity and preserve the backup before proceeding. Container USB access and the new picotool build remain hardware-unverified.

## Sequential dual-module deployment

    ./firmware/flash-both.py
    ./firmware/flash-both.py --fps 240 --scene panels
    ./firmware/flash-both.py --disarmed

Run as the normal Docker user. Defaults to the observed Framework USB paths 3.2 (left) and 3.3 (right); override with --left and --right for other machines. Stops the legacy service, builds and tests, enters ROM on one module at a time, saves and verifies any stock firmware before writing, verifies the new image and checks the custom protocol before proceeding. Existing stock backups are never overwritten. The first stock backup is expected to be a 1 MiB flash UF2 (2 MiB on disk). Assigns observed viewport convention left=1/right=0 and schedules a common scene start. Fails closed on unexpected USB topology or missing backup. A failure may leave one module updated or in ROM; inspect before retrying. No automatic rollback. Physical BOOTSEL access remains unverified. This script is not yet tested on hardware.

## Native scene expansion

New scenes: aurora, lava-lamp, matrix-rain, rotating-checkerboard, floating-spheres, electric-storm, storm-curtain, stress. Existing IDs remain stable. Effects are elapsed-time functions over the entire canvas; aurora, spheres and storm use a compositor with explicit grayscale masks, opacity, over/add/max/multiply. Storm-curtain layers aurora and electric-storm. These are native adaptations, not pixel-exact Python ports. Floating-point phase wraps hourly; no stateful physics or transitions in this revision. Stress changes all pixels at the tested frame rates and is intended for short benchmarks, not sustained display use.

    ./firmware/flash-both.py --fps 120 --scene storm-curtain
    mel-matrix --switch stress --fps 120 --benchmark 10
    mel-matrix --switch aurora

## Live transitions and additional scenes

Native adaptations: squares, burning-fuse, lightning-strike, meshed-gears.
Opcode 11 schedules a live transition: scene u8, start LE64, type u8
(1 crossfade, 2 wipe, 3 slide, 4 dissolve), duration LE64 microseconds
(1..10000000). Opcode 12 returns capability byte 1. Existing immediate
selection remains unchanged. Both outgoing and incoming scenes advance
on their own elapsed clocks; interrupting a transition captures its exact
logical boundary frame, bounding memory and computation. The CLI checks
capabilities on all devices before scheduling. Clocks are still estimated
independently; no atomic multi-device transaction or drift correction.

    mel-matrix --switch meshed-gears --transition slide --duration 1.5
    mel-matrix --switch aurora --transition crossfade --duration 2

For benchmarks, the CLI waits until the scheduled transition completes.
Native adaptations are not exact Python frame reproductions.

## Autonomous programs

    mel-matrix --program firmware/programs/showcase.json --arm --fps 120
    mel-matrix --program-status

Programs contain 1–32 cues, each with scene, seconds, transition and blend_seconds.
Duration includes the incoming blend. First cue starts directly; subsequent
cues (including the loop boundary) transition from the preceding live scene.
The device calculates the current cue directly from elapsed time modulo
cycle duration, so missed frames and suspended output do not accumulate
sequencing errors. Manual scene switching exits the program at its scheduled
boundary. Programs are volatile, not stored in flash.

Opcode 13 payload: start LE64, count u8, then count records of scene u8,
transition u8, duration LE32 milliseconds, blend LE32 milliseconds.
Opcode 14 returns active u8, pending u8, active epoch LE64, pending epoch LE64.
Opcode 12 is a capability bitmask: bit 0 transitions, bit 1 programs.
Both panels receive the same program and independently execute it; clock
drift and multi-device partial command failures remain possible.

## Default showcase deployment

    ./firmware/flash-both.py
    ./firmware/flash-both.py --fps 240
    ./firmware/flash-both.py --scene panels
    ./firmware/flash-both.py --program /path/to/program.json

Default deployment uploads the looping showcase, then arms both panels.
A scene override retains single-scene behavior. Programs remain volatile;
power cycling still disarms the modules. Added iris (center-out elliptical
pixel-distance reveal), shutters (center seam outward), ripple (staggered
vertical reveal), and new interference, orbital-trails, star-tunnel scenes.
New transition IDs 5–7 are advertised via capability bit 2. Existing IDs
remain stable. Explicit pair assignment follows the observed left=1/right=0
convention. New effects and deployment path need hardware benchmarking.

## Melstars

A grayscale adaptation of the original XYZ-twisting star/flamebuffer effect,
not a source port. Fifteen points in three depth planes rotate and twist in
3D, perspective-project onto the shared canvas, and emit additive, rising,
decaying sparks. Twelve bounded historical slices reconstruct the flamebuffer
from elapsed time, independent of frame cadence, with a 24-second rotation
cycle. The default showcase opens with Melstars.

    ./firmware/flash-both.py --scene melstars
    mel-matrix --switch melstars --fps 120 --benchmark 10

Performance on RP2040 remains unmeasured.

## Expanded showcase

The default includes every artistic native scene, excluding stress.
New: hypercube (4D double projection), event-horizon (masked accretion disk),
dna, moire, radar, fireworks, digital-clockwork, plasma. Rotating checkerboard
is now near the beginning. All effects remain functions of elapsed time.
The build prints raw binary flash occupancy against the verified 1 MiB
capacity (not the UF2 container size). No new image or video assets required.

## Boot-time showcase and six graphics studies

Normal boot now arms the display after a two-second USB recovery window,
subject to USB and sleep gating. The showcase is compiled from the same JSON
used by the host. Build produces separate left/right UF2s with baked viewport
defaults; flash-both chooses by physical port, disarms each module after flash,
then schedules a shared epoch and arms both unless --disarmed is specified.
After a cold boot the two clocks start independently, so exact phase alignment
is not guaranteed without a host resynchronization. Watchdog and ROM recovery
remain unchanged. --disarmed is volatile.

Added Julia fractal, bounded Conway Life replay, heightfield voxel flight,
articulated walker, signed-distance morph, and analytic sphere/floor raycasting.
The showcase has 31 artistic scenes. CPU cost remains to be measured.
