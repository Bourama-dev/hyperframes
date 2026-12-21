"""CléAvenir · « Entretien demain » 9:16 (1080x1920, 60 i/s, 16 mesures = 25,0 s), Cinetic v3.

Nouvelle douleur, nouvelle cible : le stress de l'entretien (stage, alternance, premier emploi).
Le film part du trac (notification « Entretien demain », battement de cœur, « Et si je bloque ? »,
questions qui assaillent l'écran), implose sur le drop de la musique, puis déroule la réponse
CléAvenir : simulateur d'entretien avec Cléo, les vraies questions, rapport détaillé, CV et lettre,
coach la veille à 23h, et le même tracé cardiaque qui redevient calme et finit en coche.

Grammaire visuelle :
  - tout est calé sur la grille de la musique (≈153 BPM, 1 mesure = 1,565 s),
  - chaque changement de plan est un geste (implosion + flash, plongée dans l'écran, fouet, iris),
  - caméra jamais secouée, mais rien n'est jamais à l'arrêt (poussée lente sur chaque plan),
  - boosters : aberration chromatique sur les glitchs, flash au drop, éclats, confettis, flou de mouvement.

    python film3.py --stills 0.8,2.4,4.2,5.4,7.0,9.0,11.6,13.5,15.0,16.4,17.9,19.5,22.0,24.5
    python film3.py --render --finish   (supprimer out/cues3.json et le master avant de refaire)
"""
import argparse
import math
import subprocess as sp

import numpy as np
import skia as sk

import film as F
from film import (A, OUT, NAVY, GRAY, WHITE, INDIGO, VIOLET, PINK, CYAN, LEAF1, LEAF2, RED,
                  cl, ph, eo, eo5, ei, eio, back, lerp, alpha, font, img, disk, ring, tick,
                  cleo, text_c, draw_tree, st)
from film2 import row, chip_tree, chip_cleo, bg_fill

W, H, FPS = 1080, 1920, 60
BEAT = 0.3912                     # mesuré sur la piste (beats hyperframes)
BAR = 4 * BEAT
NB = 16
DUR = round(NB * BAR, 3)          # 25.037 s
B = [k * BAR for k in range(NB + 1)]
SRC0 = 0.045                      # premier temps de la piste


def beat(n):
    return n * BEAT


def pulse(t, k=7.0):
    """1 sur chaque temps, retombe vite (battement)."""
    return math.exp(-((t % BEAT) / BEAT) * k)


# ---------- effets plein cadre (post) ----------
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.55 * np.clip(((XX - W / 2) / (W * 0.75)) ** 2 + ((YY - H / 2) / (H * 0.62)) ** 2, 0, 1))
VIG = VIG[..., None].astype(np.float32)


def chroma(rgb, d):
    d = int(round(d))
    if d == 0:
        return rgb
    out = rgb.copy()
    out[:, :, 0] = np.roll(rgb[:, :, 0], d, axis=1)
    out[:, :, 2] = np.roll(rgb[:, :, 2], -d, axis=1)
    return out


GLITCH_AT = [B[1], B[1] + beat(2), B[1] + beat(3), B[2] + beat(3.5), B[3] - 0.1]


def glitch(t):
    g = 0.0
    for a in GLITCH_AT:
        if a <= t < a + 0.14:
            g = max(g, 1 - (t - a) / 0.14)
    # tension qui monte avant le drop
    g = max(g, 0.5 * ph(t, B[2] + beat(2), B[3]) ** 2 if t < B[3] else 0.0)
    return g


def flash(t):
    f = 0.0
    for a, d, s in ((B[3], 0.32, 1.0), (B[12], 0.28, 0.75)):
        if a - 0.06 <= t < a:
            f = max(f, s * ph(t, a - 0.06, a))
        elif a <= t < a + d:
            f = max(f, s * (1 - eo(ph(t, a, a + d))))
    return f


# ---------- éléments ----------
def notif(c, t, y, a=1.0):
    if a <= 0.01:
        return
    w, h = 900, 176
    x = (W - w) / 2
    c.save()
    c.translate(0, y + 6 * math.sin(t * 2.1))
    sh = sk.Paint(AntiAlias=True, Color=alpha(0xFF000000, 0.35 * a),
                  MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 30))
    c.drawRoundRect(sk.Rect.MakeXYWH(x, 20, w, h), 44, 44, sh)
    c.drawRoundRect(sk.Rect.MakeXYWH(x, 0, w, h), 44, 44, sk.Paint(AntiAlias=True, Color=alpha(0xFF1E2A5E, a)))
    c.drawRoundRect(sk.Rect.MakeXYWH(x, 0, w, h), 44, 44,
                    sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=2,
                             Color=alpha(WHITE, 0.18 * a)))
    # icône calendrier
    ix, iy, s = x + 40, 38, 100
    c.drawRoundRect(sk.Rect.MakeXYWH(ix, iy, s, s), 26, 26, sk.Paint(AntiAlias=True, Color=alpha(WHITE, a)))
    c.drawRoundRect(sk.Rect.MakeXYWH(ix, iy, s, 30), 26, 26, sk.Paint(AntiAlias=True, Color=alpha(RED, a)))
    c.drawRect(sk.Rect.MakeXYWH(ix, iy + 15, s, 15), sk.Paint(AntiAlias=True, Color=alpha(RED, a)))
    text_c(c, "9", ix + s / 2, iy + 66, 58, 800, NAVY, a)
    F.text_l(c, "RAPPEL · DEMAIN 9:00", x + 170, 62, 30, 600, 0xFFA5B4FC, a)
    F.text_l(c, "Entretien d'alternance", x + 170, 116, 46, 700, WHITE, a)
    c.restore()


