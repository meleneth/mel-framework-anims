#!/usr/bin/env bash
set -euo pipefail
cd /workspace
case "${1:-all}" in
  all|native|pico) mode="${1:-all}" ;;
  *) printf 'Usage: %s [all|native|pico]\n' "$0" >&2; exit 2 ;;
esac
if [[ "$mode" == all || "$mode" == native ]]; then
  cmake -S firmware -B build/docker-native -G Ninja -DCMAKE_BUILD_TYPE=Release
  cmake --build build/docker-native
  ctest --test-dir build/docker-native --output-on-failure
  PYTHONPATH=src python3 -m unittest discover -s tests -v
fi
if [[ "$mode" == all || "$mode" == pico ]]; then
  cmake -S firmware/rp2040 -B build/docker-pico -G Ninja -DCMAKE_BUILD_TYPE=Release -DMEL_DEFAULT_SIDE=0
  cmake --build build/docker-pico
  test -s build/docker-pico/mel_matrix.uf2
  arm-none-eabi-size build/docker-pico/mel_matrix.elf
  python3 - <<'PY'
from pathlib import Path
capacity = 1024 * 1024
used = Path("build/docker-pico/mel_matrix.bin").stat().st_size
if used > capacity:
    raise SystemExit("Firmware exceeds verified 1 MiB flash capacity")
print(f"Flash image: {used:,} / {capacity:,} bytes ({used/capacity:.2%}); {capacity-used:,} bytes remaining")
PY
  cmake -S firmware/rp2040 -B build/docker-pico-left -G Ninja -DCMAKE_BUILD_TYPE=Release -DMEL_DEFAULT_SIDE=1
  cmake --build build/docker-pico-left
  test -s build/docker-pico-left/mel_matrix.uf2
  printf 'UF2: build/docker-pico/mel_matrix.uf2 (right), build/docker-pico-left/mel_matrix.uf2 (left)\n'
fi
