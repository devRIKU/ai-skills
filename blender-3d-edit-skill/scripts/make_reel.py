#!/usr/bin/env python3
"""
make_reel.py — one command: song + lyrics -> finished 9:16 reel.

    python make_reel.py --audio song.mp3 --lyrics lyrics.txt \
        --style typography --out reel.mp4

    --style typography   extruded 3D kinetic type, dark studio (9:16)
    --style blockworld   voxel world + sweeping camera (9:16)
    --style dreamscape   pastel storybook world, gold serif type (16:9)
    --style mcgameplay   Minecraft first-person snow scene + HUD + pixel lyrics (16:9)

Stages (each is also runnable on its own):
    analyze_audio.py -> plan_timeline.py -> build_*_scene.py -> blender ->
    compose.py -> check_reel.py

--no-blender swaps the Blender render for fake3d_preview.py (2D, typography
style only) so you can check timing and pacing in seconds.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# --lite: the small-VM profile. Renders at half resolution, 8 samples, no
# motion blur, JPEG frames, then upscales in ffmpeg. ~4x fewer pixels and a
# ~10x faster encoder — the difference between "usable" and "overnight" on a
# 1-2 vCPU box with no GPU.
LITE = {
    "width": 540, "height": 960,
    "samples": 8,
    "motion_blur": False,
    "image_format": "JPEG",
    "jpeg_quality": 88,
    "threads": 2,
    "grid": 12,
    "noise_freq": 0.22,
}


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
    ap.add_argument("--style",
                    choices=["typography", "blockworld", "dreamscape", "mcgameplay"],
                    default="typography")
    ap.add_argument("--out", default="reel.mp4")
    ap.add_argument("--config", default="",
                    help="preset JSON; defaults to config/<style>_preset.json")
    ap.add_argument("--workdir", default="build")
    ap.add_argument("--no-blender", action="store_true",
                    help="use the 2D fallback renderer instead of Blender")
    ap.add_argument("--lite", action="store_true",
                    help="small-VM profile: half-res JPEG frames, 8 samples, no motion blur, fast encode")
    ap.add_argument("--cover", type=float, default=None,
                    help="timestamp (s) for a cover still")
    args = ap.parse_args()

    PRESETS = {
        "typography": "typography_preset.json",
        "blockworld": "minecraft_preset.json",
        "dreamscape": "dreamscape_preset.json",
        "mcgameplay": "mcgameplay_preset.json",
    }
    BUILDERS = {
        "typography": "build_typography_scene.py",
        "blockworld": "build_blockworld_scene.py",
        "dreamscape": "build_dreamscape_scene.py",
        "mcgameplay": "build_blockworld_scene.py",
    }
    cfg = args.config or os.path.join(HERE, "..", "config", PRESETS[args.style])
    wd = os.path.abspath(args.workdir)
    frames = os.path.join(wd, "frames")
    os.makedirs(wd, exist_ok=True)

    with open(cfg) as fh:
        cfg_data = json.load(fh)
    width, height = int(cfg_data.get("width", 1080)), int(cfg_data.get("height", 1920))

    if args.lite:
        with open(cfg) as fh:
            data = json.load(fh)
        for k, v in LITE.items():
            if k in ("grid", "noise_freq") and k not in data:
                continue
            data[k] = v
        cfg = os.path.join(wd, "config.lite.json")
        with open(cfg, "w") as fh:
            json.dump(data, fh, indent=1)
        print("lite profile: %dx%d, %d samples, JPEG frames, fast encode"
              % (data["width"], data["height"], data["samples"]))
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
    run([py, os.path.join(HERE, BUILDERS[args.style]), "--timeline", timeline,
         "--config", cfg, "--out", scene, "--frames-dir", frames])

    step("4/6 render")
    blender = shutil.which("blender")
    if args.no_blender:
        if args.style not in ("typography", "dreamscape"):
            sys.exit("make_reel: --no-blender supports --style typography and dreamscape")
        run([py, os.path.join(HERE, "fake3d_preview.py"), "--timeline", timeline,
             "--config", cfg, "--out", frames])
    elif blender:
        run([blender, "-b", "--factory-startup", "-noaudio", "-P", scene])
    else:
        sys.exit("make_reel: blender not found on PATH.\n"
                 "  Install Blender 4.x, or re-run with --no-blender for the 2D preview.")

    if args.style == "mcgameplay":
        step("4b/6 hud + pixel lyrics")
        run([py, os.path.join(HERE, "overlay_hud.py"), "--frames", frames,
             "--timeline", timeline, "--config", cfg])

    step("5/6 compose")
    cmd = [py, os.path.join(HERE, "compose.py"), "--frames", frames,
           "--audio", args.audio, "--out", args.out]
    if args.lite:
        cmd += ["--size", "%dx%d" % (width, height), "--preset", "veryfast", "--crf", "22",
                "--grain", "0", "--threads", "2"]
    if args.cover is not None:
        cmd += ["--cover", str(args.cover), "--cover-out", os.path.join(wd, "cover.png")]
    run(cmd)

    step("6/6 check")
    run([py, os.path.join(HERE, "check_reel.py"), args.out,
         "--width", str(width), "--height", str(height)])

    print("\nreel ready: %s" % os.path.abspath(args.out))


if __name__ == "__main__":
    main()
