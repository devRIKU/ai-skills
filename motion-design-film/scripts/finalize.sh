#!/bin/bash
# Mux picture + sound, then make a light copy that fits messengers.
#   finalize.sh "My Game — trailer"   →  "<name>.mp4" (crf 16) and "<name> (light).mp4" (crf 24, ~60 MB / 2 min)
set -euo pipefail
NAME="${1:-trailer}"
ffmpeg -v error -y -i video_silent.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart "$NAME.mp4"
ffmpeg -v error -y -i "$NAME.mp4" -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "$NAME (light).mp4"
ffmpeg -v error -y -i "$NAME.mp4" -vf "fps=1/3,scale=384:-1,tile=5x8:padding=4" -frames:v 1 final_sheet.png
ls -lh "$NAME.mp4" "$NAME (light).mp4" | awk '{print "✓ " $5 "  " $9, $10, $11, $12}'
echo "✓ final_sheet.png — one frame every 3 s of the finished film: look at it before sharing"
