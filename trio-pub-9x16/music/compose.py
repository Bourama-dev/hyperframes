"""Piste originale « Trio » : électro-pop / tropical house, 120 BPM, la mineur, 60 s.
Composée et synthétisée ici avec numpy (aucun échantillon externe) : libre de droits.
Structure calée sur le montage (temps = 0,5 s, mesure = 2 s) :
  0-10 s   Axya       : groove A (kick, clap, charleston, basse, accords, arpège)
  10-34 s  Hakily     : drop B avec mélodie principale, respiration 20-22 s
  34-47,5 s CléAvenir : section C plus brillante (mélodie à l'octave)
  47,5-49,5 s pause (nappe + montée), 49,5-58 s drop final, 58 s accord final.
Usage : python3 compose.py sortie.wav
"""
import sys, numpy as np
SR = 44100; BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT; DUR = 60.0
N = int(SR * (DUR + 1.5))
rng = np.random.default_rng(7)
mix = {k: np.zeros(N) for k in ["kick", "clap", "hat", "bass", "pad", "arp", "lead", "fx"]}

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def add(bus, start, sig):
    i = int(start * SR)
    if i >= N: return
    sig = sig[: N - i]; mix[bus][i:i + len(sig)] += sig
def env(n, a, d, sus=0.0, rel=None):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * (sus + (1 - sus) * np.exp(-t / d))
    if rel: e *= np.clip((n / SR - t) / rel, 0, 1)
    return e
def saw(f, n, ph=0.0):
    t = np.arange(n) / SR; x = (f * t + ph) % 1.0; return 2 * x - 1
