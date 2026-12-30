#!/usr/bin/env python3
"""
make_reel.py — one command: song + lyrics -> finished 9:16 reel.

    python make_reel.py --audio song.mp3 --lyrics lyrics.txt \
        --style typography --out reel.mp4

    python make_reel.py --audio song.mp3 --lyrics lyrics.txt \
        --style blockworld --out reel.mp4 --config config/minecraft_preset.json

Stages (each is also runnable on its own):
    analyze_audio.py -> plan_timeline.py -> build_*_scene.py -> blender ->
    compose.py -> check_reel.py

--no-blender swaps the Blender render for fake3d_preview.py (2D, typography
style only) so you can check timing and pacing in seconds.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def step(title: str) -> None:
    print("\n== %s" % title)


def run(cmd) -> None:
    print("   $ " + " ".join(os.path.basename(c) if c == sys.executable else c for c in cmd))
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        sys.exit("\nmake_reel: step failed (%d). Fix the error above and re-run."
                 % proc.returncode)


def main() -> None:
    ap = argparse.ArgumentParser(description="Song + lyrics -> 9:16 3D edit reel")
    ap.add_argument("--audio", required=True)
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--style", choices=["typography", "blockworld"], default="typography")
    ap.add_argument("--out", default="reel.mp4")
    ap.add_argument("--config", default="",
                    help="preset JSON; defaults to config/<style>_preset.json")
    ap.add_argument("--workdir", default="build")
    ap.add_argument("--no-blender", action="store_true",
                    help="use the 2D fallback renderer instead of Blender")
    ap.add_argument("--cover", type=float, default=None,
                    help="timestamp (s) for a cover still")
    args = ap.parse_args()

    cfg = args.config or os.path.join(
        HERE, "..", "config",
        "typography_preset.json" if args.style == "typography" else "minecraft_preset.json")
    wd = os.path.abspath(args.workdir)
    frames = os.path.join(wd, "frames")
    os.makedirs(wd, exist_ok=True)
    if os.path.isdir(frames):
        shutil.rmtree(frames)

    py = sys.executable
    beats = os.path.join(wd, "beats.json")
    timeline = os.path.join(wd, "timeline.json")
    scene = os.path.join(wd, "scene.py")

    step("1/6 beat grid")
    run([py, os.path.join(HERE, "analyze_audio.py"), args.audio,
         "--out", beats, "--csv", os.path.join(wd, "beats.csv")])

    step("2/6 word timeline")
    run([py, os.path.join(HERE, "plan_timeline.py"), "--lyrics", args.lyrics,
         "--beats", beats, "--out", timeline])

    step("3/6 scene script")
    builder = "build_typography_scene.py" if args.style == "typography" else "build_blockworld_scene.py"
    run([py, os.path.join(HERE, builder), "--timeline", timeline,
         "--config", cfg, "--out", scene, "--frames-dir", frames])

    step("4/6 render")
    blender = shutil.which("blender")
    if args.no_blender:
        if args.style != "typography":
            sys.exit("make_reel: --no-blender only supports --style typography")
        run([py, os.path.join(HERE, "fake3d_preview.py"), "--timeline", timeline,
             "--config", cfg, "--out", frames])
    elif blender:
        run([blender, "-b", "-P", scene])
    else:
        sys.exit("make_reel: blender not found on PATH.\n"
                 "  Install Blender 4.x, or re-run with --no-blender for the 2D preview.")

    step("5/6 compose")
    cmd = [py, os.path.join(HERE, "compose.py"), "--frames", frames,
           "--audio", args.audio, "--out", args.out]
    if args.cover is not None:
        cmd += ["--cover", str(args.cover), "--cover-out", os.path.join(wd, "cover.png")]
    run(cmd)

    step("6/6 check")
    run([py, os.path.join(HERE, "check_reel.py"), args.out])

    print("\nreel ready: %s" % os.path.abspath(args.out))


if __name__ == "__main__":
    main()
