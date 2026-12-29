#!/usr/bin/env python3
"""
common.py — shared plumbing for the Anime Lyric Reel skill.

Everything here is deliberately boring: find ffmpeg, probe a media file, read and
write JSON, snap numbers to beats, resolve a font. The interesting code lives in
the stage scripts next to this file.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Iterable, Sequence

# ---------------------------------------------------------------------------
# ffmpeg discovery
# ---------------------------------------------------------------------------

_FFMPEG_CACHE: str | None = None


def ffmpeg_bin() -> str:
    """Locate an ffmpeg binary.

    Order: $FFMPEG -> $PATH -> the copy bundled with `imageio-ffmpeg`.
    Keeping the imageio fallback means the skill runs on machines with no
    system ffmpeg, which is most sandboxes and many laptops.
    """
    global _FFMPEG_CACHE
    if _FFMPEG_CACHE:
        return _FFMPEG_CACHE

    env = os.environ.get("FFMPEG")
    if env and os.path.exists(env):
        _FFMPEG_CACHE = env
        return env

    on_path = shutil.which("ffmpeg")
    if on_path:
        _FFMPEG_CACHE = on_path
        return on_path

    try:  # optional dependency, only used as a fallback
        import imageio_ffmpeg  # type: ignore

        _FFMPEG_CACHE = imageio_ffmpeg.get_ffmpeg_exe()
        return _FFMPEG_CACHE
    except Exception:
        pass

    die(
        "No ffmpeg found. Install it (`brew install ffmpeg` / `apt install ffmpeg`),\n"
        "or `pip install imageio-ffmpeg`, or point $FFMPEG at a binary."
    )
    raise SystemExit(1)


def ffprobe_bin() -> str | None:
    env = os.environ.get("FFPROBE")
    if env and os.path.exists(env):
        return env
    return shutil.which("ffprobe")


def run(cmd: Sequence[str], quiet: bool = True, check: bool = True) -> subprocess.CompletedProcess:
    """Run a command, streaming nothing unless it fails or `quiet=False`."""
    if not quiet:
        print("  $ " + " ".join(cmd))
    proc = subprocess.run(
        list(cmd),
        stdout=subprocess.PIPE if quiet else None,
        stderr=subprocess.PIPE if quiet else None,
        text=True,
    )
    if check and proc.returncode != 0:
        err = (proc.stderr or "").strip().splitlines()
        tail = "\n".join(err[-18:]) if err else "(no stderr)"
        die(f"command failed (exit {proc.returncode}):\n  {' '.join(cmd[:8])} ...\n{tail}")
    return proc


def ffmpeg(args: Iterable[str], quiet: bool = True) -> subprocess.CompletedProcess:
    """Run ffmpeg. Quiet by default: progress bars are noise inside an agent loop."""
    head = [ffmpeg_bin(), "-hide_banner", "-nostdin", "-y"]
    if quiet:
        head += ["-loglevel", "error", "-nostats"]
    return run([*head, *args], quiet=quiet)


def ffmpeg_has_filter(name: str) -> bool:
    proc = run([ffmpeg_bin(), "-hide_banner", "-filters"], check=False)
    return bool(proc.stdout and re.search(rf"\b{name}\b", proc.stdout))


# ---------------------------------------------------------------------------
# media probing
# ---------------------------------------------------------------------------

_DUR_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)")


def probe_duration(path: str) -> float:
    """Duration in seconds. Uses ffprobe when present, else parses ffmpeg -i."""
    if not os.path.exists(path):
        die(f"file not found: {path}")
    probe = ffprobe_bin()
    if probe:
        proc = run([
            probe, "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ], check=False)
        try:
            return float((proc.stdout or "").strip())
        except ValueError:
            pass
    proc = run([ffmpeg_bin(), "-hide_banner", "-i", path], check=False)
    m = _DUR_RE.search((proc.stderr or "") + (proc.stdout or ""))
    if not m:
        die(f"could not read duration of {path}")
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


def probe_size(path: str) -> tuple[int, int] | None:
    """(width, height) of the first video stream, if any."""
    probe = ffprobe_bin()
    if probe:
        proc = run([
            probe, "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=p=0:s=x", path,
        ], check=False)
        out = (proc.stdout or "").strip()
        if re.fullmatch(r"\d+x\d+", out):
            w, h = out.split("x")
            return int(w), int(h)
    return None


def ensure_audio(path: str, workdir: str) -> str:
    """Return a wav decode of `path` (16 kHz mono) for analysis. Cached."""
    out = os.path.join(workdir, "analysis.wav")
    if not os.path.exists(out):
        ffmpeg(["-i", path, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", out])
    return out


# ---------------------------------------------------------------------------
# json / io helpers
# ---------------------------------------------------------------------------

def load_json(path: str) -> Any:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_json(path: str, obj: Any) -> None:
    ensure_dir(os.path.dirname(path) or ".")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def ensure_dir(path: str) -> str:
    if path:
        os.makedirs(path, exist_ok=True)
    return path


def write_lines(path: str, lines: Iterable[str]) -> None:
    ensure_dir(os.path.dirname(path) or ".")
    with open(path, "w", encoding="utf-8") as fh:
        for line in lines:
            fh.write(line.rstrip("\n") + "\n")


def tempdir(prefix: str = "reel_") -> str:
    return tempfile.mkdtemp(prefix=prefix)


# ---------------------------------------------------------------------------
# numbers, colors, text
# ---------------------------------------------------------------------------

def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t, 0.0, 1.0)


def snap_to_grid(t: float, grid: Sequence[float], tolerance: float = 0.35) -> float:
    """Snap `t` to the closest grid point, but only if it is close enough."""
    if not grid:
        return t
    nearest = min(grid, key=lambda g: abs(g - t))
    return nearest if abs(nearest - t) <= tolerance else t


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_ass(rgb: tuple[int, int, int], alpha: int = 0) -> str:
    """ASS colors are &HAABBGGRR — note the reversed order."""
    r, g, b = rgb
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


def ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def srt_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int(round((seconds - math.floor(seconds)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def word_count(text: str) -> int:
    return len([w for w in re.split(r"\s+", text.strip()) if w])


def slugify(text: str, limit: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:limit] or "untitled"


# ---------------------------------------------------------------------------
# fonts (only needed by the mock renderer / storyboard; the real render burns
# subtitles through libass, which resolves fonts by family name)
# ---------------------------------------------------------------------------

_FONT_CANDIDATES = {
    "serif": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "/System/Library/Fonts/Times.ttc",
        "C:/Windows/Fonts/georgia.ttf",
    ],
    "sans": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ],
    "sans_bold": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ],
}


def find_font(kind: str = "serif") -> str | None:
    for candidate in _FONT_CANDIDATES.get(kind, []):
        if os.path.exists(candidate):
            return candidate
    try:  # last resort: ask fontconfig
        import subprocess as sp

        out = sp.run(["fc-match", "-f", "%{file}", kind.split("_")[0]], capture_output=True, text=True)
        if out.returncode == 0 and os.path.exists(out.stdout.strip()):
            return out.stdout.strip()
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# cli sugar
# ---------------------------------------------------------------------------

def die(message: str, code: int = 1) -> None:
    print(f"\n  ✗ {message}\n", file=sys.stderr)
    raise SystemExit(code)


def info(stage: str, message: str) -> None:
    print(f"  [{stage}] {message}")


def rule(title: str = "") -> None:
    line = "─" * max(0, 58 - len(title))
    print(f"\n  {title} {line}")
