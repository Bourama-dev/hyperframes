#!/bin/sh
# rendu complet : 28 segments de 3 s (82 s, 2050 images), 4 en parallèle, puis assemblage avec la bande-son
set -e; mkdir -p build/seg out; PY=/opt/cinetic/bin/python
[ -n "$SEGS" ] || SEGS=$(seq 0 27)
for i in $SEGS; do e=$((i*75+75)); [ $e -gt 2050 ] && e=2050; echo $i $((i*75)) $e; done | xargs -P4 -L1 sh -c "$PY film.py seg \$1 \$2 build/seg/\$(printf %02d \$0).mp4"
for i in $(seq -w 0 27); do echo "file seg/$i.mp4"; done > build/liste.txt
C="-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart -t 82"
N=cleavenir-espace-etablissement
ffmpeg -v error -y -f concat -i build/liste.txt -i build/master.wav -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p $C -c:a aac -b:a 256k out/$N.mp4
ffmpeg -v error -y -i out/$N.mp4 -c:v libx264 -preset slow -crf 23 -maxrate 1600k -bufsize 3200k -pix_fmt yuv420p $C -c:a aac -b:a 128k out/$N-leger.mp4
ls -la out
