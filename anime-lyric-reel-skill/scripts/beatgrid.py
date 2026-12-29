#!/usr/bin/env python3
"""
beatgrid.py — turn a song into the grid the edit cuts on.

Output (`beats.json`):

    {
      "audio": "song.mp3",
      "duration": 214.6,
      "bpm": 92.0,
      "source": "librosa" | "envelope" | "manual" | "synthetic",
      "beats":   [0.0, 0.652, 1.304, ...],     # every beat
      "bars":    [0.0, 2.608, 5.216, ...],     # every 4th beat (assumed 4/4)
      "energy":  [0.12, 0.30, ...],            # per BAR, 0..1, normalised RMS
      "sections":[{"start":0.0,"end":26.1,"level":"calm"}, ...]
    }

`energy` and `sections` are what makes the reel *feel* like an edit: calm
stretches get slow pushes and macro details, loud stretches get short cuts,
sticker pops and snapped zooms.

Run standalone:
    python beatgrid.py --audio song.mp3 --out build/beats.json
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common

MIN_BPM = 55.0
MAX_BPM = 190.0


# ---------------------------------------------------------------------------
# analysis backends
# ---------------------------------------------------------------------------

def _librosa_analysis(audio: str, beat_offset: float) -> dict | None:
    try:
        import librosa  # type: ignore
        import numpy as np
    except Exception:
        return None

    y, sr = librosa.load(audio, sr=22050, mono=True)
    duration = len(y) / sr
    tempo, frames = librosa.beat.beat_track(y=y, sr=sr, units="time")
    tempo = float(tempo if np.isscalar(tempo) else tempo[0])
    beats = [float(b) for b in frames]
    if len(beats) < 8:
        return None

    # Energy per bar: RMS of the beat interval, normalised 0..1.
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]
    times = librosa.times_like(rms, sr=sr, hop_length=512)
    bars = beats[::4] or [beats[0]]
    energy = []
    for i, b in enumerate(bars):
        end = bars[i + 1] if i + 1 < len(bars) else duration
        mask = (times >= b) & (times < end)
        energy.append(float(rms[mask].mean()) if mask.any() else 0.0)

    return {"duration": duration, "bpm": tempo, "beats": _offset(beats, beat_offset),
            "energy": _normalise(energy), "source": "librosa"}


def _envelope_analysis(audio: str, beat_offset: float, bpm_hint: float | None) -> dict:
    """Dependency-free tempo + energy estimate from a decoded wav.

    Decodes to 16 kHz mono, builds a 10 ms RMS envelope, autocorrelates it for
    the tempo, then places beats by phase-locking to the strongest onset inside
    the first candidate period. Not a musicologist, but stable enough to cut on.
    """
    import numpy as np

    workdir = common.tempdir("grid_")
    wav = common.ensure_audio(audio, workdir)
    with wave.open(wav, "rb") as fh:
        sr = fh.getframerate()
        raw = fh.readframes(fh.getnframes())
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    duration = len(samples) / sr
    if duration < 2:
        raise ValueError("audio too short to analyse")

    hop = max(1, int(sr * 0.01))                       # 10 ms frames
    frames = len(samples) // hop
    x = samples[: frames * hop].reshape(frames, hop)
    env = np.sqrt((x ** 2).mean(axis=1))

    # Smooth, then take the positive derivative = onset strength.
    kernel = np.hanning(9)
    kernel /= kernel.sum()
    env_s = np.convolve(env, kernel, mode="same")
    onset = np.clip(np.diff(env_s, prepend=env_s[0]), 0, None)

    bpm = bpm_hint or _estimate_bpm(onset, fps=100.0)
    period = 60.0 / bpm

    # Phase: slide one period across the onset envelope, keep the offset whose
    # grid captures the most onset energy.
    best_phase, best_score = 0.0, -1.0
    for step in range(100):
        phase = step / 100.0 * period
        idx = np.arange(phase, duration, period) * 100
        idx = idx[idx < len(onset)].astype(int)
        score = float(onset[idx].sum())
        if score > best_score:
            best_phase, best_score = phase, score

    beats = [round(best_phase + i * period, 4) for i in range(int((duration - best_phase) / period) + 1)]
    beats = _offset(beats, beat_offset)
    beats = [b for b in beats if 0 <= b <= duration]

    # Energy per bar from the same envelope.
    per_bar = []
    for i in range(0, len(beats), 4):
        start = beats[i]
        end = beats[i + 4] if i + 4 < len(beats) else duration
        lo, hi = int(start * 100), min(len(env_s), int(end * 100))
        per_bar.append(float(env_s[lo:hi].mean()) if hi > lo else 0.0)

    return {"duration": duration, "bpm": bpm, "beats": beats,
            "energy": _normalise(per_bar), "source": "envelope"}


def _estimate_bpm(onset, fps: float = 100.0, bpm_hint: float | None = None) -> float:
    """Autocorrelation tempo estimate, folded into a musical range."""
    import numpy as np

    if bpm_hint:
        return float(bpm_hint)
    sig = onset - onset.mean()
    if not sig.any():
        return 90.0
    ac = np.correlate(sig, sig, mode="full")[len(sig) - 1:]
    ac /= ac[0] or 1.0

    lo = int(fps * 60.0 / MAX_BPM)
    hi = min(len(ac) - 1, int(fps * 60.0 / MIN_BPM))
    if hi <= lo:
        return 90.0
    lag = lo + int(np.argmax(ac[lo:hi]))
    bpm = 60.0 * fps / lag
    # Fold octaves into a comfortable edit range.
    while bpm < 70:
        bpm *= 2
    while bpm > 160:
        bpm /= 2
    return round(bpm, 2)


def _offset(beats: list[float], offset: float) -> list[float]:
    if not offset:
        return beats
    return [round(max(0.0, b + offset), 4) for b in beats]


def _normalise(values: list[float]) -> list[float]:
    if not values:
        return []
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return [0.5 for _ in values]
    return [round((v - lo) / (hi - lo), 4) for v in values]


# ---------------------------------------------------------------------------
# derived structure
# ---------------------------------------------------------------------------

def synthetic_grid(duration: float, bpm: float = 92.0) -> dict:
    """A grid with no audio at all — used by --mock and by lyric-only planning."""
    period = 60.0 / bpm
    beats = [round(i * period, 4) for i in range(int(duration / period) + 1)]
    per_bar = [round(0.45 + 0.35 * math.sin(i / 2.2), 4) for i in range(len(beats[::4]))]
    return {"duration": duration, "bpm": bpm, "beats": beats, "energy": per_bar,
            "source": "synthetic"}


def add_structure(grid: dict) -> dict:
    """Add bars + calm/lift/peak sections derived from the energy curve."""
    beats = grid["beats"]
    duration = grid["duration"]
    grid["bars"] = beats[::4]
    sections = []
    for i, e in enumerate(grid.get("energy", [])):
        start = beats[i * 4] if i * 4 < len(beats) else duration
        end = beats[(i + 1) * 4] if (i + 1) * 4 < len(beats) else duration
        level = "peak" if e > 0.72 else "lift" if e > 0.42 else "calm"
        if sections and sections[-1]["level"] == level:
            sections[-1]["end"] = round(min(end, duration), 3)
        else:
            sections.append({"start": round(start, 3), "end": round(min(end, duration), 3), "level": level})
    grid["sections"] = sections
    return grid


def analyse(audio: str | None, bpm: float | None = None, duration: float | None = None,
            beat_offset: float = 0.0) -> dict:
    """Best-effort beat grid for `audio`, or a synthetic grid if there is no audio."""
    if not audio:
        if duration is None:
            common.die("analyse() needs either an audio file or a duration")
        return add_structure(synthetic_grid(duration, bpm or 92.0))

    if not os.path.exists(audio):
        common.die(f"audio not found: {audio}")

    result = _librosa_analysis(audio, beat_offset)
    if result is None:
        try:
            result = _envelope_analysis(audio, beat_offset, bpm)
        except Exception as exc:                                  # pragma: no cover
            common.info("beatgrid", f"analysis failed ({exc}); using synthetic grid")
            dur = duration or common.probe_duration(audio)
            return add_structure(synthetic_grid(dur, bpm or 92.0))

    if bpm:  # a manual BPM wins over detection
        period = 60.0 / bpm
        dur = result["duration"]
        beats = [round(i * period, 4) for i in range(int(dur / period) + 1)]
        # Keep the detected phase where possible so cuts still land on transients.
        if result["beats"]:
            phase = result["beats"][0] % period
            beats = [round(max(0.0, b + phase), 4) for b in beats]
        result.update(bpm=float(bpm), beats=beats, source="manual")
        result["energy"] = _energy_per_bar(audio, beats, dur)
    if "energy" not in result:
        result["energy"] = []
    return add_structure(result)


def _energy_per_bar(audio: str, beats: list[float], duration: float) -> list[float]:
    """Energy per bar for the manual-BPM path: cheap RMS via the wav decode."""
    try:
        import numpy as np
        import wave as _wave

        workdir = common.tempdir("energy_")
        wav = common.ensure_audio(audio, workdir)
        with _wave.open(wav, "rb") as fh:
            sr = fh.getframerate()
            raw = fh.readframes(fh.getnframes())
        s = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        out = []
        for i in range(0, len(beats), 4):
            lo = int(beats[i] * sr)
            hi = int((beats[i + 4] if i + 4 < len(beats) else duration) * sr)
            hi = min(hi, len(s))
            out.append(float(np.sqrt((s[lo:hi] ** 2).mean())) if hi > lo else 0.0)
        return _normalise(out)
    except Exception:
        return []


def energy_at(grid: dict, t: float) -> float:
    """Energy (0..1) of the bar containing time `t`."""
    beats = grid.get("beats") or [0.0]
    energy = grid.get("energy") or [0.5]
    idx = 0
    for i in range(len(beats)):
        if beats[i] <= t:
            idx = i
        else:
            break
    bar = idx // 4
    return energy[min(bar, len(energy) - 1)] if energy else 0.5


def main() -> None:
    ap = argparse.ArgumentParser(description="Build a beat grid for a song.")
    ap.add_argument("--audio", help="song file (mp3/wav/m4a…)")
    ap.add_argument("--duration", type=float, help="duration if there is no audio")
    ap.add_argument("--bpm", type=float, help="force a tempo")
    ap.add_argument("--beat-offset", type=float, default=0.0,
                    help="shift the grid forward/back (seconds) if your copy starts late")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    grid = analyse(args.audio, bpm=args.bpm, duration=args.duration, beat_offset=args.beat_offset)
    grid["audio"] = args.audio
    common.save_json(args.out, grid)
    common.info("beatgrid", f"{grid['bpm']:.1f} bpm · {len(grid['beats'])} beats · "
                            f"{len(grid['sections'])} sections · source={grid['source']}")
    common.info("beatgrid", f"wrote {args.out}")


if __name__ == "__main__":
    main()
