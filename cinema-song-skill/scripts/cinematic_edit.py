#!/usr/bin/env python3
"""
cinematic_edit.py — The "film" layer.

Pure compositing + pixel effects on MoviePy clips. No ML, no magic — just the
classic toolkit that makes phone footage read as cinema:

  * letterbox()      — 2.39:1-ish bars
  * color_grade()    — contrast / saturation / temperature / lift / gamma
  * vignette()       — darken edges, pull the eye to center
  * film_grain()     — organic per-frame noise
  * ken_burns()      — slow push-in / pan on a static shot
  * beat_shots()     — cut a clip on musical beats with micro crossfades
  * apply_cinematic()-> runs the whole grade from a style dict

Everything is a clip -> clip transform, so you can compose them freely.

Dependencies: numpy, moviepy. (librosa only for beat detection.)
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from moviepy.editor import (
    AudioFileClip,
    ColorClip,
    CompositeVideoClip,
    VideoFileClip,
    concatenate_videoclips,
    vfx,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# --------------------------------------------------------------------------- #
# Pixel effects (frame transforms)
# --------------------------------------------------------------------------- #
def color_grade(clip, contrast=1.08, saturation=1.12, temperature=0.0, lift=0.0, gamma=1.0):
    """Grade each frame: punch contrast, tune saturation/warmth, lift blacks."""

    def fl(im):
        im = im.astype("float32") / 255.0
        im = (im - 0.5) * contrast + 0.5                       # contrast about mid-grey
        im[..., 0] = np.clip(im[..., 0] + temperature * 0.06, 0, 1)   # R warmer
        im[..., 2] = np.clip(im[..., 2] - temperature * 0.06, 0, 1)   # B cooler
        lum = 0.299 * im[..., 0] + 0.587 * im[..., 1] + 0.114 * im[..., 2]
        for c in range(3):                                     # saturation about luma
            im[..., c] = lum + (im[..., c] - lum) * saturation
        if gamma != 1.0:
            im = np.power(np.clip(im, 0, 1), 1.0 / gamma)
        im = im + lift
        return (np.clip(im, 0, 1) * 255).astype("uint8")

    return clip.fl_image(fl)


def vignette(clip, strength=0.55, radius=0.72):
    """Radial darkening; `radius` is where the falloff begins (0..1)."""
    w, h = clip.size
    Y, X = np.ogrid[:h, :w]
    cx, cy = w / 2.0, h / 2.0
    dist = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) / np.sqrt(cx**2 + cy**2)
    r = min(radius, 0.99)
    mask = np.clip(1 - strength * np.maximum(0.0, (dist - r) / (1 - r)), 0, 1)
    mask = mask[..., None]

    def fl(im):
        return (im.astype("float32") * mask).astype("uint8")

    return clip.fl_image(fl)


def film_grain(clip, amount=0.05, seed=42):
    """Add subtle, deterministic per-frame Gaussian noise."""
    rng = np.random.default_rng(seed)

    def fl(gf, t):
        f = gf(t).astype("float32")
        n = rng.normal(0, amount * 255, f.shape).astype("float32")
        return np.clip(f + n, 0, 255).astype("uint8")

    return clip.fl(fl)


def letterbox(clip, bar_ratio=0.11, color=(0, 0, 0)):
    """Black bars top & bottom for an instant widescreen signal."""
    h = clip.h
    bar = int(h * bar_ratio)
    bars = ColorClip((clip.w, bar), color=color).set_duration(clip.duration)
    return CompositeVideoClip(
        [clip, bars.set_position(("center", 0)), bars.set_position(("center", clip.h - bar))]
    )


def ken_burns(clip, zoom=1.18, pan_x=0.0, pan_y=0.0):
    """Slow push-in + pan. `pan_*` are -1..1 fractions of the travel room."""
    w, h = clip.size
    cw, ch = int(w / zoom), int(h / zoom)
    cx0, cy0 = w * 0.5, h * 0.5

    def x1(t):
        p = (t / clip.duration) if clip.duration else 0.0
        cx = cx0 + pan_x * (p - 0.5) * (w - cw)
        return int(max(0, min(w - cw, cx - cw / 2)))

    def y1(t):
        p = (t / clip.duration) if clip.duration else 0.0
        cy = cy0 + pan_y * (p - 0.5) * (h - ch)
        return int(max(0, min(h - ch, cy - ch / 2)))

    return clip.crop(x1=x1, y1=y1, width=cw, height=ch).resize((w, h))


# --------------------------------------------------------------------------- #
# Beat-aware editing
# --------------------------------------------------------------------------- #
def detect_beats(path: str):
    try:
        import librosa
    except Exception as exc:  # pragma: no cover
        print(f"[cine] librosa unavailable ({exc}); no beat cuts")
        return None
    try:
        y, sr = librosa.load(path, sr=22050, mono=True)
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="frames")
        times = librosa.frames_to_time(beats, sr=sr)
        print(f"[cine] tempo ~{float(tempo):.1f} BPM, {len(times)} beats")
        return [float(t) for t in times]
    except Exception as exc:  # pragma: no cover
        print(f"[cine] beat detection failed ({exc})")
        return None


def beat_shots(clip, beats, zoom=1.12, crossfade=0.08):
    """Cut `clip` on `beats` and alternate gentle Ken Burns moves."""
    if not beats or len(beats) < 2:
        return clip
    beats = [b for b in beats if b < clip.duration]
    shots = []
    for i in range(len(beats) - 1):
        a, b = beats[i], beats[i + 1]
        shot = clip.subclip(a, b)
        pan = 0.18 * ((i % 4) - 1.5)  # -0.27 .. +0.27, alternating
        shot = ken_burns(shot, zoom=zoom, pan_x=pan)
        shots.append(shot.crossfadein(crossfade) if i > 0 else shot)
    if not shots:
        return clip
    return concatenate_videoclips(shots, method="compose")


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #
def apply_cinematic(clip, cfg: dict):
    if cfg.get("letterbox", 0):
        clip = letterbox(clip, cfg["letterbox"])
    if cfg.get("color_grade"):
        clip = color_grade(clip, **cfg["color_grade"])
    if cfg.get("vignette"):
        clip = vignette(clip, **cfg["vignette"])
    if cfg.get("film_grain"):
        clip = film_grain(clip, **cfg["film_grain"])
    return clip


def main():
    ap = argparse.ArgumentParser(description="Apply cinematic grade + cuts.")
    ap.add_argument("--video", required=True)
    ap.add_argument("--audio", help="used only for beat detection / mux")
    ap.add_argument("--style", required=True)
    ap.add_argument("--beat-sync", action="store_true")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.style, encoding="utf-8") as f:
        cfg = json.load(f)

    with VideoFileClip(args.video) as vid:
        clip = vid
        if args.beat_sync and args.audio:
            beats = detect_beats(args.audio)
            clip = beat_shots(clip, beats)
        clip = apply_cinematic(clip, cfg)
        if args.audio:
            with AudioFileClip(args.audio) as aud:
                clip = clip.set_audio(aud.subclip(0, clip.duration))
        clip.write_videofile(args.out, preset="medium")

    print(f"[cine] wrote graded clip -> {args.out}")


if __name__ == "__main__":
    main()