def ecg(c, t, y, amp, speed, col, a=1.0, calm=0.0, x0=0, x1=W, width=8):
    """Tracé cardiaque qui défile. calm=1 : ligne apaisée (sinus doux)."""
    if a <= 0.01:
        return
    path = sk.Path()
    n = int((x1 - x0) / 5)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        u = x / W * 3.0 - t * speed
        f = u - math.floor(u)
        spike = 0.0
        if 0.40 < f < 0.62:
            q = (f - 0.40) / 0.22
            spike = (math.sin(q * math.pi * 3) * (1 - q)) * 1.0
        elif 0.75 < f < 0.85:
            spike = 0.18 * math.sin((f - 0.75) / 0.1 * math.pi)
        yy = y - amp * lerp(spike, 0.12 * math.sin(u * math.pi * 2), calm)
        if i == 0:
            path.moveTo(x, yy)
        else:
            path.lineTo(x, yy)
    glow = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=width * 3.5,
                    StrokeJoin=sk.Paint.kRound_Join, Color=alpha(col, 0.28 * a),
                    MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 14))
    c.drawPath(path, glow)
    c.drawPath(path, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=width,
                              StrokeJoin=sk.Paint.kRound_Join, StrokeCap=sk.Paint.kRound_Cap,
                              Color=alpha(col, a)))


def bubble(c, x, y, text, s, a=1.0, size=46, dark=False, tail=-1):
    if s <= 0.01 or a <= 0.01:
        return
    f = font(700, size)
    w = f.measureText(text) + 76
    h = size * 2.1
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    sh = sk.Paint(AntiAlias=True, Color=alpha(0xFF000000, 0.30 * a),
                  MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 18))
    c.drawRoundRect(sk.Rect.MakeXYWH(-w / 2, -h / 2 + 12, w, h), h / 2, h / 2, sh)
    col = NAVY if dark else WHITE
    p = sk.Paint(AntiAlias=True, Color=alpha(col, a))
    c.drawRoundRect(sk.Rect.MakeXYWH(-w / 2, -h / 2, w, h), h / 2, h / 2, p)
    tp = sk.Path()
    tx = tail * (w / 2 - 50)
    tp.moveTo(tx - 18, h / 2 - 4)
    tp.lineTo(tx + tail * 34, h / 2 + 30)
    tp.lineTo(tx + 22, h / 2 - 4)
    tp.close()
    c.drawPath(tp, p)
    text_c(c, text, 0, 0, size, 700, WHITE if dark else NAVY, a, maxw=2000)
    c.restore()


QUESTIONS = [("Parle-moi de toi.", 330, 520, -1), ("Pourquoi toi ?", 760, 700, 1),
             ("Tes défauts ?", 300, 880, -1), ("Pourquoi chez nous ?", 690, 1060, 1),
             ("Une situation difficile ?", 470, 1240, -1), ("Tes qualités ?", 780, 1420, 1),
             ("Dans 5 ans ?", 300, 1580, -1), ("Des questions ?", 720, 360, 1)]


