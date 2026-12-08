#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
image=mel-framework-anims-builder:pico-2.3.1-trixie
docker build --tag "$image" --file "$root/firmware/Dockerfile" "$root/firmware"
docker run --rm --user "$(id -u):$(id -g)" \
  --env HOME=/tmp --mount "type=bind,source=$root,target=/workspace" \
  "$image" "$@"
