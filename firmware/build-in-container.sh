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
  cmake -S firmware/rp2040 -B build/docker-pico -G Ninja -DCMAKE_BUILD_TYPE=Release
  cmake --build build/docker-pico
  test -s build/docker-pico/mel_matrix.uf2
  arm-none-eabi-size build/docker-pico/mel_matrix.elf
  printf 'UF2: build/docker-pico/mel_matrix.uf2\n'
fi
