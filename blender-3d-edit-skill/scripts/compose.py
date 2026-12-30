#!/usr/bin/env python3
"""
compose.py — frames + audio -> finished 9:16 reel (H.264 + AAC, faststart).

    python compose.py --frames build/frames --audio song.mp3 --out reel.mp4

Applies the finish that makes a render read as an "edit" rather than a
render: slight contrast/saturation lift, vignette, film grain, yuv420p.
Accepts a PNG or a JPEG frame sequence.
Optionally pulls a cover frame.

    python compose.py --frames build/frames --audio song.mp3 --out reel.mp4 \
        --cover 1.2 --cover-out cover.png
"""
from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys


def run(cmd) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit("ffmpeg failed:\n" + proc.stderr[-2000:])


def filter_chain(contrast, saturation, brightness, vignette, grain, fade_out, size=""):
    parts = []
    if size:
        parts.append("scale=%s:flags=lanczos" % size.replace("x", ":"))
    parts.append("eq=contrast=%.3f:saturation=%.3f:brightness=%.3f"
                 % (contrast, saturation, brightness))
    if vignette:
        parts.append("vignette=angle=PI/5")
    if grain:
        parts.append("noise=alls=%d:allf=t" % grain)
    if fade_out[1] > 0:
        parts.append("fade=t=out:st=%.2f:d=%.2f" % (fade_out[0], fade_out[1]))
    parts.append("format=yuv420p")
    return ",".join(parts)


def main() -> None:
    ap = argparse.ArgumentParser(description="Composite a frame sequence + audio into a reel")
    ap.add_argument("--frames", required=True, help="dir holding frame_0001.png ...")
    ap.add_argument("--audio", default="", help="song file; omit for a silent reel")
    ap.add_argument("--out", default="reel.mp4")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--contrast", type=float, default=1.06)
    ap.add_argument("--saturation", type=float, default=1.12)
    ap.add_argument("--brightness", type=float, default=0.01)
    ap.add_argument("--no-vignette", action="store_true")
    ap.add_argument("--grain", type=int, default=6, help="0 = no grain")
    ap.add_argument("--fade-out", type=float, default=0.0,
                    help="seconds of fade to black at the end (0 = off)")
    ap.add_argument("--cover", type=float, default=None,
                    help="timestamp (s) to export a still from")
    ap.add_argument("--cover-out", default="cover.png")
    ap.add_argument("--size", default="",
                    help="resize the output, e.g. 540x960 (preview) or 1080x1920 (upscale a lite render)")
    ap.add_argument("--preset", default="slow",
                    help="x264 speed preset: ultrafast/veryfast/fast/medium/slow")
    ap.add_argument("--threads", type=int, default=0,
                    help="limit ffmpeg threads (small VMs: 2)")
    args = ap.parse_args()

    frames = sorted(glob.glob(os.path.join(args.frames, "frame_*.png")) +
                    glob.glob(os.path.join(args.frames, "frame_*.jpg")))
    if not frames:
        sys.exit("compose: no frame_*.png or frame_*.jpg in " + args.frames)
    n_frames = len(frames)
    duration = n_frames / float(args.fps)
    ext = os.path.splitext(frames[0])[1]
    pattern = os.path.join(args.frames, "frame_%04d" + ext)

    fade = (duration - args.fade_out, args.fade_out) if args.fade_out > 0 else (0.0, 0.0)
    chain = filter_chain(args.contrast, args.saturation, args.brightness,
                         not args.no_vignette, args.grain, fade, args.size)

    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-framerate", str(args.fps), "-i", pattern]
    if args.audio:
        cmd += ["-i", args.audio]
    cmd += ["-filter_complex", "[0:v]%s[v]" % chain, "-map", "[v]"]
    if args.audio:
        cmd += ["-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    if args.threads:
        cmd += ["-threads", str(args.threads)]
    cmd += ["-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
            "-pix_fmt", "yuv420p", "-r", str(args.fps),
            "-movflags", "+faststart", args.out]
    run(cmd)

    print("composed %d frames (%.2fs @ %d fps) -> %s  [%.1f MB]"
          % (n_frames, duration, args.fps, args.out, os.path.getsize(args.out) / 1e6))

    if args.cover is not None:
        idx = min(max(int(args.cover * args.fps), 1), n_frames)
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
             "-i", os.path.join(args.frames, "frame_%04d%s" % (idx, ext)),
             "-frames:v", "1", args.cover_out])
        print("cover -> %s" % args.cover_out)


if __name__ == "__main__":
    main()
