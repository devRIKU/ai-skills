#!/usr/bin/env python3
"""
mock_audio.py — a throwaway click track so you can rehearse the edit without the
real song (or before the user has sent it).

It writes a stereo wav with:
  • a soft pad chord (so cuts have something to sit against),
  • a kick-ish click on every beat,
  • a brighter click on every downbeat (bar start).

NEVER ship this as the soundtrack — it is scaffolding. `render.py --mock` uses it
automatically only when no `--audio` was supplied, and always labels the output
as a mock.

    python mock_audio.py --bpm 92 --seconds 30 --out build/mock_song.wav
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common

SAMPLE_RATE = 44100


def _click(i: int, accent: bool, sr: int = SAMPLE_RATE) -> float:
    """Short exponentially decaying sine 'tick'. 118 Hz body, 2.1 kHz accent."""
    t = i / sr
    freq = 2200.0 if accent else 118.0
    decay = math.exp(-t * (90.0 if accent else 30.0))
    return math.sin(2 * math.pi * freq * t) * decay * (0.5 if accent else 0.7)


def build(bpm: float, seconds: float, out: str, pad: bool = True) -> str:
    try:
        import numpy as np
    except Exception:
        common.die("mock_audio.py needs numpy (pip install numpy)")

    sr = SAMPLE_RATE
    n = int(seconds * sr)
    buf = np.zeros(n, dtype=np.float32)

    # --- soft pad: A minor-ish drone with two detuned voices --------------
    if pad:
        t = np.arange(n, dtype=np.float32) / sr
        for freq, gain in ((110.0, 0.055), (164.8, 0.04), (220.0, 0.03), (329.6, 0.016)):
            buf += (gain * np.sin(2 * np.pi * freq * t + 0.4 * np.sin(t * 0.7))).astype(np.float32)
        # slow swell so the mock has some dynamic shape
        buf *= (0.75 + 0.25 * np.sin(2 * np.pi * t / max(8.0, seconds))).astype(np.float32)

    # --- clicks -----------------------------------------------------------
    period = 60.0 / bpm
    click_len = int(0.09 * sr)
    beat = 0
    while beat * period < seconds:
        start = int(beat * period * sr)
        accent = beat % 4 == 0
        for i in range(min(click_len, n - start)):
            buf[start + i] += _click(i, accent)
        beat += 1

    peak = float(np.max(np.abs(buf))) or 1.0
    buf = np.clip(buf / peak * 0.8, -1.0, 1.0)
    pcm = (buf * 32767).astype("<i2")
    stereo = np.stack([pcm, pcm], axis=1).reshape(-1)

    common.ensure_dir(os.path.dirname(out) or ".")
    with wave.open(out, "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(sr)
        fh.writeframes(stereo.tobytes())
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a click-track placeholder song.")
    ap.add_argument("--bpm", type=float, default=92.0)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--no-pad", action="store_true")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    build(args.bpm, args.seconds, args.out, pad=not args.no_pad)
    common.info("mock-audio", f"{args.seconds:.1f}s @ {args.bpm:.0f} bpm -> {args.out}")


if __name__ == "__main__":
    main()