def phone(c, t, cx, top, s, a=1.0, t0=0.0):
    """Mockup de téléphone avec le simulateur d'entretien qui joue."""
    w, h = 600, 1120
    c.save()
    c.translate(cx, top)
    c.scale(s, s)
    c.translate(-w / 2, 0)
    sh = sk.Paint(AntiAlias=True, Color=alpha(0xFF312E81, 0.28 * a),
                  MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 40))
    c.drawRoundRect(sk.Rect.MakeXYWH(10, 40, w, h), 80, 80, sh)
    c.drawRoundRect(sk.Rect.MakeXYWH(0, 0, w, h), 80, 80, sk.Paint(AntiAlias=True, Color=alpha(NAVY, a)))
    scr = sk.Rect.MakeXYWH(18, 18, w - 36, h - 36)
    c.drawRoundRect(scr, 64, 64, sk.Paint(AntiAlias=True, Color=alpha(0xFFF8FAFC, a)))
    c.save()
    c.clipRRect(sk.RRect.MakeRectXY(scr, 64, 64), True)
    # en-tête dégradé
    hp = sk.Paint(AntiAlias=True)
    hp.setShader(sk.GradientShader.MakeLinear([(0, 0), (w, 0)], [INDIGO, VIOLET, PINK]))
    hp.setAlphaf(a)
    c.drawRect(sk.Rect.MakeXYWH(0, 0, w, 200), hp)
    c.drawRoundRect(sk.Rect.MakeXYWH(w / 2 - 70, 34, 140, 34), 17, 17, sk.Paint(AntiAlias=True, Color=alpha(NAVY, a)))
    F.text_l(c, "Simulateur d'entretien", 50, 128, 38, 700, WHITE, a)
    rec = 0.5 + 0.5 * math.cos(t * 7)
    disk(c, 64, 170, 9, RED, a * (0.4 + 0.6 * rec), shadow=False)
    F.text_l(c, "En cours · avec Cléo", 84, 170, 26, 500, alpha(WHITE, 0.85), a)
    # message de Cléo tapé lettre à lettre
    msg = "Présente-toi en quelques mots."
    n = int(len(msg) * cl((t - t0 - 0.15) / 0.75))
    yb = 300
    c.save()
    c.translate(96, yb)
    avatar(c, t, 96, 96)
    c.restore()
    if n > 0:
        f = font(600, 34)
        lines = ["Présente-toi en", "quelques mots."]
        shown, k = [], n
        for ln in lines:
            shown.append(ln[:max(0, k)])
            k -= len(ln) + 1
        c.drawRoundRect(sk.Rect.MakeXYWH(160, yb - 62, 380, 124), 34, 34,
                        sk.Paint(AntiAlias=True, Color=alpha(0xFFEDE9FE, a)))
        for j, ln in enumerate(shown):
            c.drawString(ln, 190, yb - 12 + j * 44, f, sk.Paint(AntiAlias=True, Color=alpha(NAVY, a)))
    # réponse vocale : onde qui danse
    ra = eo5(ph(t, t0 + 1.1, t0 + 1.4))
    if ra > 0:
        y2 = 520
        bw = 380
        c.save()
        c.translate((1 - ra) * 120, 0)
        pp = sk.Paint(AntiAlias=True)
        pp.setShader(sk.GradientShader.MakeLinear([(w - 60 - bw, 0), (w - 60, 0)], [VIOLET, PINK]))
        pp.setAlphaf(a * ra)
        c.drawRoundRect(sk.Rect.MakeXYWH(w - 60 - bw, y2 - 56, bw, 112), 56, 56, pp)
        disk(c, w - 60 - bw + 56, y2, 34, WHITE, a * ra, shadow=False)
        mic = sk.Paint(AntiAlias=True, Color=alpha(VIOLET, a * ra))
        c.drawRoundRect(sk.Rect.MakeXYWH(w - 60 - bw + 46, y2 - 22, 20, 32), 10, 10, mic)
        for j in range(16):
            hh = 10 + 34 * abs(math.sin(t * 9 + j * 0.9)) * (0.5 + 0.5 * math.sin(j * 1.7 + t * 3))
            xx = w - 60 - bw + 120 + j * 15
            c.drawRoundRect(sk.Rect.MakeXYWH(xx, y2 - hh / 2, 8, hh), 4, 4,
                            sk.Paint(AntiAlias=True, Color=alpha(WHITE, a * ra)))
        c.restore()
    # Cléo écrit à nouveau
    da = eo(ph(t, t0 + 2.0, t0 + 2.2))
    if da > 0:
        c.drawRoundRect(sk.Rect.MakeXYWH(160, 690, 150, 80), 40, 40,
                        sk.Paint(AntiAlias=True, Color=alpha(0xFFEDE9FE, a * da)))
        for j in range(3):
            bob = 6 * math.sin(t * 10 - j * 0.9)
            disk(c, 205 + j * 30, 730 + bob, 9, VIOLET, a * da, shadow=False)
    # barre de progression des questions
    prog = cl((t - t0) / 3.0)
    c.drawRoundRect(sk.Rect.MakeXYWH(50, h - 150, w - 136, 14), 7, 7, sk.Paint(AntiAlias=True, Color=alpha(0xFFE2E8F0, a)))
    gp = sk.Paint(AntiAlias=True)
    gp.setShader(sk.GradientShader.MakeLinear([(50, 0), (w - 86, 0)], [LEAF1, CYAN]))
    gp.setAlphaf(a)
    c.drawRoundRect(sk.Rect.MakeXYWH(50, h - 150, (w - 136) * (0.12 + 0.3 * prog), 14), 7, 7, gp)
    F.text_l(c, "Question 1 / 8", 50, h - 100, 26, 500, GRAY, a)
    c.restore()
    c.restore()
    return w, h


WHEEL = ["Parle-moi de toi", "Pourquoi ce poste ?", "Tes qualités ?", "Un exemple concret ?",
         "Ton plus gros défi ?", "Pourquoi l'alternance ?", "Tes questions ?", "Tes défauts ?",
         "Où te vois-tu ?"]


def wheel(c, t, t0, cy=1080):
    """Roue de questions en 3D qui tourne d'un cran sur chaque temps ; la carte de face est cochée."""
    k = (t - t0) / BEAT
    steps = cl(k - 0.5, 0, 6.0)
    whole = math.floor(steps)
    rot = whole + eo5(steps - whole) + 0.06 * math.sin(t * 2)
    R = 470
    items = []
    for i, q in enumerate(WHEEL):
        ang = (i - rot) * 0.62
        z = math.cos(ang)
        if z < 0.05:
            continue
        items.append((z, i, q, ang))
    for z, i, q, ang in sorted(items):
        y = cy + R * math.sin(ang)
        s = 0.62 + 0.38 * z
        a = cl((z - 0.05) / 0.5)
        front = math.exp(-((ang / 0.25) ** 2))
        c.save()
        c.translate(540, y)
        c.scale(s, s * (0.55 + 0.45 * z))
        w, h = 860, 150
        rect = sk.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
        c.drawRoundRect(rect, 40, 40, sk.Paint(AntiAlias=True, Color=alpha(mix(0xFF26326E, WHITE, front), a)))
        if front > 0.3:
            gp = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=6)
            gp.setShader(sk.GradientShader.MakeLinear([(-w / 2, 0), (w / 2, 0)], [INDIGO, VIOLET, PINK]))
            gp.setAlphaf(a * front)
            c.drawRoundRect(rect, 40, 40, gp)
        col = F.mixc(WHITE, NAVY, front)
        disk(c, -w / 2 + 80, 0, 42, F.mixc(VIOLET, LEAF1, front), a, shadow=False)
        if front > 0.5 and i < whole + 1:
            tick(c, -w / 2 + 80, 0, 46, eo(ph(front, 0.5, 0.95)))
        else:
            text_c(c, str(i + 1), -w / 2 + 80, 0, 40, 800, WHITE, a)
        F.text_l(c, q, -w / 2 + 150, 0, 52, 700, col, a)
        c.restore()


def avatar(c, t, cw, ch):
    """Pastille de Cléo à n'importe quelle taille (même cadrage que la grande pastille)."""
    r = ch / 2
    disk(c, 0, 0, r + 4, WHITE, shadow=True)
    p = sk.Paint(AntiAlias=True)
    p.setShader(sk.GradientShader.MakeLinear([(0, -r), (0, r)], [0xFFFDE68A, 0xFFF9A8D4]))
    c.drawCircle(0, 0, r, p)
    im = img("presente", int(520 * r / 95))
    c.save()
    c.clipPath(sk.Path().addCircle(0, 0, r))
    c.rotate(5 * math.sin(t * 4))
    c.drawImage(im, -im.width() / 2 + 10 * r / 95, -r * 0.92, F.SAMP)
    c.restore()


