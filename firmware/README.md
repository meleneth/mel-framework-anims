# Portable firmware core

Native-testable C++20 core, experimental RP2040 build target, not yet hardware verified. Two scenes: barber-pole and panels. Panels uses continuous fixed-point interpolation. The Python application remains unchanged.

    cmake -S firmware -B build/firmware-native
    cmake --build build/firmware-native
    ctest --test-dir build/firmware-native --output-on-failure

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

Latest valid scene selection replaces pending selection. Future changes activate only when advance(now) reaches the deadline, preserving elapsed time after late rendering. Host must translate a shared target time into each device's local clock; clock estimation and USB integration are not yet implemented. Decoder has bounded memory and CRC validation; a truncated frame may delay resynchronization until its declared length is received. Physical adapter is experimental; transitions and remaining scenes are pending.

## Experimental RP2040 build

    cmake -S firmware/rp2040 -B build/firmware-pico -DCMAKE_BUILD_TYPE=Release
    cmake --build build/firmware-pico

Requires Pico SDK with TinyUSB submodule and ARM GCC. Expected output mel_matrix.uf2. Do not flash until cross-build and module revision have been verified. Supports DVT/later wiring only, not EVT. Uses GPIO 26/27 I2C1 at 1 MHz, address 0x30, GPIO29 shutdown, GPIO0 sleep detection. Scaling is fixed at 50, unused channels zero. Initialization blanks PWM before enabling software output. I2C failures disable hardware and retry after a second. USB uses SDK CDC stdio; currently requires an open host connection to illuminate. No autonomous USB disconnect operation, DMA, dual core or measured FPS yet. Verify binary transparency and USB suspend behavior before deployment. Physical DIP2 boot recovery is retained; use official Framework recovery documentation.

Register mapping and initialization referenced from FrameworkComputer/is31fl3741-rs src/devices.rs and src/lib.rs, and FrameworkComputer/inputmodule-rs ledmatrix/src/main.rs and fl16-inputmodules/src/led_hal.rs. Mapping is the DVT CALC_PIXEL table expressed as linear register offsets; not EVT. The upstream sources should be pinned and license notices reviewed before distributing firmware.
