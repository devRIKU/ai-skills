#!/usr/bin/env python3
"""
media_to_text.py — make a text-only copy of a skill.

Some agents (and some upload paths) cannot carry binary media. This copies a
skill directory and replaces every media file with a text equivalent:

    image (.png/.jpg/.webp)  ->  <name>.pdf        one page, the image itself
    audio (.wav/.mp3/.m4a)   ->  <name>.csv        time_s, rms, peak per 50 ms
    video (.mp4/.mov/.webm)  ->  <name>.csv        per-second luma + mean colour
                             ->  <name>_storyboard.pdf   up to 8 sampled frames

It also rewrites the filenames inside .md files and writes GEMINI_NOTES.md
listing what was swapped.

    python media_to_text.py ../blender-3d-edit-skill ../blender-3d-edit-skill-gemini
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
AUD_EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}
VID_EXT = {".mp4", ".mov", ".webm", ".mkv"}

SR = 16000


# --------------------------------------------------------------------- audio
def _decode_mono(path: str) -> np.ndarray:
    try:
        with wave.open(path, "rb") as w:
            if w.getnchannels() == 1 and w.getsampwidth() == 2:
                raw = w.readframes(w.getnframes())
                y = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
                sr = w.getframerate()
                if sr == SR:
                    return y
    except (wave.Error, EOFError):
        pass
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                           "-ar", str(SR), "-f", "s16le", "-"], capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        sys.exit("media_to_text: could not decode " + path)
    return np.frombuffer(proc.stdout, dtype="<i2").astype(np.float32) / 32768.0


def audio_to_csv(src: str, dst: str) -> None:
    y = _decode_mono(src)
    hop = int(SR * 0.05)                      # 50 ms
    with open(dst, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time_s", "rms", "peak"])
        for i in range(0, len(y) - hop + 1, hop):
            chunk = y[i:i + hop]
            w.writerow(["%.2f" % (i / SR),
                        "%.4f" % float(np.sqrt(np.mean(chunk ** 2))),
                        "%.4f" % float(np.max(np.abs(chunk)))])


# --------------------------------------------------------------------- video
def _ffprobe_duration(path: str) -> float:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-i", path],
                          capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", proc.stderr)
    if not m:
        sys.exit("media_to_text: could not read duration of " + path)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def video_to_text(src: str, csv_dst: str, pdf_dst: str) -> None:
    duration = _ffprobe_duration(src)
    tmp = tempfile.mkdtemp(prefix="m2t_")
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=1,scale=270:-2",
                        os.path.join(tmp, "t_%04d.jpg")], check=True)
        thumbs = sorted(f for f in os.listdir(tmp) if f.endswith(".jpg"))

        rows = []
        for i, name in enumerate(thumbs):
            im = Image.open(os.path.join(tmp, name)).convert("RGB")
            a = np.asarray(im, dtype=np.float32) / 255.0
            rows.append((i, i * 1.0, float(a.mean()),
                         float(a[..., 0].mean()), float(a[..., 1].mean()), float(a[..., 2].mean())))

        with open(csv_dst, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["frame", "time_s", "mean_luma", "mean_r", "mean_g", "mean_b"])
            for r in rows:
                w.writerow([r[0], "%.1f" % r[1]] + ["%.4f" % v for v in r[2:]])

        if thumbs:
            picks = [thumbs[int(round(k * (len(thumbs) - 1) / 7.0))] for k in range(min(8, len(thumbs)))]
            pages = [Image.open(os.path.join(tmp, p)).convert("RGB") for p in picks]
            pages[0].save(pdf_dst, "PDF", resolution=110.0, save_all=True,
                          append_images=pages[1:])
        print("  video %.1fs -> %s + %s (%d thumbnails)"
              % (duration, os.path.basename(csv_dst), os.path.basename(pdf_dst), len(thumbs)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description="Copy a skill with media swapped for PDF/CSV")
    ap.add_argument("src")
    ap.add_argument("dst")
    args = ap.parse_args()

    src, dst = os.path.abspath(args.src), os.path.abspath(args.dst)
    if os.path.exists(dst):
        shutil.rmtree(dst)

    swaps = {}          # old basename -> new basename
    log = []

    for root, _dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        out_dir = os.path.join(dst, rel) if rel != "." else dst
        os.makedirs(out_dir, exist_ok=True)
        for name in files:
            p = os.path.join(root, name)
            stem, ext = os.path.splitext(name)
            ext = ext.lower()
            out_path = os.path.join(out_dir, name)

            if ext in IMG_EXT:
                new_name = stem + ".pdf"
                Image.open(p).convert("RGB").save(os.path.join(out_dir, new_name), "PDF", resolution=110.0)
                swaps[name] = new_name
                log.append("| `%s` | `%s` | image -> single-page PDF |" % (name, new_name))
            elif ext in AUD_EXT:
                new_name = stem + ".csv"
                audio_to_csv(p, os.path.join(out_dir, new_name))
                swaps[name] = new_name
                log.append("| `%s` | `%s` | audio -> 50 ms RMS/peak envelope |" % (name, new_name))
            elif ext in VID_EXT:
                csv_name, pdf_name = stem + ".csv", stem + "_storyboard.pdf"
                video_to_text(p, os.path.join(out_dir, csv_name), os.path.join(out_dir, pdf_name))
                swaps[name] = csv_name
                log.append("| `%s` | `%s` + `%s` | video -> per-second luma CSV + storyboard PDF |"
                           % (name, csv_name, pdf_name))
            else:
                shutil.copy2(p, out_path)

    # rewrite media filenames mentioned in markdown/text files
    for root, _dirs, files in os.walk(dst):
        for name in files:
            if not name.lower().endswith((".md", ".txt", ".json", ".py", ".sh")):
                continue
            p = os.path.join(root, name)
            with open(p, encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
            new = text
            for old, rep in swaps.items():
                new = new.replace(old, rep)
            if new != text:
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(new)

    notes = ["# Gemini / text-only build", "",
             "This copy of the skill has no binary media files. Every image, audio",
             "clip and video was converted to a PDF or a CSV so it can be read as text:",
             "", "| original | replaced with | what it holds |", "|---|---|---|"]
    notes += log
    notes += ["",
              "Nothing else changed: the scripts, references and presets are identical.",
              "To regenerate this copy from the normal one:",
              "",
              "    python scripts/media_to_text.py <normal-skill-dir> <this-dir>",
              ""]
    with open(os.path.join(dst, "GEMINI_NOTES.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(notes))

    print("text-only copy -> %s  (%d files swapped)" % (dst, len(swaps)))


if __name__ == "__main__":
    main()
