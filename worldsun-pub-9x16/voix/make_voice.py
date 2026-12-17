"""Voix off locale (Piper, voix fr « siwis » CC-BY 4.0) posée sur la timeline de 27 s.
Usage : python3 voix/make_voice.py /chemin/fr-siwis-medium.onnx  -> voix/voix-off-27s.wav
Texte affiché dans script-voix-off.md ; ici l'orthographe est adaptée à la prononciation
(« Oueurlde-seune » = WorldSun, « maille-laillte » = MyLight)."""
import sys, wave, io, numpy as np
from piper import PiperVoice, SynthesisConfig

LINES = [  # (début en s, texte prononcé)
    (0.35, "La nature... notre énergie."),
    (2.25, "Avec Oueurlde-seune, chaque rayon de soleil devient une source d'énergie."),
    (6.05, "Étude, installation, suivi : tout est clé en main."),
    (9.1,  "La batterie virtuelle maille-laillte stocke votre surplus du jour..."),
    (12.62, "et vous le rend la nuit ou l'hiver."),
    (14.6, "Panneaux solaires, hangars agricoles, tuiles solaires."),
    (17.7, "Garantie décennale, S.A.V. sept jours sur sept, partout en France."),
    (21.5, "Passez au solaire."),
    (22.9, "Un projet solaire en tête ? Parlons-en, sur Oueurlde-seune point F R."),
]
DUR = 27.5
SR = 22050
voice = PiperVoice.load(sys.argv[1])
cfg = SynthesisConfig(length_scale=0.88, noise_scale=0.6, noise_w_scale=0.7)
out = np.zeros(int(DUR * SR), dtype=np.float32)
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
    nxt = LINES[i + 1][0] if i + 1 < len(LINES) else DUR - 0.2
    flag = "  !! CHEVAUCHE" if e / SR > nxt - 0.1 else ""
    print(f"{t:5.2f} -> {e/SR:5.2f}  ({len(a)/SR:4.2f} s){flag}  {txt}")
    out[s:min(e, len(out))] += a[: len(out) - s]
out /= max(1e-6, np.abs(out).max()) / 0.9
with wave.open("voix/voix-off-27s.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((out * 32767).astype(np.int16).tobytes())