def fftfilt(x, lo=None, hi=None, slope=1.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
    if hi: g *= 1 / (1 + (f / hi) ** (4 * slope))
    if lo: g *= 1 / (1 + (lo / np.maximum(f, 1)) ** (4 * slope))
    return np.fft.irfft(X * g, len(x))

# progression la mineur : Am F C G (une mesure chacun)
CH = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
ROOT = [45, 41, 48, 43]
def chord_at(t): return int(t // BAR) % 4

# sections : (début, fin, énergie)
def section(t):
    if t < 10: return "A"
    if 20 <= t < 22: return "breath"
    if t < 34: return "B"
    if t < 47.5: return "C"
    if t < 49.5: return "break"
    if t < 58: return "D"
    return "end"

# ---------- batterie ----------
def kick():
    n = int(.45 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t / .045); ph = 2 * np.pi * np.cumsum(f) / SR
    k = np.sin(ph) * np.exp(-t / .22); k[:200] += rng.standard_normal(200) * .3 * np.linspace(1, 0, 200)
    return np.tanh(k * 1.6)
def clap():
    n = int(.3 * SR); nz = fftfilt(rng.standard_normal(n), 900, 5000); e = np.zeros(n)
    for o in (0, .011, .022): i = int(o * SR); e[i:] += np.exp(-np.arange(n - i) / SR / (.012 if o < .02 else .12))
    return nz * e * .5
def hat(open_=False):
    n = int((.25 if open_ else .06) * SR); nz = fftfilt(rng.standard_normal(n), 7000, None)
    return nz * env(n, .001, .09 if open_ else .018) * .35
KICK, CLAP, HC, HO = kick(), clap(), hat(), hat(True)
side = np.ones(N)  # ducking des nappes et de la basse par le kick
nb = int(DUR / BEAT) + 2
for b in range(nb):
    t = b * BEAT; s = section(t)
    if t >= DUR - .01: break
    if s in ("A", "B", "C", "D"):
        add("kick", t, KICK)
        i = int(t * SR); L = int(.24 * SR); dk = 1 - .65 * np.exp(-np.arange(L) / SR / .08)
        side[i:i + L] = np.minimum(side[i:i + L], dk[: len(side[i:i + L])])
        if b % 2 == 1: add("clap", t, CLAP)
        add("hat", t + BEAT / 2, HO * (.8 if s != "A" else .6))
        if s in ("B", "C", "D"):
            for q in (.25, .75): add("hat", t + q * BEAT, HC * .7)
    elif s == "breath":
        if b % 2 == 1: add("clap", t, CLAP * .5)
        add("hat", t + BEAT / 2, HC * .6)
    elif s == "end" and t < 58.01:
        add("kick", t, KICK)
# roulements de caisse avant chaque changement
def roll(t0, t1, k=1.0):
    n16 = int((t1 - t0) / (BEAT / 4))
    for j in range(n16):
        tt = t0 + j * BEAT / 4; v = .25 + .75 * j / n16
        if j > n16 * .6: tt2 = tt + BEAT / 8; add("clap", tt2, CLAP * v * .6 * k)
        add("clap", tt, CLAP * v * .7 * k)
for t0, t1 in [(9.0, 10.0), (33.0, 34.0), (48.5, 49.5)]: roll(t0, t1)

# ---------- basse ----------
for b in range(int(DUR / (BEAT / 2))):
    t = b * BEAT / 2; s = section(t)
    if s not in ("A", "B", "C", "D") or t >= 58: continue
    r = ROOT[chord_at(t)] - (12 if s != "A" else 12); f = mtof(r + (12 if b % 2 else 0))
    n = int(.24 * SR); x = saw(f, n) * .6 + np.sin(2 * np.pi * f / 2 * np.arange(n) / SR) * .9
    add("bass", t, x * env(n, .004, .12, .35, .03) * .5)
mix["bass"] = fftfilt(mix["bass"], 30, 900)

# ---------- nappe supersaw ----------
for bar in range(int(DUR / BAR) + 1):
    t = bar * BAR; s = section(t + .01)
    notes = CH[bar % 4]; n = int(BAR * SR)
    lvl = {"A": .16, "B": .2, "C": .22, "D": .24, "breath": .32, "break": .36, "end": .26}[s]
    if t >= 58: notes = [57, 60, 64, 69]; n = int(3.0 * SR)
    x = np.zeros(n)
    for m in notes:
        for d in (-.12, -.05, 0, .05, .12):
            x += saw(mtof(m + 12 + d), n, rng.random()) / 15
    x *= env(n, .02, 3, .8, .15)
    add("pad", t, x * lvl * (2 if t >= 58 else 1))
pad = mix["pad"]
# filtre : fermé dans l'intro A, ouvert ailleurs (mélange de 2 versions)
dark = fftfilt(pad, 80, 1400); bright = fftfilt(pad, 80, 7000)
tt = np.arange(N) / SR
openness = np.interp(tt, [0, 9, 10, 20, 20.3, 21.8, 22, 47.5, 49.4, 49.5, 61], [.2, .6, 1, 1, .4, .5, 1, 1, .35, 1, 1])
mix["pad"] = dark * (1 - openness) + bright * openness

# ---------- arpège (pluck en doubles croches) ----------
ARP = [0, 1, 2, 1, 2, 0, 1, 2]
for k in range(int(DUR / (BEAT / 4))):
    t = k * BEAT / 4; s = section(t)
    if s in ("end",) or t >= 58: continue
    if s == "breath" and k % 2: continue
    ch = CH[chord_at(t)]; m = ch[ARP[k % 8]] + 24 + (12 if s == "C" and k % 4 == 0 else 0)
    n = int(.18 * SR); f = mtof(m)
    x = (np.sign(np.sin(2 * np.pi * f * np.arange(n) / SR)) * .4 + saw(f, n) * .6) * env(n, .002, .05)
    add("arp", t, x * (.10 if s == "A" else .08))
a = fftfilt(mix["arp"], 300, 6000); d = int(.375 * SR)
a2 = a.copy(); a2[d:] += a[:-d] * .35; a2[2 * d:] += a[:-2 * d] * .15
mix["arp"] = a2

# ---------- mélodie principale (B, C, D) ----------
# motif de 4 mesures, en (temps en battements, note midi, durée en battements)
MOT = [(0, 76, .5), (.5, 74, .5), (1, 72, 1), (2, 72, .5), (2.5, 74, .5), (3, 76, .75),
       (4, 77, .5), (4.5, 76, .5), (5, 74, 1), (6, 72, .5), (6.5, 69, 1.5),
       (8, 72, .5), (8.5, 74, .5), (9, 76, 1), (10, 79, .5), (10.5, 76, .5), (11, 74, 1),
       (12, 74, .5), (12.5, 76, .5), (13, 71, .75), (14, 74, .5), (14.5, 76, 1.5)]
def lead_note(t, m, dur, oct_=0, lvl=.12):
    n = int(dur * BEAT * SR); f = mtof(m + oct_); tt = np.arange(n) / SR
    vib = 1 + .004 * np.sin(2 * np.pi * 5.5 * tt) * np.clip(tt / .2, 0, 1)
    ph = np.cumsum(f * vib) / SR
    x = (2 * (ph % 1) - 1) * .5 + np.sign(np.sin(2 * np.pi * ph * 2)) * .2 + np.sin(2 * np.pi * ph) * .4
    add("lead", t, x * env(n, .01, .4, .5, .06) * lvl)
for s0, s1, oc, lv in [(10, 20, 0, .11), (22, 34, 0, .12), (34, 47.5, 12, .09), (49.5, 58, 0, .13)]:
    t = s0
    while t < s1 - .01:
        for (bt, m, du) in MOT:
            tt0 = t + bt * BEAT
            if tt0 < s1 - .01: lead_note(tt0, m, du, oc, lv)
            if oc and tt0 < s1 - .01: lead_note(tt0, m, du, 0, lv * .5)
        t += 4 * BAR
L = fftfilt(mix["lead"], 200, 8000); d = int(.75 * SR)
L2 = L.copy(); L2[d:] += L[:-d] * .28
mix["lead"] = L2

# ---------- effets : montées, crashs, sub-drops ----------
def riser(t0, t1, lvl=.25):
    n = int((t1 - t0) * SR); u = np.linspace(0, 1, n)
    nz = rng.standard_normal(n); lo = fftfilt(nz, 400, 2500); hi = fftfilt(nz, 2500, 12000)
    x = (lo * (1 - u) + hi * u) * u ** 2
    tone = np.sin(2 * np.pi * np.cumsum(200 + 1400 * u ** 2) / SR) * u ** 2 * .3
    add("fx", t0, (x + tone) * lvl)
def crash(t0, lvl=.35):
    n = int(2.2 * SR); add("fx", t0, fftfilt(rng.standard_normal(n), 4000, None) * env(n, .002, .7) * lvl)
def subdrop(t0, lvl=.6):
    n = int(1.2 * SR); tt = np.arange(n) / SR; f = 70 * np.exp(-tt / .6) + 30
    add("fx", t0, np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .003, .5) * lvl)
def whoosh(t0, dur=.5, lvl=.15):
    n = int(dur * SR); u = np.linspace(0, 1, n); x = fftfilt(rng.standard_normal(n), 600, 6000) * np.sin(np.pi * u) ** 2
    add("fx", t0, x * lvl)
for t0, t1 in [(8.0, 10.0), (32.0, 34.0), (47.5, 49.5)]: riser(t0, t1)
for t0 in (0.0, 10.0, 22.0, 34.0, 49.5): crash(t0, .3 if t0 else .22); subdrop(t0, .5)
for t0 in (1.75, 3.5, 5.5, 7.75, 13.75, 17.75, 23.25, 36.0, 40.75, 44.75, 52.5): whoosh(t0, .45, .08)
# accord final + impact
crash(58.0, .4); subdrop(58.0, .7)

# ---------- mixage ----------
gain = {"kick": .6, "clap": 1.0, "hat": .45, "bass": .9, "pad": 3.6, "arp": 6.0, "lead": 6.5, "fx": 1.8}
out = np.zeros(N)
for k, v in mix.items():
    if k in ("pad", "bass", "arp"): v = v * side
    out += v * gain[k]
# fondu final
tt = np.arange(N) / SR
out *= np.clip((DUR + .9 - tt) / 1.4, 0, 1)
out = np.tanh(out * 1.3) / np.tanh(1.3)
out /= np.max(np.abs(out)) / .89
# stéréo : léger décalage sur nappe/arpège pour l'ampleur
st = np.stack([out, out], 1)
w = (mix["pad"] * side + mix["arp"] * side) * .25; dl = int(.012 * SR)
st[dl:, 1] += w[:-dl] * .5; st[:, 0] += w * .5
st /= np.max(np.abs(st)) / .89
import wave
with wave.open(sys.argv[1], "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((st[: int((DUR) * SR)] * 32767).astype("<i2").tobytes())
print("ok", sys.argv[1])
