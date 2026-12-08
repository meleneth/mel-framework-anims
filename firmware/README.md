# Portable firmware core

Native-testable C++20 core, not yet flashable firmware. Two scenes: barber-pole and panels. Panels uses continuous fixed-point interpolation. The Python application remains unchanged.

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

Latest valid scene selection replaces pending selection. Future changes activate only when advance(now) reaches the deadline, preserving elapsed time after late rendering. Host must translate a shared target time into each device's local clock; clock estimation and USB integration are not yet implemented. Decoder has bounded memory and CRC validation; a truncated frame may delay resynchronization until its declared length is received. No physical device support, transitions or remaining scenes yet.
