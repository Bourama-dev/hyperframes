#!/usr/bin/env bash
# Assemble les 4 parties rendues + la musique en une seule vidéo de 60 s.
# Les raccords sont dans les images (carte Hakily qui remplit l'écran, flash blanc du tunnel,
# nuit qui apparaît sous le panneau CléAvenir) : on met bout à bout, sans fondu.
#
#   ./assemble.sh            musique Pixabay « Energetic Upbeat » (The_Mountain), 95 BPM
#   ./assemble.sh original   piste originale music/trio-120bpm-60s.mp3, 120 BPM
#   VOIX=1 ./assemble.sh     ajoute la voix off voix/voix-off-60s.wav (musique baissée dessous)
#
# Version Pixabay : les coupes sont recalées sur la grille de 95 BPM (1 temps = 0,63157 s).
#   coupe Axya → Hakily     10,105 s = 16 temps  (dernière image de la partie Axya tenue 0,105 s)
#   coupe Hakily → CléAvenir 34,105 s = 54 temps (la partie Hakily dure 38 temps pile)
#   coupe CléAvenir → final 48,000 s = 76 temps  (nuit tenue 0,395 s)
#   fin                     60,000 s = 95 temps  (final raccourci à 12 s)
# Musique : 0,081 → 34,186 s du morceau (début calé sur le 1er temps), puis 77,135 → 103,03 s
# (même position dans la mesure) pour finir sur la vraie fin du morceau. Le raccord tombe sur le flash blanc.
set -e
cd "$(dirname "$0")"
R=renders; MODE=${1:-pixabay}
if [ "$MODE" = original ]; then
  P1=0; P3=0; T4=12.5; OUT=$R/trio-3-marques-9x16-musique-originale.mp4
else
  P1=0.105; P3=0.395; T4=12.0; OUT=$R/trio-3-marques-9x16.mp4
fi
# 1) vidéo + bruitages, avec les tenues de recalage
ffmpeg -y -v error \
  -i $R/seg1-axya.mp4 -i $R/seg2-hakily.mp4 -i $R/seg3-cleavenir.mp4 -i $R/seg4-final.mp4 -filter_complex "
  [0:v]tpad=stop_mode=clone:stop_duration=$P1,setpts=PTS-STARTPTS[v0];
  [0:a]apad=pad_dur=$P1,aresample=44100[a0];
  [1:v]setpts=PTS-STARTPTS[v1];[1:a]aresample=44100[a1];
  [2:v]tpad=stop_mode=clone:stop_duration=$P3,setpts=PTS-STARTPTS[v2];
  [2:a]apad=pad_dur=$P3,aresample=44100[a2];
  [3:v]trim=0:$T4,setpts=PTS-STARTPTS[v3];[3:a]atrim=0:$T4,asetpts=PTS-STARTPTS,aresample=44100[a3];
  [v0][a0][v1][a1][v2][a2][v3][a3]concat=n=4:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -r 30 -c:a pcm_s16le $R/concat.mkv
# 2) musique
if [ "$MODE" = original ]; then
  ffmpeg -y -v error -i music/trio-120bpm-60s.mp3 -t 60 -c:a pcm_s16le $R/music.wav
else
  M=music/pixabay-the_mountain-energetic-upbeat-567417.mp3
  ffmpeg -y -v error -i $M -filter_complex "
    [0:a]atrim=0.0808:34.1858,asetpts=PTS-STARTPTS,afade=t=out:st=34.075:d=0.03[p1];
    [0:a]atrim=77.135:103.03,asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st=25.0:d=0.89[p2];
    [p1][p2]concat=n=2:v=0:a=1[m]" -map "[m]" -c:a pcm_s16le $R/music.wav
fi
# 3) mixage : musique + bruitages (+ voix off), -14 LUFS pour les réseaux
if [ "${VOIX:-0}" = 1 ]; then
  OUT=${OUT%.mp4}-voix-off.mp4
  # voix : nettoyage, présence, compression ; musique : -5 dB de base et ducking piloté par la voix
  ffmpeg -y -v error -i $R/concat.mkv -i $R/music.wav -i voix/voix-off-60s.wav -filter_complex "
    [2:a]aresample=44100,highpass=f=90,equalizer=f=3200:t=q:w=1.2:g=3,acompressor=threshold=0.1:ratio=3:attack=5:release=120,volume=2.2,aformat=channel_layouts=stereo,asplit[v][key];
    [1:a]volume=0.4[m];[0:a]volume=0.55[s];
    [s][m]amix=inputs=2:duration=first:normalize=0[bg0];
    [bg0][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[bg];
    [bg][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -ar 44100 -t 60 -movflags +faststart $OUT
  echo "OK : $OUT"; exit 0
fi
ffmpeg -y -v error -i $R/concat.mkv -i $R/music.wav -filter_complex \
  "[0:a]volume=0.8[s];[1:a]volume=0.7[m];[s][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -ar 44100 -t 60 -movflags +faststart $OUT
echo "OK : $OUT"
