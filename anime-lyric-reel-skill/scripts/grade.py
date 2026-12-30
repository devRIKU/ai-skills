#!/usr/bin/env python3
"""
grade.py — the last mile: film look, letterbox, subtitles, and the song.

One ffmpeg pass turns the silent timeline into a deliverable:

    eq → colour balance → bloom → grain → vignette → letterbox → subtitles
    then: loudness-normalised audio, fade in/out, faststart mp4

    python grade.py --plan build/plan.json --video build/timeline.mp4 \
        --audio song.mp3 --out reel.mp4
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common
import overlay


def build_filter(plan_obj: dict, w: int, h: int, scale_from: tuple[int, int] | None,
                 ass_path: str | None, bars: bool = True) -> str:
    grade = plan_obj.get("grade", {})
    fmt = plan_obj.get("format", {})
    contrast = float(grade.get("contrast", 1.06))
    saturation = float(grade.get("saturation", 1.05))
    warmth = float(grade.get("warmth", 0.06))
    lift = float(grade.get("lift", 0.012))
    noise = int(grade.get("noise", 6))
    bloom = float(grade.get("bloom_opacity", 0.22))
    vig = float(grade.get("vignette", 0.3))

    steps: list[str] = []
    if scale_from and scale_from != (w, h):
        steps.append(f"scale={w}:{h}:flags=lanczos")

    steps.append(f"eq=contrast={contrast}:saturation={saturation}:brightness={lift}")
    steps.append(f"colorbalance=rs={warmth:.3f}:bs={-warmth * 0.8:.3f}:"
                 f"rm={warmth * 0.6:.3f}:bm={-warmth * 0.5:.3f}")

    if bloom > 0:
        # Split, blur one copy, screen it back — a cheap, convincing halation.
        steps.append(f"split=2[sharp][soft];"
                     f"[soft]gblur=sigma={max(6, w // 60)}:steps=2,eq=brightness=0.05:saturation=1.15[glow];"
                     f"[sharp][glow]blend=all_mode=screen:all_opacity={bloom:.2f}")

    if noise > 0:
        steps.append(f"noise=alls={noise}:allf=t+u")
    if vig > 0:
        # ffmpeg's vignette: smaller angle = stronger falloff.
        steps.append(f"vignette=angle=PI/{common.lerp(6.2, 3.6, common.clamp(vig, 0, 1)):.2f}")
    if bars:
        bar = int(h * float(fmt.get("letterbox", 0.055)))
        if bar > 0:
            steps.append(f"drawbox=x=0:y=0:w=iw:h={bar}:color=black:t=fill")
            steps.append(f"drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:color=black:t=fill")
    if ass_path:
        steps.append(overlay.subtitle_filter(ass_path))
    steps.append("format=yuv420p")
    return ",".join(steps)


def render(plan_obj: dict, video: str, out: str, audio: str | None = None,
           ass_path: str | None = None, bars: bool = True, crf: int | None = None,
           preset: str | None = None, dry_run: bool = False,
           quiet: bool = True) -> str:
    fmt = plan_obj.get("format", {})
    w = int(fmt.get("width", 1080))
    h = int(fmt.get("height", 1920))
    fps = int(fmt.get("fps", 30))
    render_cfg = plan_obj.get("render", {})
    crf = crf if crf is not None else int(render_cfg.get("crf", 20))
    preset = preset or render_cfg.get("preset", "medium")

    src_size = common.probe_size(video)
    vf = build_filter(plan_obj, w, h, src_size, ass_path, bars=bars)

    duration = float(plan_obj.get("duration", 0)) or common.probe_duration(video)
    audio_cfg = plan_obj.get("audio", {})
    fade_in = float(audio_cfg.get("fade_in", 0.25))
    fade_out = float(audio_cfg.get("fade_out", 1.2))
    lufs = float(audio_cfg.get("loudness_lufs", -14))
    tp = float(audio_cfg.get("true_peak", -1.5))

    args: list[str] = ["-i", video]
    if audio:
        args += ["-i", audio]

    args += ["-vf", vf]

    if audio:
        af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11,"
              f"afade=t=in:st=0:d={fade_in},"
              f"afade=t=out:st={max(0.0, duration - fade_out):.2f}:d={fade_out}")
        args += ["-af", af, "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
    else:
        args += ["-an"]

    args += [
        "-r", str(fps),
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-t", f"{duration + float(audio_cfg.get('tail_seconds', 0.0)):.3f}",
        out,
    ]

    if dry_run:
        print("  $ " + " ".join([common.ffmpeg_bin(), "-hide_banner", "-y", *args]))
        return out

    common.ensure_dir(os.path.dirname(out) or ".")
    common.ffmpeg(args, quiet=quiet)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Grade, title and mux a reel timeline.")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--video", required=True, help="silent timeline from animate.py")
    ap.add_argument("--audio", help="the song")
    ap.add_argument("--out", required=True)
    ap.add_argument("--subs", help=".ass file (default: build one from the plan)")
    ap.add_argument("--no-subs", action="store_true")
    ap.add_argument("--no-bars", action="store_true")
    ap.add_argument("--crf", type=int)
    ap.add_argument("--preset")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    plan_obj = common.load_json(args.plan)
    ass_path = None
    if not args.no_subs:
        if args.subs and os.path.exists(args.subs):
            ass_path = args.subs
        else:
            if not common.ffmpeg_has_filter("subtitles"):
                common.info("grade", "this ffmpeg has no libass — writing lyrics.ass instead")
                overlay.build_ass(plan_obj, os.path.join(os.path.dirname(args.out) or ".", "lyrics.ass"))
            else:
                ass_path = overlay.build_ass(plan_obj, os.path.join(os.path.dirname(args.out) or ".", "lyrics.ass"))

    render(plan_obj, args.video, args.out, audio=args.audio, ass_path=ass_path,
           bars=not args.no_bars, crf=args.crf, preset=args.preset, dry_run=args.dry_run)
    if not args.dry_run:
        size_mb = os.path.getsize(args.out) / 1e6
        common.info("grade", f"{args.out}  ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
