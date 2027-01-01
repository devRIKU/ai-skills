#!/bin/bash
# Contact sheet of captured clips: 4 frames (start, 1/3, 2/3, end) per clip, stacked.
#   sheet.sh clip_a clip_b …   →  clips_sheet.png      (reads footage/<clip>.mp4)
# Look at it after every capture batch: camera inside a wall, black frames, UI where it
# should be hidden, a clip stuck on one frame — all obvious here, invisible in logs.
set -euo pipefail
rows=()
for f in "$@"; do
  n=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 "footage/$f.mp4" | tr -d '\r\n,')
  a=$((n / 3)); b=$((2 * n / 3)); c=$((n - 1))
  ffmpeg -v error -y -i "footage/$f.mp4" -vf "select='eq(n\,0)+eq(n\,$a)+eq(n\,$b)+eq(n\,$c)',scale=480:-1,tile=4x1,drawtext=text='$f':x=10:y=10:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6" -frames:v 1 -fps_mode vfr "/tmp/_sheet_$f.png"
  rows+=("-i" "/tmp/_sheet_$f.png")
  echo "$f: $n frames"
done
if [ $(($# )) -gt 1 ]; then
  ffmpeg -v error -y "${rows[@]}" -filter_complex "vstack=inputs=$#" clips_sheet.png
else
  cp "/tmp/_sheet_$1.png" clips_sheet.png
fi
echo "✓ clips_sheet.png"