def mix(c1, c2, p):
    return F.mixc(c1, c2, p)


def report(c, t, t0, cx, top, a=1.0):
    w, h = 880, 860
    x = cx - w / 2
    F.card_body(c, sk.Rect.MakeXYWH(x, top, w, h), 54, a)
    c.save()
    c.translate(x + 90, top + 100)
    avatar(c, t, 104, 104)
    c.restore()
    F.text_l(c, "Ton rapport d'entretien", x + 170, top + 80, 46, 800, NAVY, a)
    F.text_l(c, "Analyse par Cléo", x + 170, top + 128, 30, 500, GRAY, a)
    rows = [("Clarté", 0.84, LEAF1), ("Assurance", 0.62, VIOLET), ("Exemples", 0.9, CYAN)]
    for j, (lbl, v, col) in enumerate(rows):
        y = top + 250 + j * 130
        p = eo(ph(t, t0 + beat(1 + j), t0 + beat(1 + j) + 0.5))
        F.text_l(c, lbl, x + 60, y, 38, 600, NAVY, a)
        c.drawRoundRect(sk.Rect.MakeXYWH(x + 60, y + 36, w - 120, 22), 11, 11,
                        sk.Paint(AntiAlias=True, Color=alpha(0xFFE2E8F0, a)))
        c.drawRoundRect(sk.Rect.MakeXYWH(x + 60, y + 36, (w - 120) * v * p, 22), 11, 11,
                        sk.Paint(AntiAlias=True, Color=alpha(col, a)))
        if p > 0.02:
            disk(c, x + 60 + (w - 120) * v * p, y + 47, 18, col, a)
    F.text_l(c, "Conseils de Cléo", x + 60, top + 655, 34, 700, NAVY, a)
    tips = [("Donne un exemple concret", LEAF1), ("Ralentis ton débit", PINK)]
    xx = x + 60
    for j, (tip, col) in enumerate(tips):
        p = back(ph(t, t0 + beat(4.5 + j), t0 + beat(4.5 + j) + 0.35), 2.2)
        if p <= 0:
            continue
        f = font(600, 30)
        tw = f.measureText(tip) + 70
        c.save()
        c.translate(xx + tw / 2, top + 740)
        c.scale(p, p)
        c.drawRoundRect(sk.Rect.MakeXYWH(-tw / 2, -34, tw, 68), 34, 34, sk.Paint(AntiAlias=True, Color=alpha(col, 0.16 * a)))
        disk(c, -tw / 2 + 30, 0, 9, col, a, shadow=False)
        F.text_l(c, tip, -tw / 2 + 50, 0, 30, 600, NAVY, a)
        c.restore()
        xx += tw + 20


def doc(c, x, y, rot, s, label, col, a=1.0):
    if s <= 0.01:
        return
    w, h = 400, 540
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    F.card_body(c, sk.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 36, a, shadow=1.6)
    disk(c, -w / 2 + 80, -h / 2 + 90, 44, col, a, shadow=False)
    lp = sk.Paint(AntiAlias=True, Color=alpha(NAVY, a))
    c.drawRoundRect(sk.Rect.MakeXYWH(-w / 2 + 145, -h / 2 + 62, 180, 20), 10, 10, lp)
    c.drawRoundRect(sk.Rect.MakeXYWH(-w / 2 + 145, -h / 2 + 98, 120, 16), 8, 8,
                    sk.Paint(AntiAlias=True, Color=alpha(GRAY, 0.6 * a)))
    for j in range(7):
        ww = [300, 260, 320, 200, 290, 240, 150][j]
        c.drawRoundRect(sk.Rect.MakeXYWH(-w / 2 + 40, -h / 2 + 190 + j * 40, ww, 14), 7, 7,
                        sk.Paint(AntiAlias=True, Color=alpha(col if j in (0, 4) else 0xFFE2E8F0, a)))
    c.drawRoundRect(sk.Rect.MakeXYWH(-w / 2 + 40, h / 2 - 70, 140, 44), 22, 22, sk.Paint(AntiAlias=True, Color=alpha(col, a)))
    text_c(c, label, -w / 2 + 110, h / 2 - 48, 26, 700, WHITE, a)
    disk(c, w / 2 - 60, -h / 2 + 60, 30, LEAF1, a, shadow=False)
    tick(c, w / 2 - 60, -h / 2 + 60, 30, 1.0)
    c.restore()


RNG = np.random.default_rng(11)
SPARK = [(RNG.uniform(0, 2 * math.pi), RNG.uniform(500, 1100), RNG.uniform(6, 16),
          [LEAF1, VIOLET, CYAN, PINK, INDIGO, LEAF2][k % 6]) for k in range(40)]
CONF = [(RNG.uniform(-1, 1), RNG.uniform(-1.4, -0.6), RNG.uniform(12, 26),
         [INDIGO, VIOLET, PINK, CYAN, LEAF1, RED][k % 6], RNG.uniform(0, 6.28)) for k in range(60)]
STARS = [(RNG.uniform(0, W), RNG.uniform(0, H), RNG.uniform(1.5, 4), RNG.uniform(0, 6.28)) for _ in range(70)]


