#!/usr/bin/env python3
"""
make_sample_audio.py — synthesise the royalty-free 120 BPM test track that
ships in assets/sample_audio.wav. Re-run it to make a longer/shorter bed:

    python make_sample_audio.py --duration 10 --bpm 96 --out ../assets/sample_audio.wav
"""
from __future__ import annotations

import argparse
import wave

import numpy as np

SR = 22050


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration", type=float, default=6.0)
    ap.add_argument("--bpm", type=float, default=120.0)
    ap.add_argument("--out", default="../assets/sample_audio.wav")
    args = ap.parse_args()

    n = int(SR * args.duration)
    y = np.zeros(n, dtype=np.float32)
    period = 60.0 / args.bpm

    def add(start_s: float, sig: np.ndarray) -> None:
        i = int(start_s * SR)
        j = min(n, i + len(sig))
        if i < n:
            y[i:j] += sig[: j - i]

    # a click on every beat, a kick on every 4th
    t = 0.25
    k = 0
    while t < args.duration:
        tt = np.arange(int(0.05 * SR)) / SR
        click = 0.5 * np.sin(2 * np.pi * 1300 * tt) * np.exp(-tt * 90)
        add(t, click.astype(np.float32))
        if k % 4 == 0:
            tk = np.arange(int(0.16 * SR)) / SR
            kick = 0.55 * np.sin(2 * np.pi * 80 * tk) * np.exp(-tk * 22)
            add(t, kick.astype(np.float32))
        t += period
        k += 1

    # a soft two-note pad so the spectral-flux detector sees a real mix
    tt = np.arange(n) / SR
    pad = (0.07 * np.sin(2 * np.pi * 220 * tt)
           + 0.05 * np.sin(2 * np.pi * 330 * tt)
           + 0.03 * np.sin(2 * np.pi * 440 * tt)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * tt))
    y += pad.astype(np.float32)

    y = y / max(1e-6, np.max(np.abs(y))) * 0.9
    pcm = (y * 32767).astype("<i2")

    with wave.open(args.out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("wrote %s (%.1fs, %.0f BPM)" % (args.out, args.duration, args.bpm))


if __name__ == "__main__":
    main()
