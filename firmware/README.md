# Portable firmware core (first slice)

This is a native-testable C++20 core, not yet flashable firmware. Two scenes are implemented: barber-pole and panels. The latter uses continuous fixed-point interpolation; barber-pole preserves its original discrete timing. No hardware driver, USB protocol, clock synchronization or transitions are implemented yet. The existing Python application remains unchanged.

    cmake -S firmware -B build/firmware-native
    cmake --build build/firmware-native
    ctest --test-dir build/firmware-native --output-on-failure

The logical canvas is 18x34, with two 9x34 viewports. The time-based renderer does not depend on how often it is called. The engine currently accepts a scene ID and local start time; scheduling future changes and synchronized clocks are separate pending features.