def burst(c, t, t0, cx, cy, a=1.0):
    u = ph(t, t0, t0 + 0.9)
    if u <= 0 or u >= 1:
        return
    for ang, dist, r, col in SPARK:
        d = dist * eo(u)
        disk(c, cx + math.cos(ang) * d, cy + math.sin(ang) * d, r * (1 - u), col, a * (1 - u), shadow=False)
    ring(c, cx, cy, 120 + 900 * eo(u), 16 * (1 - u) + 1, VIOLET, 0.6 * (1 - u) * a)
    ring(c, cx, cy, 80 + 600 * eo(ph(t, t0 + 0.06, t0 + 0.8)), 10 * (1 - u) + 1, PINK, 0.5 * (1 - u) * a)


def confetti(c, t, t0, a=1.0):
    u = t - t0
    if u <= 0:
        return
    for x0, vy, s, col, ph0 in CONF:
        x = 540 + x0 * 520 + 40 * math.sin(u * 3 + ph0)
        y = 1000 + vy * 1500 * u + 0.5 * 1900 * u * u
        if y > H + 50:
            continue
        c.save()
        c.translate(x, y)
        c.rotate(math.degrees(ph0 + u * 6))
        c.scale(1, abs(math.cos(u * 8 + ph0)) + 0.15)
        c.drawRect(sk.Rect.MakeXYWH(-s / 2, -s / 4, s, s / 2), sk.Paint(AntiAlias=True, Color=alpha(col, a)))
        c.restore()


def logo(c, t, t_in, y=880):
    push = 1 + 0.08 * ph(t, t_in + 0.3, t_in + 3.2)
    c.save()
    c.translate(540, y)
    c.scale(push, push)
    c.translate(-540, -y)
    gap = 128 * eo5(ph(t, t_in, t_in + 0.45)) + 22 * ph(t, t_in + 0.3, t_in + 3.2)
    f = font(800, 112)
    w1 = f.measureText("Clé")
    m = f.getMetrics()
    base = y + (-m.fAscent - m.fDescent) / 2 * 0.86
    a = eo(ph(t, t_in + 0.05, t_in + 0.4))
    p = sk.Paint(AntiAlias=True, Color=alpha(WHITE, a))
    c.drawString("Clé", 540 - gap - w1 + 30, base, f, p)
    c.drawString("Avenir", 540 + gap - 30, base, f, p)
    cs = back(ph(t, t_in - 0.05, t_in + 0.3), 2.0) * (1 + 0.06 * pulse(t, 8))
    c.save()
    c.translate(540, y)
    c.scale(cs, cs)
    c.rotate(8 * math.sin(t * 2.2))
    chip_tree(c, t, 136, 136)
    c.restore()
    c.restore()


def whip(t, at, dur=0.22, dist=1500):
    if at - dur <= t < at:
        return -dist * ph(t, at - dur, at) ** 3
    if at <= t < at + dur:
        return dist * (1 - eo5(ph(t, at, at + dur)))
    return 0.0


