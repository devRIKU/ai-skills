#!/usr/bin/env python3
"""
analyze_audio.py — find the beat grid and the strong onsets of a song.

Pure numpy, no librosa: spectral-flux onset envelope, then a comb search over
60-180 BPM to pick the tempo and the phase of the grid.

    python analyze_audio.py song.mp3 --out beats.json --csv beats.csv

Any format ffmpeg can decode works; a 16-bit mono .wav is read with the stdlib.
Output JSON:
    {"duration": 6.0, "bpm": 120.0,
     "beats":  [0.02, 0.52, 1.02, ...],           # grid, seconds
     "onsets": [{"t": 0.5, "strength": 0.83}, ...]}
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import wave

import numpy as np

SR = 22050          # analysis sample rate
N_FFT = 1024        # ~46 ms window
HOP = 256           # ~11.6 ms hop
MIN_BPM, MAX_BPM = 60.0, 180.0


# --------------------------------------------------------------------------- io
def load_mono(path: str, sr: int = SR) -> np.ndarray:
    """Decode any audio file to a mono float32 array at `sr`."""
    try:
        with wave.open(path, "rb") as w:
            ok = (w.getframerate() == sr and w.getnchannels() == 1
                  and w.getsampwidth() == 2)
            if ok:
                raw = w.readframes(w.getnframes())
                return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    except (wave.Error, EOFError):
        pass

    cmd = ["ffmpeg", "-v", "error", "-i", path,
           "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        sys.exit("analyze_audio: could not decode %s\n%s" % (path, proc.stderr.decode()[:400]))
    return np.frombuffer(proc.stdout, dtype="<i2").astype(np.float32) / 32768.0


# ------------------------------------------------------------------ onset curve
def onset_envelope(y: np.ndarray) -> np.ndarray:
    """Spectral-flux onset strength, one value per HOP, normalised to 0..1."""
    if len(y) < N_FFT:
        y = np.pad(y, (0, N_FFT - len(y)))
    frames = np.lib.stride_tricks.sliding_window_view(y, N_FFT)[::HOP]
    frames = frames * np.hanning(N_FFT)[None, :]
    mag = np.abs(np.fft.rfft(frames, axis=1))
    mag = np.log1p(20.0 * mag)                      # compress, so quiet hi-hats count
    flux = np.maximum(0.0, np.diff(mag, axis=0)).sum(axis=1)
    flux = np.concatenate([[0.0], flux])
    flux -= flux.min()
    peak = flux.max() or 1.0
    return flux / peak


def _grid_score(env: np.ndarray, hop_s: float, bpm: float, phase: float,
                duration: float) -> float:
    """Mean onset energy sitting on a grid of `bpm` starting at `phase`."""
    period = 60.0 / bpm
    t = np.arange(phase, duration, period)
    idx = np.round(t / hop_s).astype(int)
    idx = idx[(idx >= 0) & (idx < len(env))]
    if len(idx) < 2:
        return 0.0
    return float(env[idx].sum() / np.sqrt(len(idx)))


def find_grid(env: np.ndarray, hop_s: float, duration: float):
    """Comb search: tempo (0.1 BPM steps) x phase (8 steps per beat)."""
    best = (-1.0, 120.0, 0.0)
    bpm = MIN_BPM
    while bpm <= MAX_BPM + 1e-6:
        period = 60.0 / bpm
        for k in range(8):
            phase = k * period / 8.0
            score = _grid_score(env, hop_s, bpm, phase, duration)
            if score > best[0]:
                best = (score, bpm, phase)
        bpm = round(bpm + 0.1, 1)

    _, bpm, phase = best
    # refine the phase on a finer ladder around the winner
    period = 60.0 / bpm
    for k in range(-8, 9):
        p = phase + k * period / 64.0
        if p < 0:
            continue
        score = _grid_score(env, hop_s, bpm, p, duration)
        if score > best[0]:
            best = (score, bpm, p)
    return best[1], best[2]


def find_onsets(env: np.ndarray, hop_s: float,
                thresh: float = 0.25, min_gap: float = 0.07):
    peaks = []
    for i in range(1, len(env) - 1):
        if env[i] >= env[i - 1] and env[i] > env[i + 1] and env[i] >= thresh:
            t = i * hop_s
            if peaks and t - peaks[-1][0] < min_gap:
                if env[i] > peaks[-1][1]:
                    peaks[-1] = (t, float(env[i]))
                continue
            peaks.append((t, float(env[i])))
    return peaks


# ------------------------------------------------------------------------ main
def analyze(path: str, sensitivity: float = 0.25) -> dict:
    y = load_mono(path)
    duration = len(y) / SR
    env = onset_envelope(y)
    hop_s = HOP / SR

    bpm, phase = find_grid(env, hop_s, duration)
    period = 60.0 / bpm
    beats = [round(float(t), 3) for t in np.arange(phase, duration, period)]

    onsets = find_onsets(env, hop_s, thresh=sensitivity)
    return {
        "duration": round(float(duration), 3),
        "bpm": round(float(bpm), 1),
        "beats": beats,
        "onsets": [{"t": round(t, 3), "strength": round(s, 3)} for t, s in onsets],
    }


def write_csv(result: dict, path: str) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["type", "index", "time_s", "strength"])
        for i, t in enumerate(result["beats"]):
            w.writerow(["beat", i, t, ""])
        for i, o in enumerate(result["onsets"]):
            w.writerow(["onset", i, o["t"], o["strength"]])


def main() -> None:
    ap = argparse.ArgumentParser(description="Beat + onset analysis for a reel soundtrack")
    ap.add_argument("audio", help="song file (mp3, wav, m4a, ...)")
    ap.add_argument("--out", default="beats.json")
    ap.add_argument("--csv", default="", help="also write the grid as CSV")
    ap.add_argument("--sensitivity", type=float, default=0.25,
                    help="onset threshold 0..1 (lower = more onsets)")
    args = ap.parse_args()

    res = analyze(args.audio, args.sensitivity)
    with open(args.out, "w") as fh:
        json.dump(res, fh, indent=1)
    if args.csv:
        write_csv(res, args.csv)

    print("duration %.2fs | bpm %.1f | %d beats | %d onsets -> %s"
          % (res["duration"], res["bpm"], len(res["beats"]), len(res["onsets"]), args.out))


if __name__ == "__main__":
    main()
