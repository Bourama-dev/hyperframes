"""Transcrit la voix d'une vidéo ou d'un audio (Whisper local, faster-whisper, CPU).

    /opt/whisper/bin/python transcrire.py video.mp4 [--modele small] [--langue fr]

Installé par le script d'installation de l'environnement cloud « hyperframes »
(venv /opt/whisper). Le modèle se télécharge depuis Hugging Face au premier lancement.
"""
import argparse
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("media")
ap.add_argument("--modele", default="small")
ap.add_argument("--langue", default="fr")
a = ap.parse_args()

# décodage par ffmpeg (évite les soucis de version de PyAV)
pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", a.media, "-ac", "1", "-ar", "16000",
                      "-f", "s16le", "-"], check=True, capture_output=True).stdout
audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
model = WhisperModel(a.modele, device="cpu", compute_type="int8")
segs, info = model.transcribe(audio, language=a.langue, vad_filter=True)
print(f"# langue {info.language}, durée {info.duration:.1f} s", file=sys.stderr)
for s in segs:
    print(f"[{s.start:6.1f} - {s.end:6.1f}] {s.text.strip()}")
