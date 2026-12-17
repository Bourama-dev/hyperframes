#!/usr/bin/env bash
# Mixe la vidéo rendue (bruitages inclus) avec la musique originale et la voix off locale.
#   npx hyperframes@0.10.46 render --output renders/worldsun-video.mp4 --quality delivery
#   python3 music/compose.py renders/music.wav          (ou music/worldsun-120bpm-27s.mp3 déjà fourni)
#   python3 voix/make_voice.py /chemin/fr-siwis-medium.onnx
#   ./assemble.sh            -> renders/worldsun-pub-9x16.mp4 (musique + voix off, -14 LUFS)
#   VOIX=0 ./assemble.sh     -> renders/worldsun-pub-9x16-sans-voix.mp4
set -e
cd "$(dirname "$0")"
R=renders; D=27.5
if [ "${VOIX:-1}" = 1 ]; then
  ffmpeg -y -v error -i $R/worldsun-video.mp4 -i music/worldsun-120bpm-27s.mp3 -i voix/voix-off-27s.wav -filter_complex "
    [2:a]aresample=44100,highpass=f=90,equalizer=f=3200:t=q:w=1.2:g=3,acompressor=threshold=0.1:ratio=3:attack=5:release=120,volume=2.2,aformat=channel_layouts=stereo,asplit[v][key];
    [1:a]volume=0.42[m];[0:a]volume=0.5[s];
    [s][m]amix=inputs=2:duration=longest:normalize=0[bg0];
    [bg0][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[bg];
    [bg][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -ar 44100 -t $D -movflags +faststart $R/worldsun-pub-9x16.mp4
  echo "OK : $R/worldsun-pub-9x16.mp4"
else
  ffmpeg -y -v error -i $R/worldsun-video.mp4 -i music/worldsun-120bpm-27s.mp3 -filter_complex \
    "[0:a]volume=0.8[s];[1:a]volume=0.7[m];[s][m]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -ar 44100 -t $D -movflags +faststart $R/worldsun-pub-9x16-sans-voix.mp4
  echo "OK : $R/worldsun-pub-9x16-sans-voix.mp4"
fi
