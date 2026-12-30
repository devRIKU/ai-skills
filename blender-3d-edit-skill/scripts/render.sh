#!/usr/bin/env bash
# render.sh — render a generated scene.py headless with Blender.
#
#   ./render.sh build/scene.py
#
# Needs Blender 4.x on PATH (https://www.blender.org/download/).
# EEVEE is used on purpose: a 6-12 s 1080x1920 sequence renders in a few
# minutes on a laptop GPU, where Cycles would take an hour.
set -euo pipefail

SCENE="${1:-build/scene.py}"

if ! command -v blender >/dev/null 2>&1; then
  echo "render.sh: blender not found on PATH." >&2
  echo "  Install Blender 4.x, or use the 2D fallback:" >&2
  echo "  python scripts/fake3d_preview.py --timeline build/timeline.json --config config/typography_preset.json --out build/frames" >&2
  exit 1
fi

# --factory-startup skips the user prefs, -noaudio skips the audio device:
# both save a few hundred MB and several seconds on a small VM.
blender -b --factory-startup -noaudio -P "$SCENE"
