#!/usr/bin/env python3
"""
render.py — one command to go from {song, lyrics} to a finished reel.

    # 1. rehearse the whole edit in seconds, before any image model runs
    python render.py --lyrics demo.txt --duration 30 --mock --out mock_reel.mp4

    # 2. plan for real, generate the frames, then render
    python render.py --lyrics song.lrc --audio song.mp3 --build build \
        --out reel.mp4 [--mock-frames] [--preview 8]

Stages (each one is also a standalone script):

    plan    reel_plan.py   lyrics + beats + style  -> plan.json + prompts.jsonl
    frames  mock_frames.py placeholder cards, or the real images you generated
    animate animate.py     Ken Burns moves + beat-accurate assembly
    grade   grade.py       film look, letterbox, subtitles, loudness, mux

`--mock` is the fast path: it synthesises a click track if no song is given,
draws placeholder frames, renders at half resolution and labels the output as a
rehearsal. Use it to lock timing and cut rhythm before spending image credits.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import animate
import beatgrid
import check as check_mod
import common
import grade as grade_mod
import lyrics as lyric_lib
import mock_audio
import mock_frames
import overlay
import reel_plan
import storyboard


def _stage(name: str, t0: float) -> float:
    common.info("render", f"{name} done in {time.time() - t0:.1f}s")
    return time.time()


def main() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Build an anime lyric reel end to end.")
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--audio", help="the song (required unless --mock)")
    ap.add_argument("--duration", type=float, help="song length when there is no audio")
    ap.add_argument("--out", required=True)
    ap.add_argument("--build", default="reel_build", help="working directory for plan/frames/clips")
    ap.add_argument("--style", default=os.path.join(here, "..", "config", "style.default.json"))
    ap.add_argument("--cast", default=os.path.join(here, "..", "config", "cast.default.json"))
    ap.add_argument("--direction", help="per-shot overrides JSON (see build/direction.todo.json)")
    ap.add_argument("--mock", action="store_true",
                    help="fast rehearsal: placeholder frames + click track + half res")
    ap.add_argument("--mock-frames", action="store_true",
                    help="draw placeholder frames only for shots that are still missing")
    ap.add_argument("--scale", type=float, help="resolution scale (default 1.0, mock 0.5)")
    ap.add_argument("--preview", type=float, help="render only the first N seconds")
    ap.add_argument("--soft", action="store_true", help="crossfades instead of hard cuts")
    ap.add_argument("--bpm", type=float, help="force tempo")
    ap.add_argument("--beat-offset", type=float, default=0.0)
    ap.add_argument("--max-words", type=int, default=5, help="max words per shot")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--width", type=int, help="override frame width (default 1080)")
    ap.add_argument("--height", type=int, help="override frame height (default 1920)")
    ap.add_argument("--skip-plan", action="store_true", help="reuse build/plan.json")
    ap.add_argument("--no-subs", action="store_true")
    ap.add_argument("--no-bars", action="store_true")
    ap.add_argument("--crf", type=int)
    ap.add_argument("--dry-run", action="store_true", help="print the final ffmpeg command only")
    args = ap.parse_args()

    t_start = time.time()
    build = os.path.abspath(args.build)
    frames_dir = os.path.join(build, "frames")
    common.ensure_dir(build)
    common.ensure_dir(frames_dir)

    # ------------------------------------------------------------------ audio
    audio = os.path.abspath(args.audio) if args.audio else None
    if audio and not os.path.exists(audio):
        common.die(f"audio not found: {audio}")

    duration = args.duration
    if audio:
        duration = common.probe_duration(audio)
    mock_audio_path = None
    if not audio:
        if not args.mock:
            common.die("no --audio given. Supply the song (this skill does not generate music).\n"
                       "  For a timing rehearsal only, add --mock to use a click track.")
        duration = duration or 30.0
        mock_audio_path = os.path.join(build, "mock_song.wav")
        grid_tmp = beatgrid.analyse(None, bpm=args.bpm or 92.0, duration=duration)
        if not os.path.exists(mock_audio_path):
            mock_audio.build(grid_tmp["bpm"], duration, mock_audio_path)
        audio = mock_audio_path
    if not duration:
        common.die("could not determine song length; pass --duration")

    scale = args.scale if args.scale is not None else (0.5 if args.mock else 1.0)
    crf = args.crf if args.crf is not None else (
        None if not args.mock else 28)
    preset = "veryfast" if args.mock else None

    common.rule("anime lyric reel")
    common.info("render", f"{'MOCK REHEARSAL' if args.mock else 'FINAL'} · {duration:.1f}s · "
                          f"build={build} · scale={scale}")

    # ------------------------------------------------------------------- plan
    plan_path = os.path.join(build, "plan.json")
    t0 = time.time()
    if args.skip_plan and os.path.exists(plan_path):
        plan_obj = common.load_json(plan_path)
        common.info("plan", f"reusing {plan_path} ({len(plan_obj['shots'])} shots)")
    else:
        style = common.load_json(args.style)
        cast_cfg = common.load_json(args.cast)
        grid = beatgrid.analyse(audio, bpm=args.bpm, duration=duration, beat_offset=args.beat_offset)
        common.save_json(os.path.join(build, "beats.json"), grid)
        segments, _ = lyric_lib.load(args.lyrics, duration)
        if not segments:
            common.die(f"no lyrics found in {args.lyrics}")
        cues = lyric_lib.to_cues(segments, duration, max_words=args.max_words)
        direction = common.load_json(args.direction) if args.direction else None
        plan_obj = reel_plan.plan(cues, duration, grid, style, cast_cfg, seed=args.seed,
                                  direction=direction)
        plan_obj["audio_path"] = audio
        reel_plan.write_outputs(plan_obj, build)
        common.info("plan", f"{len(segments)} lines -> {len(plan_obj['shots'])} shots · "
                            f"{grid['bpm']:.0f} bpm")
    if args.width:
        plan_obj["format"]["width"] = args.width
    if args.height:
        plan_obj["format"]["height"] = args.height
    t0 = _stage("plan", t0)

    # ----------------------------------------------------------------- frames
    shots = plan_obj["shots"]
    missing = [s for s in shots
               if not os.path.exists(os.path.join(frames_dir, os.path.basename(s["image"])))]

    if args.mock:
        if missing:
            written = mock_frames.render_plan(plan_obj, frames_dir, scale=scale, force=False)
            common.info("frames", f"{len(written)} placeholder frame(s)")
        else:
            common.info("frames", "frames already present, keeping them")
    elif missing:
        if args.mock_frames:
            mock_frames.render_plan(plan_obj, frames_dir, scale=0.5,
                                    only=None, force=False)
            missing = [s for s in shots
                       if not os.path.exists(os.path.join(frames_dir, os.path.basename(s["image"])))]
            common.info("frames", f"filled {len(shots) - len(missing)} shot(s) with placeholders")
        if missing:
            print()
            common.info("frames", f"{len(missing)} frame(s) still missing. Generate them with your "
                                  f"image tool, one call per line of prompts.jsonl:")
            for shot in missing[:8]:
                print(f"      {shot['id']} -> {os.path.join(frames_dir, os.path.basename(shot['image']))}")
            print(f"      prompts: {os.path.join(build, 'prompts.jsonl')}")
            print(f"      preview the plan first: {os.path.join(build, 'prompts.md')}")
            common.info("frames", "or rehearse timing now with --mock")
            raise SystemExit(2)

    # storyboard is cheap and makes review easy
    try:
        sheet, total, gone = storyboard.build(plan_obj, frames_dir,
                                              os.path.join(build, "storyboard.png"))
        common.info("frames", f"storyboard: {sheet}" + (f" ({gone} missing)" if gone else ""))
    except Exception as exc:
        common.info("frames", f"storyboard skipped ({exc})")

    problems = check_mod.run_checks(plan_obj, frames_dir, audio,
                                    min_width=540 if args.mock else 720)
    blocking = [m for lvl, m in problems if lvl == check_mod.FAIL]
    if blocking:
        for msg in blocking:
            print(f"  ✗ {msg}")
        common.die("frames/plan failed checks — fix the above and re-run")
    for msg in problems:
        if msg[0] != check_mod.OK:
            print(f"  ! {msg[1]}")
    t0 = _stage("frames", t0)

    # ---------------------------------------------------------------- animate
    timeline = os.path.join(build, "timeline.mp4")
    window_end = args.preview if args.preview else None
    animate.animate_plan(plan_obj, frames_dir, timeline, scale=scale, soft=args.soft,
                         end=window_end, workdir=os.path.join(build, "clips"))
    t0 = _stage("animate", t0)

    # ------------------------------------------------------------------ grade
    render_plan = plan_obj
    if args.preview:
        render_plan = dict(plan_obj)
        render_plan["duration"] = min(float(plan_obj["duration"]), args.preview)

    ass_path = None
    if not args.no_subs:
        ass_path = overlay.build_ass(render_plan, os.path.join(build, "lyrics.ass"))
        overlay.build_srt(render_plan, os.path.join(build, "lyrics.srt"))
        if not common.ffmpeg_has_filter("subtitles"):
            common.info("grade", "ffmpeg lacks libass; keeping lyrics.ass as a sidecar")
            ass_path = None

    grade_mod.render(render_plan, timeline, args.out, audio=audio, ass_path=ass_path,
                     bars=not args.no_bars, crf=crf, preset=preset, dry_run=args.dry_run)
    if not args.dry_run:
        size = os.path.getsize(args.out) / 1e6
        _stage("grade", t0)
        common.rule("done")
        common.info("render", f"{args.out} · {size:.1f} MB · {time.time() - t_start:.1f}s total")
        if args.mock or mock_audio_path:
            print("\n  This was a MOCK run: placeholder frames and a click track.")
            print("  Replace them with generated frames + the real song, then re-run without --mock.\n")
    else:
        common.info("render", "dry run: nothing encoded")


if __name__ == "__main__":
    main()