# =====================================================================
def scene(t, i=None):
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    dark = False

    # ----- 0-2 · le trac (nuit, cœur qui bat) -----
    if t < B[3]:
        dark = True
        c.clear(0xFF0A1030)
        hp = pulse(t, 6)
        g = sk.Paint()
        rr = 980 * (1 + 0.05 * hp)
        red = ph(t, B[1], B[3])
        g.setShader(sk.GradientShader.MakeRadial((540, 980), rr, [alpha(F.mixc(0xFF2A2F8A, 0xFF7A1035, red), 0.9 + 0.1 * hp),
                                                                 alpha(0xFF0A1030, 0)]))
        c.drawRect(sk.Rect.MakeWH(W, H), g)
        # caméra : poussée lente qui s'accélère vers le drop
        z = 1 + 0.04 * ph(t, 0, B[2]) + 0.12 * ei(ph(t, B[2], B[3]))
        c.save()
        c.translate(540, 960)
        c.scale(z, z)
        c.translate(-540, -960)
        # anneaux de pouls
        for k in range(3):
            u = ((t / BEAT) - k / 3) % 1.0
            ring(c, 540, 980, 200 + 700 * eo(u), 6, PINK, 0.22 * (1 - u))
        # implosion vers le drop
        imp = ei(ph(t, B[3] - 0.32, B[3]))
        ecg(c, t, 1560, 120 * (1 + 0.3 * hp), 1.6 + 1.2 * ph(t, 0, B[3]), F.mixc(PINK, RED, red),
            a=1 - imp)
        ny = lerp(-260, 380, eo5(ph(t, -0.12, 0.32)))
        if t >= B[2] - 0.2:
            ny -= 700 * ei(ph(t, B[2] - 0.2, B[2] + 0.05))
        notif(c, t, ny, 1.0)
        if t < B[1]:
            out = 0.0
            row(c, t, [("w", ("Entretien", 150, 900, WHITE), beat(1))], 880)
            row(c, t, [("w", ("demain.", 150, 900, WHITE), beat(2), "grad")], 1060)
        elif t < B[2]:
            jx = 0.0
            gl = glitch(t)
            if gl > 0:
                jx = 26 * gl * math.sin(math.floor(t * 30) * 2.3)
            c.save()
            c.translate(jx, whip(t, B[2], 0.2, 1400) * 0)
            out = ei(ph(t, B[2] - 0.18, B[2]))
            c.translate(0, -900 * out)
            row(c, t, [("w", ("Et", 120, 500, WHITE), B[1]), ("w", ("si", 120, 500, WHITE), B[1] + beat(1))], 860)
            row(c, t, [("w", ("je bloque ?", 150, 900, 0xFFFF6B7A), B[1] + beat(2))], 1040)
            c.restore()
        else:
            for k, (q, x, y, tl) in enumerate(QUESTIONS):
                t_in = B[2] + k * BEAT / 2
                s = back(ph(t, t_in, t_in + 0.3), 2.4)
                if s <= 0:
                    continue
                bob = 10 * math.sin(t * 3 + k)
                xx = lerp(x, 540, imp)
                yy = lerp(y + bob, 980, imp)
                bubble(c, xx, yy, q, s * (1 - imp) * (1 + 0.04 * hp), 1 - imp, size=50, tail=tl)
        c.restore()

    # ----- 3-4 · drop : entraîne-toi avec Cléo, simulateur -----
    elif t < B[5]:
        bg_fill(c, "white", t)
        burst(c, t, B[3], 540, 1000)
        dive = ei(ph(t, B[5] - 0.34, B[5]))
        c.save()
        if dive > 0:   # plongée dans l'écran du téléphone
            sc = 1 + 5 * dive
            c.translate(600, 1000)
            c.scale(sc, sc)
            c.translate(-600, -1000)
        if t < B[4]:
            s = back(ph(t, B[3], B[3] + 0.42), 1.8)
            cleo(c, "presente", 540, 1500 + 10 * math.sin(t * 3), 760, scale=s)
            row(c, t, [("w", ("Entraîne-toi", 136, 900, NAVY), B[3] + 0.02)], 380)
            row(c, t, [("w", ("avec", 110, 500, NAVY), B[3] + beat(1)),
                       ("w", ("Cléo", 136, 900, NAVY), B[3] + beat(1.5), "grad")], 540)
        else:
            u = eo5(ph(t, B[4] - 0.12, B[4] + 0.3))
            # Cléo glisse en bas à gauche pendant que le téléphone monte
            cleo(c, "ordinateur", lerp(540, 200, u), lerp(1500, 1840, u), 760, scale=lerp(1, 0.55, u))
            phone(c, t, 600, lerp(2000, 470, u), 1.0, t0=B[4])
            a2 = 1 - eo(ph(t, B[4] - 0.15, B[4]))
            if a2 > 0:
                c.save()
                c.translate(0, -200 * (1 - a2))
                row(c, t, [("w", ("Entraîne-toi", 136, 900, NAVY), B[3] + 0.02)], 380)
                c.restore()
            row(c, t, [("w", ("Simule", 96, 500, NAVY), B[4]),
                       ("w", ("l'entretien", 106, 900, NAVY), B[4] + beat(0.5), "grad")], 300)
        c.restore()
        if dive > 0:
            cv = sk.Paint(AntiAlias=True, Color=alpha(0xFF0F1A3D, ei(ph(dive, 0.45, 1))))
            c.drawRect(sk.Rect.MakeWH(W, H), cv)

    # ----- 5-6 · les vraies questions (roue 3D) -----
    elif t < B[7]:
        dark = True
        bg_fill(c, "navy", t)
        dx = whip(t, B[7], 0.22, 1300)
        c.save()
        c.translate(dx, 0)
        z = 1 + 0.05 * ph(t, B[5], B[7])
        c.translate(540, 960)
        c.scale(z, z)
        c.translate(-540, -960)
        row(c, t, [("w", ("Les", 104, 500, WHITE), B[5] + 0.02), ("w", ("vraies", 104, 500, WHITE), B[5] + beat(0.5))], 330)
        row(c, t, [("w", ("questions", 150, 900, WHITE), B[5] + beat(1), "grad")], 480)
        wheel(c, t, B[5])
        c.restore()

    # ----- 7-8 · rapport détaillé -----
    elif t < B[9]:
        bg_fill(c, "white", t)
        dx = whip(t, B[7], 0.22, 1300) if t < B[7] + 0.3 else 0
        dy = whip(t, B[9], 0.2, 1700)
        c.save()
        c.translate(dx, dy)
        row(c, t, [("w", ("Un", 110, 500, NAVY), B[7] + 0.02), ("w", ("rapport", 110, 500, NAVY), B[7] + beat(0.5))], 330)
        row(c, t, [("w", ("détaillé", 160, 900, NAVY), B[7] + beat(1), "grad")], 480)
        up = eo5(ph(t, B[7] + 0.1, B[7] + 0.55))
        tilt = 2 * math.sin(t * 1.6)
        c.save()
        c.translate(540, 1080)
        c.rotate(tilt)
        c.translate(-540, -1080)
        report(c, t, B[7], 540, lerp(1950, 640, up))
        c.restore()
        cleo(c, "celebre", 900, 1880, 360, scale=back(ph(t, B[8] + beat(2), B[8] + beat(2) + 0.4), 2), rot=6 * math.sin(t * 3))
        c.restore()

    # ----- 9 · CV et lettre -----
    elif t < B[10]:
        bg_fill(c, "pink", t)
        dy = -whip(t, B[9], 0.2, 1700) * -1 if t < B[9] + 0.25 else 0
        dy2 = whip(t, B[10], 0.2, 1700)
        c.save()
        c.translate(0, dy + dy2)
        row(c, t, [("w", ("CV", 150, 900, WHITE), B[9] + 0.02), ("w", ("+", 120, 500, WHITE), B[9] + beat(0.5)),
                   ("w", ("lettre,", 150, 900, WHITE), B[9] + beat(1))], 340)
        row(c, t, [("w", ("prêts.", 130, 500, WHITE), B[9] + beat(2))], 500)
        for j, (rot, lab, col, dx) in enumerate(((-13, "CV", VIOLET, -190), (12, "Lettre", PINK, 190))):
            p = eo5(ph(t, B[9] + beat(0.5 + j), B[9] + beat(0.5 + j) + 0.4))
            doc(c, 540 + dx * p, lerp(1950, 1150, p) + 12 * math.sin(t * 2 + j), rot * p + 3 * math.sin(t * 1.5 + j),
                1.0, lab, col)
        c.restore()

    # ----- 10 · la veille à 23h -----
    elif t < B[11]:
        dark = True
        c.clear(0xFF070B24)
        for x, y, r, p0 in STARS:
            disk(c, x, (y + t * 20) % H, r, WHITE, 0.25 + 0.25 * math.sin(t * 3 + p0), shadow=False)
        dy = -whip(t, B[10], 0.2, 1700) * -1 if t < B[10] + 0.25 else 0
        c.save()
        c.translate(0, dy)
        z = 1 + 0.06 * ph(t, B[10], B[11])
        c.translate(540, 960)
        c.scale(z, z)
        c.translate(-540, -960)
        row(c, t, [("w", ("La", 104, 500, WHITE), B[10] + 0.02), ("w", ("veille,", 104, 500, WHITE), B[10] + beat(0.5))], 600)
        a = eo(ph(t, B[10] + beat(0.5), B[10] + beat(1)))
        colon = 0.35 + 0.65 * (math.cos(t * math.pi * 2 / BEAT) > 0)
        f = font(800, 240)
        hw = f.measureText("23")
        cw = f.measureText(":")
        tot = hw * 2 + cw
        x0 = 540 - tot / 2
        m = f.getMetrics()
        base = 860 + (-m.fAscent - m.fDescent) / 2 * 0.86
        gp = sk.Paint(AntiAlias=True)
        gp.setShader(F.shader_h(x0, x0 + tot, [CYAN, VIOLET, PINK]))
        gp.setAlphaf(a)
        rise = (1 - a) * 80
        c.drawString("23", x0, base + rise, f, gp)
        gp2 = sk.Paint(AntiAlias=True, Color=alpha(WHITE, a * colon))
        c.drawString(":", x0 + hw, base + rise - 14, f, gp2)
        c.drawString("00", x0 + hw + cw, base + rise, f, gp)
        row(c, t, [("chip", (170, 170, chip_cleo), B[10] + beat(2)),
                   ("w", ("répond.", 130, 900, WHITE), B[10] + beat(2.5))], 1140, gap=34)
        c.restore()
        # iris violet qui ouvre le plan suivant
        ir = ei(ph(t, B[11] - 0.3, B[11]))
        if ir > 0:
            p = sk.Paint(AntiAlias=True)
            p.setShader(sk.GradientShader.MakeLinear([(0, 0), (W * .4, H)], [INDIGO, VIOLET]))
            c.drawCircle(540, 1140, 1300 * ir, p)

    # ----- 11 · le jour J, tu gères (le cœur se calme) -----
    elif t < B[12]:
        bg_fill(c, "violet", t)
        z = 1 + 0.05 * ph(t, B[11], B[12])
        c.save()
        c.translate(540, 960)
        c.scale(z, z)
        c.translate(-540, -960)
        row(c, t, [("w", ("Le", 110, 500, WHITE), B[11] + 0.02), ("w", ("jour J,", 110, 500, WHITE), B[11] + beat(0.5))], 700)
        row(c, t, [("w", ("tu gères.", 170, 900, WHITE), B[11] + beat(1))], 880)
        draw = eo(ph(t, B[11], B[11] + beat(2.2)))
        ecg(c, t, 1260, 110, 0.5, WHITE, a=0.95, calm=1.0, x0=60, x1=60 + 780 * draw, width=9)
        tq = ph(t, B[11] + beat(2.2), B[11] + beat(2.2) + 0.3)
        s = back(tq, 2.4)
        if s > 0:
            disk(c, 900, 1260, 70 * s, LEAF1)
            tick(c, 900, 1260, 70 * s, eo(ph(t, B[11] + beat(2.4), B[11] + beat(3.1))))
            ring(c, 900, 1260, 70 + 120 * eo(tq), 6, WHITE, 0.5 * (1 - tq))
        c.restore()

    # ----- 12-13 · 100 % gratuit -----
    elif t < B[14]:
        bg_fill(c, "white", t)
        confetti(c, t, B[12])
        dy = whip(t, B[14], 0.22, 1700)
        c.save()
        c.translate(0, dy)
        z = 1 + 0.05 * ph(t, B[12], B[14])
        c.translate(540, 960)
        c.scale(z, z)
        c.translate(-540, -960)
        row(c, t, [("w", ("Et", 104, 500, GRAY), B[12] + 0.02), ("w", ("c'est", 104, 500, GRAY), B[12] + beat(0.5))], 520)
        row(c, t, [("w", ("100 %", 260, 900, NAVY), B[12] + beat(1), "grad")], 700)
        row(c, t, [("w", ("gratuit", 190, 900, NAVY), B[12] + beat(2))], 950)
        pa = back(ph(t, B[13], B[13] + 0.4), 1.8)
        if pa > 0:
            c.save()
            c.translate(540, 1110)
            c.scale(pa, pa)
            pp = sk.Paint(AntiAlias=True)
            pp.setShader(F.shader_h(-330, 330, [INDIGO, VIOLET, PINK]))
            c.drawRoundRect(sk.Rect.MakeLTRB(-330, -52, 330, 52), 52, 52, pp)
            text_c(c, "Sans carte bancaire", 0, 0, 46, 700, WHITE)
            c.restore()
        cleo(c, "celebre", 540, 1830 - 40 * abs(math.sin((t - B[12]) * math.pi / BEAT / 2)), 560,
             scale=back(ph(t, B[12] + beat(2.5), B[12] + beat(2.5) + 0.4), 2.0))
        c.restore()

    # ----- 14-15 · signature -----
    else:
        bg_fill(c, "violet", t)
        c.save()
        c.translate(0, -whip(t, B[14], 0.22, 1700) * -1 if t < B[14] + 0.25 else 0)
        row(c, t, [("w", ("Arrive", 96, 500, WHITE), B[14] + beat(0.5)), ("w", ("prêt·e.", 96, 800, WHITE), B[14] + beat(1))], 560)
        logo(c, t, B[14], y=860)
        pa = back(ph(t, B[14] + beat(2), B[14] + beat(2) + 0.35), 1.7)
        if pa > 0:
            c.save()
            c.translate(540, 1060)
            c.scale(pa, pa)
            c.drawRoundRect(sk.Rect.MakeLTRB(-240, -48, 240, 48), 48, 48, sk.Paint(AntiAlias=True, Color=alpha(WHITE, .18)))
            text_c(c, "cleavenir.com", 0, 0, 48, 600, WHITE)
            c.restore()
        cleo(c, "bienvenue", 540, 1760 + 8 * math.sin(t * 2.5), 520,
             scale=back(ph(t, B[15], B[15] + 0.45), 1.8))
        c.restore()

    rgb = surf.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)[:, :, :3]
    rgb = rgb.astype(np.float32)
    if dark:
        rgb *= VIG
    g = glitch(t)
    if g > 0.02:
        rgb = chroma(rgb, 22 * g)
    fl = flash(t)
    if fl > 0:
        rgb = rgb + (255 - rgb) * fl
    return np.clip(rgb, 0, 255).astype(np.uint8)


