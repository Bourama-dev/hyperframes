#!/usr/bin/env bash
# Pose la trame de filigranes AXYAGROUP sur la pub finale (son copié tel quel).
# Usage : ./filigrane/apply.sh [opacite=0.05]
set -euo pipefail
cd "$(dirname "$0")/.."
A="${1:-0.05}"
node filigrane/make_png.cjs "$A" renders/filigrane-axya.png
ffmpeg -loglevel error -y -i renders/worldsun-pub-9x16.mp4 -i renders/filigrane-axya.png \
  -filter_complex "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p" \
  -c:v libx264 -preset slow -crf 18 -c:a copy -movflags +faststart \
  renders/worldsun-pub-9x16-filigrane-axya.mp4
echo "OK -> renders/worldsun-pub-9x16-filigrane-axya.mp4"
