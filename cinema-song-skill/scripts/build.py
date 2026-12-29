#!/usr/bin/env python3
"""
build.py — One command to go from {video, audio, lyrics} to a music video.

Pipeline:
  1. align   lyrics (.txt/.lrc/.json) -> timed segments
  2. place   lyrics into the scene (rotating recipes)
  3. grade   letterbox + color + vignette + grain (+ beat-synced cuts)
  4. mux     the song audio back in and write the output

It is a thin orchestrator over align_lyrics.py / place_lyrics.py /
cinematic_edit.py so the agent (or you) can run the whole thing in one shot.

Example
-------
    python build.py --video footage.mp4 --audio song.mp3 \
        --lyrics lyrics.txt --style ../config/default_style.json \
        --beat-sync --out music_video.mp4
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import align_lyrics
import place_lyrics
import cinematic_edit
from moviepy.editor import AudioFileClip, VideoFileClip


def build(video, audio, lyrics, style_path, out, beat_sync, font=None):
    with open(style_path, encoding="utf-8") as f:
        style_cfg = json.load(f)

    # --- Stage 1: align -----------------------------------------------------
    ext = os.path.splitext(lyrics)[1].lower()
    if ext == ".json":
        segments = align_lyrics.load_lyrics(lyrics)
    elif ext == ".lrc":
        segments = align_lyrics.load_lyrics(lyrics)
    else:
        lines, dur = align_lyrics.load_lyrics(lyrics, audio)
        beats = align_lyrics.detect_beats(audio) if (beat_sync and audio) else None
        segments = align_lyrics.spread_lines_evenly(lines, dur, beats)
    print(f"[build] {len(segments)} lyric segments")

    # Work in a temp dir for the intermediate staged clip.
    tmp = tempfile.mkdtemp(prefix="cinema_")
    staged = os.path.join(tmp, "staged.mp4")

    with VideoFileClip(video) as vid:
        # Cap to the shorter of video / audio so the song always fits.
        target = min(vid.duration, align_lyrics.audio_duration(audio) if audio else vid.duration)
        base = vid.subclip(0, target)
        placed = place_lyrics.render_lyrics(base, segments, style_cfg, font)
        placed.write_videofile(staged, audio=False, preset="medium")

    # --- Stage 3+4: grade + mux --------------------------------------------
    with VideoFileClip(staged) as vid:
        clip = vid
        if beat_sync and audio:
            beats = cinematic_edit.detect_beats(audio)
            clip = cinematic_edit.beat_shots(clip, beats)
        clip = cinematic_edit.apply_cinematic(clip, style_cfg)
        if audio:
            with AudioFileClip(audio) as aud:
                clip = clip.set_audio(aud.subclip(0, clip.duration))
        clip.write_videofile(out, preset="medium")

    print(f"[build] done -> {out}")


def main():
    ap = argparse.ArgumentParser(description="Build a cinematic lyric video.")
    ap.add_argument("--video", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--lyrics", required=True)
    ap.add_argument("--style", required=True)
    ap.add_argument("--font", help="optional .ttf/.otf path")
    ap.add_argument("--beat-sync", action="store_true", help="cut on detected beats")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    build(args.video, args.audio, args.lyrics, args.style, args.out,
          args.beat_sync, args.font)


if __name__ == "__main__":
    main()