CUTS = [B[3], B[5], B[7], B[9], B[10], B[11], B[12], B[14]]


def samples(t):
    near = min(abs(t - b) for b in CUTS)
    if near < 0.26:
        return 5
    if B[3] - 0.35 < t < B[3]:
        return 5
    return 1


# ---------- son ----------
SFX = dict(F.SFX)
for k in ("heart", "riser", "boom", "glitch"):
    SFX[k] = A / f"sfx-{k}.wav"


def cue(name, t, db=-6, pan=0.0, action="", onset=None):
    f = SFX[name]
    dur = float(sp.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(f)]))
    on = F.onset_ms(f) if onset is None else onset
    return st.Cue(str(f), round(t * FPS), on, 0.0, dur - 0.01, db, action, pan)


def cues():
    out = []
    for k in range(int(B[3] / BEAT)):
        if k % 2 == 0:
            out.append(cue("heart", k * BEAT, -9 + 3 * (k / 8), 0, "battement"))
    out.append(cue("bubble", 0.12, -12, 0, "notification"))
    for k in range(4):
        out.append(cue("glitch", GLITCH_AT[k], -13, 0, "glitch"))
    for k, (q, x, y, tl) in enumerate(QUESTIONS):
        out.append(cue("bubble", B[2] + k * BEAT / 2 + 0.04, -14, (x - 540) / 600, f"question {k + 1}"))
    out.append(cue("riser", B[3], -9, 0, "montée vers le drop", onset=2450))
    out.append(cue("boom", B[3], -6, 0, "drop"))
    out.append(cue("whoosh", B[4] - 0.16, -13, 0, "téléphone"))
    out.append(cue("click", B[4] + 1.15, -16, 0.2, "réponse"))
    out.append(cue("whoosh", B[5] - 0.2, -10, 0, "plongée écran"))
    for k in range(6):
        out.append(cue("click", B[5] + beat(k + 0.5) + 0.2, -15, 0, f"roue {k + 1}"))
    out.append(cue("whoosh", B[7] - 0.16, -11, 0, "fouet"))
    for j in range(3):
        out.append(cue("scan", B[7] + beat(1 + j), -18, 0, "barre"))
    out.append(cue("bubble", B[7] + beat(4.5), -13, -0.2, "conseil"))
    out.append(cue("bubble", B[7] + beat(5.5), -13, 0.2, "conseil"))
    out.append(cue("whoosh", B[9] - 0.16, -11, 0, "fouet"))
    out.append(cue("snap", B[9] + beat(0.5) + 0.12, -11, -0.3, "CV"))
    out.append(cue("snap", B[9] + beat(1.5) + 0.12, -11, 0.3, "lettre"))
    out.append(cue("whoosh", B[10] - 0.16, -11, 0, "fouet"))
    out.append(cue("bubble", B[10] + beat(2) + 0.05, -10, 0, "Cléo répond"))
    out.append(cue("whoosh", B[11] - 0.25, -12, 0, "iris"))
    out.append(cue("ting", B[11] + beat(2.4), -11, 0.3, "coche"))
    out.append(cue("success", B[12] + beat(1), -10, 0, "100 %"))
    out.append(cue("snap", B[13], -12, 0, "sans carte bancaire"))
    out.append(cue("whoosh", B[14] - 0.16, -11, 0, "vers signature"))
    out.append(cue("ting", B[14] + beat(2), -12, 0, "cleavenir.com"))
    return out


