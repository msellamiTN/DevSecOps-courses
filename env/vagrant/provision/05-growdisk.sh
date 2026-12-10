#!/usr/bin/env bash
# Grow root LV to whatever the underlying disk offers (after a Resize-VHD on
# the host). Idempotent no-op when the disk was never expanded.
set -euo pipefail

echo "=== growdisk: current state ==="
df -h / | tail -1

# sda3 is the LVM PV on boxen/ubuntu-24.04 — growpart expands it into free
# sectors left by Resize-VHD, then pvresize/lvextend/resize2fs follow through.
if command -v growpart >/dev/null 2>&1; then
  growpart /dev/sda 3 2>/dev/null && echo "→ partition sda3 grown" || echo "→ sda3 already at max (or no free sectors)"
else
  apt-get install -y -qq cloud-guest-utils >/dev/null 2>&1 || true
  command -v growpart >/dev/null 2>&1 && growpart /dev/sda 3 2>/dev/null && echo "→ partition sda3 grown" || echo "→ growpart unavailable/no-op"
fi

pvresize /dev/sda3 2>/dev/null && echo "→ PV resized" || echo "→ pvresize no-op"
lvextend -l +100%FREE /dev/mapper/ubuntu--vg-ubuntu--lv 2>/dev/null \
  && resize2fs /dev/mapper/ubuntu--vg-ubuntu--lv \
  && echo "→ root LV extended" || echo "→ LV already spans the VG"

df -h / | tail -1
