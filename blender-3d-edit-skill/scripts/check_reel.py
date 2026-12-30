#!/usr/bin/env python3
"""
check_reel.py — does the finished reel meet the platform spec?

    python check_reel.py reel.mp4 [--width 1080 --height 1920 --fps 30]

Parses `ffmpeg -i` (no ffprobe needed) and checks: 9:16 resolution, frame
rate, an audio stream, and that the length matches the timeline.
Exit code 0 = all checks pass.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys

DUR = re.compile(r"Duration: (\d+):(\d+):([\d.]+)")
VIDEO = re.compile(r"Video: .*?(\d{2,5})x(\d{2,5})")
FPS = re.compile(r"([\d.]+) fps")


def probe(path: str) -> dict:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-i", path],
                          capture_output=True, text=True)
    err = proc.stderr
    m = DUR.search(err)
    dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else None
    mv = VIDEO.search(err)
    mf = FPS.search(err)
    return {
        "duration": dur,
        "width": int(mv.group(1)) if mv else None,
        "height": int(mv.group(2)) if mv else None,
        "fps": float(mf.group(1)) if mf else None,
        "has_audio": "Audio:" in err,
        "has_video": "Video:" in err,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Validate a finished reel")
    ap.add_argument("reel")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--max-duration", type=float, default=180.0,
                    help="Reels over 3 min are not recommended to new audiences")
    ap.add_argument("--expect-duration", type=float, default=0.0)
    args = ap.parse_args()

    p = probe(args.reel)
    checks = []
    checks.append(("video stream", p["has_video"]))
    checks.append(("audio stream", p["has_audio"]))
    checks.append(("resolution %dx%d" % (args.width, args.height),
                   (p["width"], p["height"]) == (args.width, args.height)))
    checks.append(("fps %.0f" % args.fps, p["fps"] is not None and abs(p["fps"] - args.fps) < 0.6))
    checks.append(("duration <= %.0fs" % args.max_duration,
                   p["duration"] is not None and p["duration"] <= args.max_duration))
    if args.expect_duration:
        checks.append(("duration matches timeline (%.2fs)" % args.expect_duration,
                       p["duration"] is not None and abs(p["duration"] - args.expect_duration) < 0.35))

    print("reel: %s" % args.reel)
    print("  %.2fs | %sx%s | %s fps | audio=%s"
          % (p["duration"] or 0, p["width"], p["height"], p["fps"], p["has_audio"]))
    failed = 0
    for name, ok in checks:
        print("  [%s] %s" % ("PASS" if ok else "FAIL", name))
        failed += 0 if ok else 1
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