MUSIC = A / "music-pixabay-sport.mp3"


def score():
    # 12 premières mesures de la piste (intro 3 mesures, drop sur B[3] = Cléo),
    # puis saut à la mesure 20 (partie finale) : la vraie fin du morceau sert de fin au film.
    f2 = round(B[12] * FPS)
    return st.music_cut(str(MUSIC), [(0, SRC0), (f2, SRC0 + 20 * BAR)], DUR, FPS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--finish", action="store_true")
    ap.add_argument("--picture", default=str(OUT / "picture3.mp4"))
    ap.add_argument("--output", default=str(OUT / "cleavenir-entretien-9x16.mp4"))
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.stills:
        import cv2 as cv
        for s in a.stills.split(","):
            cv.imwrite(str(OUT / f"s3_{float(s):05.2f}.png"), cv.cvtColor(scene(float(s)), cv.COLOR_RGB2BGR))
        print("ok")
    if a.render:
        st.render(scene, a.picture, DUR, width=W, height=H, fps=FPS, samples=samples, shutter=0.5,
                  threads=4, cuts=[round(b * FPS) for b in CUTS])
    if a.finish:
        st.finish(a.picture, a.output, DUR, FPS, score(), cues(), fade=0.5, lufs=-14.5,
                  log=str(OUT / "cues3.json"))
        print(a.output)


if __name__ == "__main__":
    main()
