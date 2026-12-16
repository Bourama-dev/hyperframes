"""Voix off locale (Piper, voix fr « siwis » CC-BY 4.0) posée sur la timeline de 60 s.
Usage : python3 voix/make_voice.py /chemin/fr-siwis-medium.onnx  -> voix/voix-off-60s.wav
Texte affiché dans script-voix-off.md ; ici, l'orthographe est adaptée à la prononciation."""
import sys, wave, io, numpy as np
from piper import PiperVoice, SynthesisConfig

LINES = [  # (début en s, texte prononcé)
    (0.4,  "Axia Group. Innover aujourd'hui... construire demain."),
    (6.3,  "Deux marques, une même énergie."),
    (11.9, "Tu rates des appels clients ?"),
    (14.0, "Akili, l'assistant téléphonique I.A. des T.P.E. et P.M.E."),
    (17.5, "Il décroche pour toi, qualifie la demande,"),
    (20.4, "t'envoie un S.M.S. récap, et te transfère les urgences, selon tes règles."),
    (26.3, "Sur mesure, sur devis, sans durée minimale."),
    (30.0, "Ton appel découverte est gratuit."),
    (32.4, "Et les jeunes ?"),
    (34.6, "Avec Clé Avenir, fais le test en cinq minutes."),
    (38.0, "Cléo analyse ton profil, et te guide vers ton métier."),
    (42.0, "Métiers, formations, coach I.A..."),
    (44.6, "cent pour cent gratuit, sans abonnement."),
    (48.4, "Une idée ? Un projet ?"),
    (50.6, "Trois sites, un groupe : Axia Group."),
    (54.4, "axia group point F R. Akili point F R. Clé avenir point com."),
]
SR = 22050
voice = PiperVoice.load(sys.argv[1])
cfg = SynthesisConfig(length_scale=0.9, noise_scale=0.6, noise_w_scale=0.7)
out = np.zeros(int(60 * SR), dtype=np.float32)
prev_end = 0
for i, (t, txt) in enumerate(LINES):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voice.synthesize_wav(txt, w, syn_config=cfg)
    buf.seek(0)
    with wave.open(buf) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    nz = np.nonzero(np.abs(a) > 0.01)[0]
    a = a[max(nz[0] - 200, 0): nz[-1] + 2000]          # retire les silences de bord
    s = int(t * SR); e = s + len(a)
    nxt = LINES[i + 1][0] if i + 1 < len(LINES) else 59.8
    flag = "  !! CHEVAUCHE" if e / SR > nxt - 0.1 else ""
    print(f"{t:5.1f} -> {e/SR:5.2f}  ({len(a)/SR:4.2f} s){flag}  {txt}")
    out[s:min(e, len(out))] += a[: len(out) - s]
out /= max(1e-6, np.abs(out).max()) / 0.9
with wave.open("voix/voix-off-60s.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((out * 32767).astype(np.int16).tobytes())
