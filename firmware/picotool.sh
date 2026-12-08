#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
image=mel-framework-anims-builder:pico-2.3.1-trixie
docker build --tag "$image" --file "$root/firmware/Dockerfile" "$root/firmware"
backup="$HOME/firmware-backups/framework16"
mkdir -p "$backup"
# Only USB character devices are granted; no privileged container.
# Run as root inside container to access the bootloader USB device.
docker run --rm --user 0:0 \
  --device-cgroup-rule 'c 189:* rwm' \
  --mount type=bind,source=/dev/bus/usb,target=/dev/bus/usb \
  --mount "type=bind,source=$backup,target=/backups" \
  --mount "type=bind,source=$root,target=/workspace,readonly" \
  --entrypoint /usr/local/bin/picotool "$image" "$@"
