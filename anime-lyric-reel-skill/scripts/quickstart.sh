#!/usr/bin/env bash
# quickstart.sh — the whole skill in one command, with no image credits spent.
#
# Renders the bundled demo lyrics against a synthetic click track, producing:
#   ./reel_demo/reel_demo.mp4      (32 s mock reel, 540x960)
#   ./reel_demo/storyboard.png     (contact sheet of the edit)
#   ./reel_demo/prompts.md         (every shot + its image prompt)
#   ./reel_demo/lyrics.srt         (captions sidecar)
#
# Usage: bash quickstart.sh [outdir]

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(dirname "$HERE")"
OUTDIR="${1:-./reel_demo}"
PY="${PYTHON:-python3}"

fail() { printf '\n  ✗ %s\n\n' "$1" >&2; exit 1; }

command -v "$PY" >/dev/null 2>&1 || fail "python3 not found (set \$PYTHON to override)"

"$PY" - <<'EOF' || fail "missing Python deps — run: pip install -r requirements.txt"
import sys
missing = []
try:
    import PIL  # noqa: F401
except Exception:
    missing.append("Pillow")
try:
    import numpy  # noqa: F401
except Exception:
    missing.append("numpy")
if missing:
    print("missing:", ", ".join(missing))
    sys.exit(1)
EOF

PYTHONPATH="$HERE" "$PY" - <<'EOF'
import sys
import common
try:
    common.ffmpeg_bin()
except SystemExit:
    sys.exit(1)
EOF

printf '\n  anime lyric reel · demo rehearsal\n\n'

"$PY" "$HERE/render.py" \
    --lyrics "$SKILL/examples/demo_lyrics.json" \
    --duration 32 \
    --mock \
    --build "$OUTDIR" \
    --out "$OUTDIR/reel_demo.mp4"

printf '\n  Open these:\n'
printf '    %s/reel_demo.mp4      the mock reel\n' "$OUTDIR"
printf '    %s/storyboard.png     the edit as a contact sheet\n' "$OUTDIR"
printf '    %s/prompts.md         every shot + its image prompt\n\n' "$OUTDIR"
printf '  Next: replace the placeholder frames with generated images and\n'
printf '  swap the click track for the real song (see SKILL.md, step 3).\n\n'
