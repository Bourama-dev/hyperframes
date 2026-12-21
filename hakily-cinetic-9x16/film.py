"""Hakily · « 21h47 » 9:16 (1080x1920, 60 i/s, 25 s), Cinetic v3 (Skia + stage.py).

Nouvelle douleur, cible artisans / TPE : la journée est finie, mais le soir on recopie les
demandes, on relance, on ressaisit le planning, copier-coller, tous les soirs. Le drop de la
musique libère : Hakily automatise le répétitif, relie les outils déjà utilisés, le suivi des
demandes reste à jour (SMS récapitulatif), sur mesure, appel découverte 30 min gratuit.

Grammaire visuelle (règles de ../outils-video/) :
  - tout est calé sur la grille de la musique (85 BPM, 1 temps = 0,706 s, drop sur 8 temps),
  - chaque changement de plan est un geste (fouet + flou de mouvement, implosion + flash, iris, plongée),
  - caméra jamais secouée, rien d'immobile (poussée lente, flottement),
  - boosters : sol synthwave néon, aberration chromatique sur les glitchs, flash au drop,
    éclats, impulsions qui courent sur les câbles, flou de mouvement sur les coupes.

    /opt/cinetic/bin/python film.py --stills 0.8,2.2,3.6,5.0,6.4,8.6,11.0,13.6,16.8,19.4,21.5,24.0
    /opt/cinetic/bin/python film.py --render --finish   (supprimer out/cues.json et le master avant de refaire)
"""
import argparse
import math
import os
import subprocess as sp
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk

HERE = Path(__file__).resolve().parent
A = HERE / "assets"
OUT = HERE / "out"
CINETIC = Path(os.environ.get(
    "CINETIC_SCRIPTS",
    "/root/.claude/plugins/cache/cinetic/cinetic/3.0.0/skills/cinetic-studio/scripts"))
sys.path.insert(0, str(CINETIC))
import stage as st  # noqa: E402

W, H, FPS = 1080, 1920, 60
P = 0.7062                      # un temps de la piste (85 BPM), mesuré sur les coups
DROP_SRC = 12.05                # drop de la piste source
DUR = 25.0


def b(n):
    """Temps n du film (le drop tombe sur b(8))."""
    return n * P


# ---------- charte Hakily (CSS de hakily.fr) ----------
INK = 0xFF0A1430
INK2 = 0xFF060B1F
PAPER = 0xFFF6F9FF
MIST = 0xFF4A5577
SOFT = 0xFF8790AD
BLUE = 0xFF3366FF
BLUE2 = 0xFF2F80FF
SKY = 0xFF0E9FE0
MID = 0xFF1597F0
CYAN = 0xFF14C8E6
RED = 0xFFE5484D
WHITE = 0xFFFFFFFF
GRAD = [BLUE, MID, CYAN]
GRAD2 = [0xFF2A5BFF, MID, 0xFF0FBAD8]


# ---------- temps ----------
def cl(x, a=0.0, c=1.0):
    return a if x < a else c if x > c else x


def ph(t, a, c):
    return cl((t - a) / (c - a))


def eo(x):
    x = cl(x)
    return 1 - (1 - x) ** 3


def eo5(x):
    x = cl(x)
    return 1 - (1 - x) ** 5


def ei(x):
    x = cl(x)
    return x * x * x


def eio(x):
    x = cl(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def back(x, s=1.9):
    x = cl(x) - 1
    return 1 + x * x * ((s + 1) * x + s)


def lerp(a, c, p):
    return a + (c - a) * p


def mixc(c1, c2, p):
    p = cl(p)
    out = 0xFF000000
    for sh in (16, 8, 0):
        x, y = (c1 >> sh) & 255, (c2 >> sh) & 255
        out |= int(round(x + (y - x) * p)) << sh
    return out


def alpha(c, a):
    return (int(cl(a) * 255) << 24) | (c & 0xFFFFFF)


def pulse(t, k=7.0, per=P):
    return math.exp(-((t % per) / per) * k)


def whip(t, at, dur=0.22, dist=1500):
    if at - dur <= t < at:
        return -dist * ph(t, at - dur, at) ** 3
    if at <= t < at + dur:
        return dist * (1 - eo5(ph(t, at, at + dur)))
    return 0.0


# ---------- ressources ----------
@lru_cache(None)
def font(weight, size, fam="Lexend"):
    tf = sk.Typeface.MakeFromFile(str(A / f"{fam}.ttf"))
    pos = sk.FontArguments.VariationPosition
    coords = pos.Coordinates([pos.Coordinate(int.from_bytes(b"wght", "big"), float(weight))])
    tf = tf.makeClone(sk.FontArguments().setVariationDesignPosition(pos(coords)))
    f = sk.Font(tf, size)
    f.setSubpixel(True)
    f.setEdging(sk.Font.Edging.kAntiAlias)
    return f


@lru_cache(None)
def img(name, height):
    im = sk.Image.open(str(A / name))
    w = round(im.width() * height / im.height())
    surf = sk.Surface(w, height)
    c = surf.getCanvas()
    c.clear(0)
    c.drawImageRect(im, sk.Rect.MakeWH(w, height), sk.SamplingOptions(sk.CubicResampler.Mitchell()))
    return surf.makeImageSnapshot()


SAMP = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kNone)


def owl(c, cx, bottom, height, scale=1.0, rot=0.0, a=1.0):
    if a <= 0 or scale <= 0.001:
        return
    im = img("hakily-owl.png", height)
    c.save()
    c.translate(cx, bottom)
    c.rotate(rot)
    c.scale(scale, scale)
    sh = sk.Paint(AntiAlias=True, Color=alpha(0xFF0A1430, 0.18 * a),
                  MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 16))
    c.drawOval(sk.Rect.MakeXYWH(-im.width() * 0.32, -24, im.width() * 0.64, 44), sh)
    p = sk.Paint(AntiAlias=True)
    p.setAlphaf(cl(a))
    c.drawImage(im, -im.width() / 2, -im.height(), SAMP, p)
    c.restore()


def shader_h(x0, x1, cols):
    return sk.GradientShader.MakeLinear([(x0, 0), (x1, 0)], cols)


# ---------- texte ----------
def fit(text, weight, size, maxw, fam="Lexend"):
    f = font(weight, size, fam)
    w = f.measureText(text)
    if w > maxw:
        f = font(weight, round(size * maxw / w, 1), fam)
    return f


def text_c(c, text, x, y, size, weight=700, color=INK, a=1.0, grad=None, maxw=980, fam="Lexend"):
    if a <= 0.002:
        return
    f = fit(text, weight, size, maxw, fam)
    w = f.measureText(text)
    m = f.getMetrics()
    base = y + (-m.fAscent - m.fDescent) / 2 * 0.86
    paint = sk.Paint(AntiAlias=True)
    if grad:
        paint.setShader(shader_h(x - w / 2, x + w / 2, grad))
        paint.setAlphaf(cl(a))
    else:
        paint.setColor(alpha(color, a))
    c.drawString(text, x - w / 2, base, f, paint)


def text_l(c, text, x, y, size, weight=600, color=INK, a=1.0, fam="Inter"):
    if a <= 0.002:
        return
    f = font(weight, size, fam)
    m = f.getMetrics()
    c.drawString(text, x, y + (-m.fAscent - m.fDescent) / 2 * 0.86, f,
                 sk.Paint(AntiAlias=True, Color=alpha(color, a)))


def row(c, t, items, y, gap=24, cx=W / 2):
    """Ligne de mots et de pastilles qui se recentre en douceur à chaque arrivée.
    items : ("w", (texte, taille, graisse, couleur), t_in[, "grad"]) ou ("chip", (w, h, fn), t_in)."""
    widths, prog = [], []
    for kind, pay, t_in, *rest in items:
        if kind == "w":
            p = eo5(ph(t, t_in, t_in + 0.32))
            w = font(pay[2], pay[1]).measureText(pay[0])
        else:
            p = max(0.0, back(ph(t, t_in, t_in + 0.34), 2.2))
            w = pay[0]
        widths.append(w * p)
        prog.append(p)
    total = sum(widths) + gap * max(0, sum(1 for p in prog if p > 0.01) - 1)
    x = cx - total / 2
    for (kind, pay, t_in, *rest), w, p in zip(items, widths, prog):
        if p <= 0.001:
            continue
        if kind == "w":
            text, size, weight, col = pay
            f = font(weight, size)
            m = f.getMetrics()
            base = y + (-m.fAscent - m.fDescent) / 2 * 0.86
            paint = sk.Paint(AntiAlias=True, Color=alpha(col, p))
            if rest and rest[0] == "grad":
                paint.setShader(shader_h(x, x + w, GRAD))
                paint.setAlphaf(p)
            c.save()
            c.clipRect(sk.Rect.MakeLTRB(x - 6, y - size * 1.2, x + w + 10, y + size * 1.2))
            c.drawString(text, x, base + (1 - p) * size * 0.9, f, paint)
            c.restore()
        else:
            cw, ch, fn = pay
            c.save()
            c.translate(x + w / 2, y)
            c.scale(p, p)
            fn(c, t, cw, ch)
            c.restore()
        x += w + gap


# ---------- formes ----------
def disk(c, x, y, r, color, a=1.0, shader=None, shadow=True):
    if r <= 0.5 or a <= 0:
        return
    if shadow:
        s = sk.Paint(AntiAlias=True, Color=alpha(0xFF0A1430, 0.14 * a),
                     MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, r * 0.18 + 2))
        c.drawCircle(x, y + r * 0.12, r, s)
    p = sk.Paint(AntiAlias=True, Color=alpha(color, a))
    if shader:
        p.setShader(shader)
        p.setAlphaf(cl(a))
    c.drawCircle(x, y, r, p)


def ring(c, x, y, r, width, color, a):
    if a <= 0 or r <= 0:
        return
    c.drawCircle(x, y, r, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style,
                                   StrokeWidth=width, Color=alpha(color, a)))


def tick(c, cx, cy, r, prog, color=WHITE, width=None):
    if prog <= 0:
        return
    pts = [(cx - r * 0.42, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.32), (cx + r * 0.45, cy - r * 0.3)]
    path = sk.Path()
    path.moveTo(*pts[0])
    l1 = math.dist(pts[0], pts[1])
    l2 = math.dist(pts[1], pts[2])
    d = prog * (l1 + l2)
    if d <= l1:
        q = d / l1
        path.lineTo(lerp(pts[0][0], pts[1][0], q), lerp(pts[0][1], pts[1][1], q))
    else:
        path.lineTo(*pts[1])
        q = (d - l1) / l2
        path.lineTo(lerp(pts[1][0], pts[2][0], q), lerp(pts[1][1], pts[2][1], q))
    c.drawPath(path, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style,
                              StrokeWidth=width or r * 0.2, StrokeCap=sk.Paint.kRound_Cap,
                              StrokeJoin=sk.Paint.kRound_Join, Color=color))


def card(c, rect, rad, a=1.0, fill=WHITE, shadow=1.0, stroke=True):
    if a <= 0:
        return
    if shadow > 0:
        s = sk.Paint(AntiAlias=True, Color=alpha(0xFF0A1430, 0.12 * a * shadow),
                     MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 26))
        c.drawRoundRect(rect.makeOffset(0, 18), rad, rad, s)
    c.drawRoundRect(rect, rad, rad, sk.Paint(AntiAlias=True, Color=alpha(fill, a)))
    if stroke:
        c.drawRoundRect(rect, rad, rad, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style,
                                                 StrokeWidth=2, Color=alpha(0xFF0A1430, 0.08 * a)))


def grad_paint(x0, x1, a=1.0, cols=GRAD):
    p = sk.Paint(AntiAlias=True)
    p.setShader(shader_h(x0, x1, cols))
    p.setAlphaf(cl(a))
    return p


# ---------- icônes (traits blancs dans une tuile) ----------
def icon(c, kind, x, y, s, col=WHITE, a=1.0):
    """Icône centrée en (x, y), taille s (≈ demi-côté)."""
    if a <= 0:
        return
    p = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=s * 0.13,
                 StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join, Color=alpha(col, a))
    f = sk.Paint(AntiAlias=True, Color=alpha(col, a))
    if kind == "mail":
        c.drawRoundRect(sk.Rect.MakeLTRB(x - s * .8, y - s * .55, x + s * .8, y + s * .55), s * .15, s * .15, p)
        path = sk.Path()
        path.moveTo(x - s * .7, y - s * .42)
        path.lineTo(x, y + s * .1)
        path.lineTo(x + s * .7, y - s * .42)
        c.drawPath(path, p)
    elif kind == "agenda":
        c.drawRoundRect(sk.Rect.MakeLTRB(x - s * .7, y - s * .55, x + s * .7, y + s * .7), s * .15, s * .15, p)
        c.drawLine(x - s * .7, y - s * .2, x + s * .7, y - s * .2, p)
        c.drawLine(x - s * .35, y - s * .8, x - s * .35, y - s * .45, p)
        c.drawLine(x + s * .35, y - s * .8, x + s * .35, y - s * .45, p)
        for i in range(3):
            for j in range(2):
                c.drawCircle(x - s * .38 + i * s * .38, y + s * .1 + j * s * .3, s * .07, f)
    elif kind == "table":
        c.drawRoundRect(sk.Rect.MakeLTRB(x - s * .75, y - s * .6, x + s * .75, y + s * .6), s * .12, s * .12, p)
        c.drawLine(x - s * .75, y - s * .2, x + s * .75, y - s * .2, p)
        c.drawLine(x - s * .75, y + s * .2, x + s * .75, y + s * .2, p)
        c.drawLine(x - s * .25, y - s * .6, x - s * .25, y + s * .6, p)
    elif kind == "sms":
        path = sk.Path()
        path.addRoundRect(sk.Rect.MakeLTRB(x - s * .8, y - s * .6, x + s * .8, y + s * .4), s * .3, s * .3)
        c.drawPath(path, p)
        tail = sk.Path()
        tail.moveTo(x - s * .4, y + s * .38)
        tail.lineTo(x - s * .55, y + s * .75)
        tail.lineTo(x - s * .1, y + s * .4)
        c.drawPath(tail, p)
        for i in range(3):
            c.drawCircle(x - s * .35 + i * s * .35, y - s * .1, s * .09, f)
    elif kind == "phone":
        path = sk.Path()
        # combiné : deux bouts arrondis reliés par une courbe
        path.moveTo(x - s * .55, y - s * .65)
        path.cubicTo(x - s * .9, y - s * .2, x - s * .2, y + s * .9, x + s * .55, y + s * .65)
        c.drawPath(path, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=s * .32,
                                  StrokeCap=sk.Paint.kRound_Cap, Color=alpha(col, a)))
    elif kind == "list":
        for j in range(3):
            yy = y - s * .45 + j * s * .45
            c.drawCircle(x - s * .55, yy, s * .1, f)
            c.drawLine(x - s * .3, yy, x + s * .7, yy, p)
    elif kind == "relance":   # flèche circulaire
        path = sk.Path()
        path.addArc(sk.Rect.MakeLTRB(x - s * .6, y - s * .6, x + s * .6, y + s * .6), -60, 290)
        c.drawPath(path, p)
        ang = math.radians(-60)
        ax, ay = x + s * .6 * math.cos(ang), y + s * .6 * math.sin(ang)
        hp = sk.Path()
        hp.moveTo(ax - s * .35, ay - s * .05)
        hp.lineTo(ax + s * .02, ay + s * .02)
        hp.lineTo(ax + s * .05, ay - s * .36)
        c.drawPath(hp, p)
    elif kind == "hat":       # casque de chantier
        path = sk.Path()
        path.moveTo(x - s * .75, y + s * .2)
        path.cubicTo(x - s * .75, y - s * .75, x + s * .75, y - s * .75, x + s * .75, y + s * .2)
        path.close()
        c.drawPath(path, f)
        c.drawRoundRect(sk.Rect.MakeLTRB(x - s * .95, y + s * .18, x + s * .95, y + s * .42), s * .12, s * .12, f)
    elif kind == "clock":
        c.drawCircle(x, y, s * .75, p)
        c.drawLine(x, y, x, y - s * .45, p)
        c.drawLine(x, y, x + s * .32, y + s * .1, p)


def tile(c, kind, x, y, r, a=1.0, cols=GRAD, rot=0.0, scale=1.0):
    if a <= 0 or scale <= 0.01:
        return
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(scale, scale)
    s = sk.Paint(AntiAlias=True, Color=alpha(0xFF0A1430, 0.2 * a),
                 MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, r * 0.25))
    c.drawRoundRect(sk.Rect.MakeLTRB(-r, -r + r * .15, r, r + r * .15), r * .45, r * .45, s)
    gp = sk.Paint(AntiAlias=True)
    gp.setShader(sk.GradientShader.MakeLinear([(-r, -r), (r, r)], cols))
    gp.setAlphaf(cl(a))
    c.drawRoundRect(sk.Rect.MakeLTRB(-r, -r, r, r), r * .45, r * .45, gp)
    # reflet verre
    hl = sk.Paint(AntiAlias=True)
    hl.setShader(sk.GradientShader.MakeLinear([(0, -r), (0, 0)], [alpha(WHITE, .35 * a), alpha(WHITE, 0)]))
    c.drawRoundRect(sk.Rect.MakeLTRB(-r + 4, -r + 4, r - 4, 0), r * .4, r * .4, hl)
    icon(c, kind, 0, 0, r * 0.62, WHITE, a)
    c.restore()


# ---------- fonds ----------
RNG = np.random.default_rng(21)
STARS = [(RNG.uniform(0, W), RNG.uniform(0, 1100), RNG.uniform(1.2, 3.6), RNG.uniform(0, 6.28)) for _ in range(80)]
SPARK = [(RNG.uniform(0, 2 * math.pi), RNG.uniform(500, 1150), RNG.uniform(6, 16),
          [BLUE, CYAN, SKY, MID, WHITE][k % 5]) for k in range(44)]
DOTS = [(RNG.uniform(0, W), RNG.uniform(0, H), RNG.uniform(5, 16), RNG.uniform(0, 6.28), k % 3) for k in range(30)]


def night(c, t, red=0.0, speed=1.0, sun=0.0, horizon=1240):
    """Nuit synthwave : dégradé encre, étoiles, soleil rayé, sol en grille néon qui défile."""
    top = mixc(INK2, 0xFF1A0A1E, red * 0.6)
    bot = mixc(0xFF10225A, 0xFF4A0F2A, red)
    p = sk.Paint()
    p.setShader(sk.GradientShader.MakeLinear([(0, 0), (0, horizon)], [top, bot]))
    c.drawRect(sk.Rect.MakeWH(W, horizon), p)
    for x, y, r, p0 in STARS:
        if y < horizon - 40:
            disk(c, x, y, r, WHITE, 0.18 + 0.22 * math.sin(t * 2.5 + p0) ** 2, shadow=False)
    if sun > 0:
        R = 330
        sy = horizon - 120
        sp_ = sk.Paint(AntiAlias=True)
        sp_.setShader(sk.GradientShader.MakeLinear([(0, sy - R), (0, sy + R)],
                                                   [mixc(CYAN, 0xFFFFB0C0, red), mixc(BLUE, RED, red)]))
        sp_.setAlphaf(sun)
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(0, 0, W, horizon))
        glow = sk.Paint()
        glow.setShader(sk.GradientShader.MakeRadial((540, sy), R * 1.9,
                                                    [alpha(mixc(SKY, RED, red), .45 * sun), alpha(INK, 0)]))
        c.drawCircle(540, sy, R * 1.9, glow)
        c.drawCircle(540, sy, R, sp_)
        cut = sk.Paint(AntiAlias=True, Color=alpha(mixc(0xFF0C1A48, 0xFF3A0C22, red), sun))
        for k in range(7):
            hh = 6 + k * 5
            yy = sy + 40 + k * 46 + (t * 30) % 46
            c.drawRect(sk.Rect.MakeLTRB(540 - R, yy, 540 + R, yy + hh), cut)
        c.restore()
    # sol
    fl = sk.Paint()
    fl.setShader(sk.GradientShader.MakeLinear([(0, horizon), (0, H)], [mixc(0xFF0B1640, 0xFF2A0A1C, red), INK2]))
    c.drawRect(sk.Rect.MakeLTRB(0, horizon, W, H), fl)
    col = mixc(CYAN, RED, red)
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(0, horizon, W, H))
    line = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=3, Color=alpha(col, .75))
    glow = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=12, Color=alpha(col, .25),
                    MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 8))
    for i in range(-12, 13):
        x1 = 540 + i * 260
        c.drawLine(540 + i * 24, horizon, x1, H + 40, glow)
        c.drawLine(540 + i * 24, horizon, x1, H + 40, line)
    n = 14
    for k in range(n):
        u = ((k + t * speed * 1.6) % n) / n
        y = horizon + (H + 60 - horizon) * u ** 2.4
        a = cl(u * 3)
        g2 = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=12 * u + 2,
                      Color=alpha(col, .22 * a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 8))
        c.drawLine(0, y, W, y, g2)
        c.drawLine(0, y, W, y, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style,
                                        StrokeWidth=2 + 3 * u, Color=alpha(col, .8 * a)))
    c.restore()
    hz = sk.Paint()
    hz.setShader(sk.GradientShader.MakeLinear([(0, horizon - 60), (0, horizon + 60)],
                                              [alpha(col, 0), alpha(col, .55), alpha(col, 0)]))
    c.drawRect(sk.Rect.MakeLTRB(0, horizon - 60, W, horizon + 60), hz)


def paper(c, t):
    c.clear(PAPER)
    for col, x, y, r in ((0xFFCFE0FF, 150, 330, 640), (0xFFC9F3FA, 960, 1640, 720)):
        p = sk.Paint()
        p.setShader(sk.GradientShader.MakeRadial((x + 50 * math.sin(t * .8), y + 30 * math.cos(t * .6)), r,
                                                 [alpha(col, .9), alpha(col, 0)]))
        c.drawCircle(x, y, r, p)
    dp = sk.Paint(AntiAlias=True, Color=alpha(0xFF3366FF, 0.07))
    off = (t * 12) % 60
    for yy in range(0, H + 60, 60):
        for xx in range(0, W + 60, 60):
            c.drawCircle(xx + 30, yy + off, 2.4, dp)


def blue(c, t):
    p = sk.Paint()
    p.setShader(sk.GradientShader.MakeLinear([(0, 0), (W * .6, H)], GRAD2))
    c.drawRect(sk.Rect.MakeWH(W, H), p)
    glow = sk.Paint()
    gx = 540 + 240 * math.sin(t * 0.7)
    glow.setShader(sk.GradientShader.MakeRadial((gx, 1450), 950, [alpha(0xFF7FE7FF, .35), alpha(CYAN, 0)]))
    c.drawRect(sk.Rect.MakeWH(W, H), glow)
    for x, y, r, p0, k in DOTS:
        yy = (y - t * (110 + 50 * k)) % (H + 200) - 100
        disk(c, x + 30 * math.sin(t * 1.2 + p0), yy, r, WHITE, 0.10 + 0.05 * k, shadow=False)


# ---------- éléments ----------
def clock_digits(c, t, text, y, size, a=1.0, cols=GRAD, blink=True):
    if a <= 0:
        return
    f = font(800, size)
    hh, mm = text.split(":")
    wh = f.measureText(hh)
    wc = f.measureText(":")
    tot = wh * 2 + wc
    x0 = 540 - tot / 2
    m = f.getMetrics()
    base = y + (-m.fAscent - m.fDescent) / 2 * 0.86
    gp = grad_paint(x0, x0 + tot, a, cols)
    glow = grad_paint(x0, x0 + tot, a * .55, cols)
    glow.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 26))
    colon = 0.3 + 0.7 * (math.cos(t * math.pi * 2 / P) > 0) if blink else 1.0
    cp = sk.Paint(AntiAlias=True, Color=alpha(WHITE, a * colon))
    for paint in (glow, gp):
        c.drawString(hh, x0, base, f, paint)
        c.drawString(mm, x0 + wh + wc, base, f, paint)
    c.drawString(":", x0 + wh, base - size * .06, f, cp)


TASKS = [("relance", "Relancer un client", RED),
         ("list", "Recopier les demandes", 0xFFFF8A3D),
         ("agenda", "Ressaisir le planning", RED),
         ("sms", "Retrouver un SMS", 0xFFFF8A3D),
         ("table", "Mettre à jour le tableau", RED)]
TASK_POS = [(-30, -6), (40, 5), (-50, -3), (30, 7), (-10, -5)]


def task_card(c, t, k, x, y, rot, s, a=1.0, dim=0.0):
    kind, label, col = TASKS[k]
    if s <= 0.01 or a <= 0:
        return
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    w, h = 820, 150
    rect = sk.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
    card(c, rect, 38, a, fill=mixc(0xFF16224F, 0xFF0D1534, dim), shadow=2.0, stroke=False)
    c.drawRoundRect(rect, 38, 38, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=2,
                                           Color=alpha(WHITE, .12 * a)))
    tile(c, kind, -w / 2 + 85, 0, 46, a, cols=[BLUE, CYAN])
    text_l(c, label, -w / 2 + 160, -4, 44, 600, alpha(WHITE, 1), a * (1 - .5 * dim))
    disk(c, w / 2 - 60, 0, 20, col, a, shadow=False)
    ring(c, w / 2 - 60, 0, 20 + 14 * (0.5 + .5 * math.sin(t * 9 + k)), 3, col, .5 * a)
    c.restore()


def keycap(c, x, y, label, press, a=1.0, w=260, h=230):
    """Touche de clavier, press 0..1 (enfoncée)."""
    if a <= 0:
        return
    dz = 26 * press
    c.save()
    c.translate(x, y)
    base = sk.Rect.MakeXYWH(-w / 2, -h / 2 + 30, w, h)
    c.drawRoundRect(base, 40, 40, sk.Paint(AntiAlias=True, Color=alpha(0xFF05091A, a)))
    top = sk.Rect.MakeXYWH(-w / 2, -h / 2 + dz, w, h - 4)
    gp = sk.Paint(AntiAlias=True)
    gp.setShader(sk.GradientShader.MakeLinear([(0, -h / 2), (0, h / 2)], [0xFF2A3A78, 0xFF16224F]))
    gp.setAlphaf(a)
    c.drawRoundRect(top, 40, 40, gp)
    rim = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=4,
                   Color=alpha(mixc(0xFF3A4C90, CYAN, press), a))
    c.drawRoundRect(top, 40, 40, rim)
    if press > 0.05:
        g = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=18,
                     Color=alpha(CYAN, .45 * press * a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 18))
        c.drawRoundRect(top, 40, 40, g)
    text_c(c, label, 0, dz - 6, 96 if len(label) == 1 else 64, 700, WHITE, a)
    c.restore()


def analog(c, t, x, y, r, spin, a=1.0, red=0.0):
    if a <= 0:
        return
    disk(c, x, y, r, 0xFF101B44, a, shadow=False)
    ring(c, x, y, r, 10, mixc(CYAN, RED, red), a)
    g = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=40,
                 Color=alpha(mixc(CYAN, RED, red), .25 * a), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 26))
    c.drawCircle(x, y, r, g)
    for k in range(12):
        an = k * math.pi / 6
        c.drawLine(x + math.cos(an) * r * .78, y + math.sin(an) * r * .78,
                   x + math.cos(an) * r * .9, y + math.sin(an) * r * .9,
                   sk.Paint(AntiAlias=True, StrokeWidth=8 if k % 3 == 0 else 4, StrokeCap=sk.Paint.kRound_Cap,
                            Color=alpha(WHITE, .7 * a)))
    hm = sk.Paint(AntiAlias=True, StrokeWidth=16, StrokeCap=sk.Paint.kRound_Cap, Color=alpha(WHITE, a))
    am = spin * 2 * math.pi - math.pi / 2
    ah = spin * 2 * math.pi / 12 + math.radians(21.75 * 30 / 1) * 0 + math.radians(-90 + 21.78 * 30 % 360)
    c.drawLine(x, y, x + math.cos(ah) * r * .45, y + math.sin(ah) * r * .45, hm)
    mp = sk.Paint(AntiAlias=True, StrokeWidth=10, StrokeCap=sk.Paint.kRound_Cap, Color=alpha(mixc(CYAN, RED, red), a))
    c.drawLine(x, y, x + math.cos(am) * r * .72, y + math.sin(am) * r * .72, mp)
    disk(c, x, y, 16, WHITE, a, shadow=False)


def burst(c, t, t0, cx, cy, a=1.0):
    u = ph(t, t0, t0 + 0.9)
    if u <= 0 or u >= 1:
        return
    for ang, dist, r, col in SPARK:
        d = dist * eo(u)
        disk(c, cx + math.cos(ang) * d, cy + math.sin(ang) * d, r * (1 - u), col, a * (1 - u), shadow=False)
    ring(c, cx, cy, 120 + 900 * eo(u), 16 * (1 - u) + 1, BLUE, 0.6 * (1 - u) * a)
    ring(c, cx, cy, 80 + 620 * eo(ph(t, t0 + 0.06, t0 + 0.8)), 10 * (1 - u) + 1, CYAN, 0.55 * (1 - u) * a)


def hub(c, t, x, y, r, a=1.0, beat_k=1.0):
    """Moyeu Hakily : disque blanc + marque H, pulse sur les temps."""
    if r <= 1 or a <= 0:
        return
    s = 1 + 0.05 * pulse(t, 8) * beat_k
    for k in range(2):
        u = ((t / P) - k / 2) % 1.0
        ring(c, x, y, r + 160 * eo(u), 5, WHITE, 0.35 * (1 - u) * a)
    disk(c, x, y, r * s, WHITE, a)
    m = img("hakily-mark.png", 172)      # taille fixe (cache), mise à l'échelle au dessin
    p = sk.Paint(AntiAlias=True)
    p.setAlphaf(cl(a))
    c.save()
    c.translate(x, y)
    c.scale(s * r / 150, s * r / 150)
    c.drawImage(m, -m.width() / 2, -m.height() / 2, SAMP, p)
    c.restore()


TOOLS = [("mail", "Mails"), ("agenda", "Agenda"), ("table", "Tableur"), ("sms", "SMS"), ("phone", "Appels")]


def chip_hat(c, t, cw, ch):
    disk(c, 0, 0, ch / 2, 0xFFFFB020, shadow=True)
    icon(c, "hat", 0, 4, ch * .32, INK)


def chip_owl(c, t, cw, ch):
    r = ch / 2
    disk(c, 0, 0, r + 4, WHITE, shadow=True)
    p = sk.Paint(AntiAlias=True)
    p.setShader(sk.GradientShader.MakeLinear([(0, -r), (0, r)], [0xFFBFD4FF, 0xFF9BE9F5]))
    c.drawCircle(0, 0, r, p)
    im = img("hakily-owl.png", int(r * 2.9))
    c.save()
    c.clipPath(sk.Path().addCircle(0, 0, r))
    c.rotate(5 * math.sin(t * 4))
    c.drawImage(im, -im.width() * 0.5 + r * 0.05, -r * 0.95, SAMP)
    c.restore()


def chip_mark(c, t, cw, ch):
    disk(c, 0, 0, ch / 2, WHITE, shadow=True)
    m = img("hakily-mark.png", int(ch * .62))
    c.drawImage(m, -m.width() / 2, -m.height() / 2, SAMP)


# ---------- post ----------
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.55 * np.clip(((XX - W / 2) / (W * 0.75)) ** 2 + ((YY - H / 2) / (H * 0.62)) ** 2, 0, 1))
VIG = VIG[..., None].astype(np.float32)
del YY, XX


def chroma(rgb, d):
    d = int(round(d))
    if d == 0:
        return rgb
    out = rgb.copy()
    out[:, :, 0] = np.roll(rgb[:, :, 0], d, axis=1)
    out[:, :, 2] = np.roll(rgb[:, :, 2], -d, axis=1)
    return out


# frappes Ctrl+C / Ctrl+V : de plus en plus serrées
SLAMS = [b(4), b(4.5), b(5), b(5.25), b(5.5), b(5.625), b(5.75), b(5.875)]
GLITCH_AT = [b(2), b(2.5), b(3), b(3.5)] + SLAMS[::2] + [b(6), b(7), b(7.5)]


def glitch(t):
    g = 0.0
    for a in GLITCH_AT:
        if a <= t < a + 0.13:
            g = max(g, 1 - (t - a) / 0.13)
    if b(6.5) <= t < b(8):
        g = max(g, 0.55 * ph(t, b(6.5), b(8)) ** 2)
    return g


def flash(t):
    f = 0.0
    for a, d, s in ((b(8), 0.34, 1.0), (b(29), 0.26, 0.7)):
        if a - 0.06 <= t < a:
            f = max(f, s * ph(t, a - 0.06, a))
        elif a <= t < a + d:
            f = max(f, s * (1 - eo(ph(t, a, a + d))))
    return f


def push(c, z, cx=540, cy=960):
    c.translate(cx, cy)
    c.scale(z, z)
    c.translate(-cx, -cy)


# =====================================================================
def scene(t, i=None):
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    dark = False

    # ======== 0-8 temps : la douleur (la nuit, le copier-coller) ========
    if t < b(8):
        dark = True
        red = 0.15 * ph(t, b(2), b(6)) + 0.6 * ph(t, b(6), b(8))
        night(c, t, red=red, speed=1 + 4 * ei(ph(t, b(5), b(8))), sun=0.0)
        z = 1 + 0.035 * ph(t, 0, b(6)) + 0.14 * ei(ph(t, b(6), b(8)))
        imp = ei(ph(t, b(8) - 0.34, b(8)))
        c.save()
        push(c, z)

        if t < b(2):
            # « 21h47 » + journée finie
            s = back(ph(t, 0.02, 0.4), 2.0)
            dy = whip(t, b(2), 0.2, 1500)
            c.save()
            c.translate(0, dy)
            text_c(c, "MARDI · 21:47", 540, 520, 40, 600, 0xFF8FB4FF, eo(ph(t, 0.1, 0.4)), fam="Inter")
            c.save()
            c.translate(540, 760)
            c.scale(s, s)
            c.translate(-540, -760)
            clock_digits(c, t, "21:47", 760, 300, 1.0)
            c.restore()
            row(c, t, [("w", ("Journée", 104, 500, WHITE), b(1)), ("w", ("finie ?", 104, 800, WHITE), b(1.5))], 1030)
            c.restore()
        elif t < b(4):
            # la pile de tâches qui tombe
            dy = whip(t, b(2), 0.2, 1500) if t < b(2) + 0.25 else 0.0
            c.save()
            c.translate(0, dy)
            row(c, t, [("w", ("Pas", 120, 500, WHITE), b(2)), ("w", ("la paperasse.", 120, 800, 0xFFFF8A8E), b(2.5))], 380)
            for k in range(5):
                t_in = b(2.25) + k * P / 2
                u = ph(t, t_in, t_in + 0.34)
                if u <= 0:
                    continue
                dx, rot = TASK_POS[k]
                y = 1450 - k * 175
                yy = lerp(-200, y, eo5(u)) + 4 * math.sin(t * 2 + k)
                bounce = 1 + 0.06 * math.sin(u * math.pi) * (u < 1)
                task_card(c, t, k, 540 + dx, yy, rot * eo(u), bounce)
            c.restore()
        elif t < b(6):
            # Ctrl+C / Ctrl+V qui claquent de plus en plus vite
            for k in range(5):
                dx, rot = TASK_POS[k]
                task_card(c, t, k, 540 + dx, 1450 - k * 175 + 4 * math.sin(t * 2 + k), rot, 0.92, a=0.35, dim=1.0)
            veil = sk.Paint(Color=alpha(INK2, .45))
            c.drawRect(sk.Rect.MakeWH(W, H), veil)
            last = max([k for k, s_ in enumerate(SLAMS) if s_ <= t] or [0])
            word = "Copier." if last % 2 == 0 else "Coller."
            letter = "C" if last % 2 == 0 else "V"
            press = math.exp(-max(0.0, t - SLAMS[last]) * 14)
            sc = 1 + 0.12 * press
            c.save()
            c.translate(540, 520)
            c.scale(sc, sc)
            text_c(c, word, 0, 0, 170, 800, WHITE, 1.0)
            c.restore()
            keycap(c, 375, 960, "Ctrl", press * 0.8)
            text_c(c, "+", 540, 980, 90, 500, 0xFF8FB4FF)
            keycap(c, 705, 960, letter, press)
            if press > 0.2:
                ring(c, 705, 960, 160 + 220 * (1 - press), 6, CYAN, press * .6)
            row(c, t, [("w", ("Et", 76, 500, 0xFF8FB4FF), b(4.5)),
                       ("w", ("encore.", 76, 800, 0xFFFF8A8E), b(5))], 1260)
        else:
            # tous les soirs : l'horloge s'emballe puis implose
            spin = 0.6 * ph(t, b(6), b(7)) + 3.2 * ei(ph(t, b(7), b(8)))
            dy = whip(t, b(6), 0.2, 1500) if t < b(6) + 0.25 else 0.0
            c.save()
            c.translate(0, dy * -1)
            cs = 1 - imp
            c.save()
            c.translate(540, 820)
            c.scale(cs, cs)
            c.rotate(-10 * imp * 20)
            analog(c, t, 0, 0, 300, spin, 1.0, red)
            c.restore()
            yy = lerp(1300, 820, imp)
            c.save()
            c.translate(540, yy)
            c.scale(1 - imp, 1 - imp)
            c.translate(-540, -yy)
            row(c, t, [("w", ("Tous", 100, 800, WHITE), b(6)), ("w", ("les soirs.", 100, 800, 0xFFFF8A8E), b(6.5))], yy)
            c.restore()
            c.restore()
        c.restore()

    # ======== 8-10 : drop, Hakily automatise le répétitif ========
    elif t < b(10):
        paper(c, t)
        burst(c, t, b(8), 540, 1000)
        dive = ei(ph(t, b(10) - 0.32, b(10)))
        c.save()
        if dive > 0:          # plongée dans la tablette de la chouette
            sc = 1 + 7 * dive
            push(c, sc, 690, 1420)
        s = back(ph(t, b(8), b(8) + 0.42), 1.8)
        owl(c, 540, 1830 + 10 * math.sin(t * 3), 820, scale=s, rot=3 * math.sin(t * 2))
        hs = back(ph(t, b(8) + 0.02, b(8) + 0.36), 2.2)
        if hs > 0:
            c.save()
            c.translate(540, 380)
            c.scale(hs, hs)
            text_c(c, "Hakily", 0, 0, 210, 800, grad=GRAD)
            c.restore()
        row(c, t, [("w", ("automatise", 104, 500, INK), b(8.75))], 600)
        row(c, t, [("w", ("le répétitif.", 120, 800, INK), b(9.25), "grad")], 740)
        c.restore()
        if dive > 0:
            ir = sk.Paint(AntiAlias=True)
            ir.setShader(sk.GradientShader.MakeLinear([(0, 0), (W * .6, H)], GRAD2))
            ir.setAlphaf(ei(ph(dive, 0.35, 1)))
            c.drawRect(sk.Rect.MakeWH(W, H), ir)

    # ======== 10-14 : relie tes outils ========
    elif t < b(14):
        blue(c, t)
        dx = whip(t, b(14), 0.22, 1300)
        c.save()
        c.translate(dx, 0)
        push(c, 1 + 0.05 * ph(t, b(10), b(14)))
        row(c, t, [("w", ("Relie", 116, 500, WHITE), b(10) + 0.02), ("w", ("tes outils", 116, 800, WHITE), b(10.5))], 330)
        row(c, t, [("w", ("déjà utilisés.", 76, 500, 0xFFD8ECFF), b(12))], 470)
        cx, cy = 540, 1130
        hs = back(ph(t, b(10) + 0.1, b(10) + 0.5), 2.0)
        rot = 0.25 * (t - b(10))
        pos = []
        for k, (kind, lbl) in enumerate(TOOLS):
            ang = rot + k * 2 * math.pi / 5 - math.pi / 2
            depth = 0.5 + 0.5 * math.sin(ang)          # 3D : ellipse inclinée
            x = cx + 390 * math.cos(ang)
            y = cy + 260 * math.sin(ang)
            pos.append((x, y, depth, k, kind, lbl))
        # câbles + impulsions
        for x, y, depth, k, kind, lbl in pos:
            t_in = b(10.5) + k * P / 2
            u = eo(ph(t, t_in, t_in + 0.3))
            if u <= 0:
                continue
            ex, ey = lerp(cx, x, u), lerp(cy, y, u)
            wp = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=7, StrokeCap=sk.Paint.kRound_Cap,
                          Color=alpha(WHITE, .7))
            gw = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=24,
                          Color=alpha(0xFFBFF4FF, .35), MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 12))
            c.drawLine(cx, cy, ex, ey, gw)
            c.drawLine(cx, cy, ex, ey, wp)
            if u >= 1:
                for j in range(2):
                    q = ((t - t_in) * 1.4 + j * 0.5 + k * 0.13) % 1.0
                    if k % 2:
                        q = 1 - q
                    disk(c, lerp(x, cx, q), lerp(y, cy, q), 13, WHITE, 0.95, shadow=False)
                    disk(c, lerp(x, cx, q), lerp(y, cy, q), 26, 0xFFBFF4FF, 0.3, shadow=False)
        hub(c, t, cx, cy, 150 * hs, 1.0 if hs > 0 else 0.0)
        for x, y, depth, k, kind, lbl in sorted(pos, key=lambda p_: p_[2]):
            t_in = b(10.5) + k * P / 2 + 0.2
            s = back(ph(t, t_in, t_in + 0.34), 2.2) * (0.78 + 0.3 * depth)
            if s <= 0.01:
                continue
            tile(c, kind, x, y, 78, 1.0, cols=[WHITE, 0xFFE6F0FF], scale=s)
            # icône bleue par-dessus la tuile blanche
            c.save()
            c.translate(x, y)
            c.scale(s, s)
            icon(c, kind, 0, 0, 78 * .62, BLUE, 1.0)
            c.restore()
            text_c(c, lbl, x, y + 120 * s, 40, 600, WHITE, cl(s), fam="Inter")
        c.restore()

    # ======== 14-18 : une demande arrive, tout se range ========
    elif t < b(18):
        paper(c, t)
        dx = whip(t, b(14), 0.22, 1300) if t < b(14) + 0.3 else 0.0
        dive = ei(ph(t, b(18) - 0.32, b(18)))
        c.save()
        c.translate(dx, 0)
        if dive > 0:
            push(c, 1 + 6 * dive, 540, 1500)
        push(c, 1 + 0.04 * ph(t, b(14), b(18)))
        row(c, t, [("w", ("Une", 100, 500, INK), b(14) + 0.02), ("w", ("demande", 100, 800, INK), b(14.5))], 260)
        row(c, t, [("w", ("arrive…", 100, 500, INK), b(15))], 390)
        # carte demande
        u = eo5(ph(t, b(14.5), b(14.5) + 0.4))
        x0 = lerp(-600, 540, u)
        rect = sk.Rect.MakeXYWH(x0 - 440, 520, 880, 250)
        card(c, rect, 44, 1.0)
        tile(c, "phone", x0 - 440 + 110, 645, 62, 1.0)
        text_l(c, "Nouvelle demande", x0 - 440 + 210, 600, 46, 700, INK, fam="Lexend")
        text_l(c, "« J'ai une fuite sous l'évier »", x0 - 440 + 210, 670, 34, 500, MIST)
        disk(c, x0 + 380, 580, 14, 0xFF22C55E, 1.0, shadow=False)
        ring(c, x0 + 380, 580, 14 + 16 * (0.5 + .5 * math.sin(t * 8)), 3, 0xFF22C55E, .5)
        # flux vers 3 lignes cochées
        steps = [("table", "Ajoutée au suivi"), ("list", "Infos rangées"), ("sms", "Récap envoyé par SMS")]
        for j, (kind, lbl) in enumerate(steps):
            t_in = b(15.5) + j * P * 0.75
            v = eo5(ph(t, t_in, t_in + 0.32))
            if v <= 0:
                continue
            y = 950 + j * 200
            # trait de liaison
            lp = grad_paint(0, W, 1.0, [BLUE, CYAN])
            lp.setStyle(sk.Paint.kStroke_Style)
            lp.setStrokeWidth(6)
            lp.setStrokeCap(sk.Paint.kRound_Cap)
            c.drawLine(200, 780 if j == 0 else y - 200 + 70, 200, lerp(y - 130, y - 70, v), lp)
            r2 = sk.Rect.MakeXYWH(lerp(900, 120, v), y - 75, 840, 150)
            card(c, r2, 40, v)
            tile(c, kind, r2.left() + 82, y, 46, v)
            text_l(c, lbl, r2.left() + 160, y, 44, 600, INK, v)
            tq = ph(t, t_in + 0.25, t_in + 0.55)
            if tq > 0:
                disk(c, r2.right() - 70, y, 36 * back(tq, 2.4), 0xFF22C55E, v)
                tick(c, r2.right() - 70, y, 36, eo(ph(t, t_in + 0.35, t_in + 0.6)))
        row(c, t, [("w", ("Le suivi,", 88, 500, INK), b(17)), ("w", ("à jour.", 88, 800, INK), b(17.4), "grad")], 1600)
        text_c(c, "Exemple d'automatisation", 540, 1730, 30, 500, SOFT, eo(ph(t, b(15.5), b(16))), fam="Inter")
        c.restore()
        if dive > 0:
            cv = sk.Paint(Color=alpha(INK2, ei(ph(dive, 0.4, 1))))
            c.drawRect(sk.Rect.MakeWH(W, H), cv)

    # ======== 18-22 : toi ton métier, Hakily le répétitif ========
    elif t < b(22):
        dark = True
        night(c, t, red=0.0, speed=0.35, sun=eo(ph(t, b(18), b(19))), horizon=1300)
        dy = whip(t, b(22), 0.22, 1700)
        c.save()
        c.translate(0, dy)
        push(c, 1 + 0.05 * ph(t, b(18), b(22)))
        clock_digits(c, t, "19:00", 330, 150, eo(ph(t, b(18), b(18.5))), cols=[0xFFBFE8FF, WHITE, 0xFFBFF4FF])
        row(c, t, [("w", ("Toi,", 84, 500, WHITE), b(18.5)), ("chip", (124, 124, chip_hat), b(19)),
                   ("w", ("ton métier.", 84, 800, WHITE), b(19.25))], 620, gap=24)
        row(c, t, [("w", ("Hakily,", 84, 500, WHITE), b(20)), ("chip", (124, 124, chip_owl), b(20.5)),
                   ("w", ("le répétitif.", 84, 800, 0xFF7FE7FF), b(20.75))], 800, gap=24)
        c.restore()

    # ======== 22-26 : sur mesure ========
    elif t < b(26):
        paper(c, t)
        dy = -whip(t, b(22), 0.22, 1700) * -1 if t < b(22) + 0.25 else 0.0
        c.save()
        c.translate(0, dy)
        push(c, 1 + 0.04 * ph(t, b(22), b(26)))
        hs = back(ph(t, b(22), b(22) + 0.4), 2.0)
        if hs > 0:
            c.save()
            c.translate(540, 360)
            c.scale(hs, hs)
            text_c(c, "Sur mesure.", 0, 0, 138, 800, grad=GRAD)
            c.restore()
        items = [("hat", "Conçu autour de", "ton activité"), ("relance", "Relie les outils", "déjà utilisés"),
                 ("list", "Périmètre défini", "ensemble")]
        for j, (kind, l1, l2) in enumerate(items):
            t_in = b(22.75) + j * P * 0.75
            u = ph(t, t_in, t_in + 0.42)
            if u <= 0:
                continue
            y = 700 + j * 250
            flip = eo5(u)
            c.save()
            c.translate(540, y + 6 * math.sin(t * 2 + j))
            c.scale(1, max(0.02, flip))          # retournement 3D d'entrée
            c.rotate((1 - flip) * (-8 if j % 2 else 8))
            r2 = sk.Rect.MakeXYWH(-450, -100, 900, 200)
            card(c, r2, 48, 1.0)
            tile(c, kind, -450 + 110, 0, 60, 1.0)
            text_l(c, l1, -450 + 210, -30, 46, 500, MIST)
            text_l(c, l2, -450 + 210, 32, 52, 700, INK, fam="Lexend")
            c.restore()
        owl(c, 900, 1920 + 40, 520, scale=back(ph(t, b(24.5), b(24.5) + 0.4), 1.8), rot=-8 + 4 * math.sin(t * 2.4))
        c.restore()
        ir = ei(ph(t, b(26) - 0.3, b(26)))
        if ir > 0:
            p = sk.Paint(AntiAlias=True)
            p.setShader(sk.GradientShader.MakeLinear([(0, 0), (W * .6, H)], GRAD2))
            c.drawCircle(900, 1700, 2300 * ir, p)

    # ======== 26-29 : appel découverte ========
    elif t < b(29):
        blue(c, t)
        grow = ei(ph(t, b(29) - 0.3, b(29)))
        c.save()
        push(c, 1 + 0.05 * ph(t, b(26), b(29)))
        row(c, t, [("w", ("Appel", 130, 500, WHITE), b(26) + 0.02)], 420)
        row(c, t, [("w", ("découverte", 140, 800, WHITE), b(26.5))], 580)
        chips = ["30 min", "Gratuit", "Sans engagement"]
        cw_ = [font(600, 44, "Inter").measureText(x) + 70 for x in chips]
        x_ = 540 - (sum(cw_) + 2 * 22) / 2
        xs = []
        for wv in cw_:
            xs.append(x_ + wv / 2)
            x_ += wv + 22
        for j, lab in enumerate(chips):
            s = back(ph(t, b(27) + j * P / 2, b(27) + j * P / 2 + 0.34), 2.2)
            if s <= 0:
                continue
            f = font(600, 44, "Inter")
            w = f.measureText(lab) + 70
            c.save()
            c.translate(xs[j] + (0 if j < 2 else 0), 790)
            c.scale(s, s)
            c.drawRoundRect(sk.Rect.MakeLTRB(-w / 2, -44, w / 2, 44), 44, 44, sk.Paint(AntiAlias=True, Color=alpha(WHITE, .2)))
            c.drawRoundRect(sk.Rect.MakeLTRB(-w / 2, -44, w / 2, 44), 44, 44,
                            sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=3, Color=alpha(WHITE, .6)))
            text_c(c, lab, 0, 0, 44, 600, WHITE, fam="Inter")
            c.restore()
        # bouton + doigt qui tape
        bs = back(ph(t, b(27.25), b(27.25) + 0.4), 1.8)
        tap = b(28.25)
        press = math.exp(-max(0.0, t - tap) * 10) if t >= tap else 0.0
        if bs > 0:
            c.save()
            c.translate(540, 1150)
            sc = bs * (1 - 0.06 * press) * (1 + 3.5 * grow)
            c.scale(sc, sc)
            w2 = 760
            card(c, sk.Rect.MakeLTRB(-w2 / 2, -80, w2 / 2, 80), 80, 1.0, fill=WHITE, shadow=2.0)
            text_c(c, "Réserver mon appel", -60, 0, 50, 700, INK, 1 - grow)
            ap = grad_paint(w2 / 2 - 140, w2 / 2 - 20, 1 - grow)
            c.drawCircle(w2 / 2 - 80, 0, 52, ap)
            arr = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=9, StrokeCap=sk.Paint.kRound_Cap,
                           StrokeJoin=sk.Paint.kRound_Join, Color=alpha(WHITE, 1 - grow))
            pa = sk.Path()
            pa.moveTo(w2 / 2 - 102, 0)
            pa.lineTo(w2 / 2 - 58, 0)
            pa.moveTo(w2 / 2 - 76, -18)
            pa.lineTo(w2 / 2 - 58, 0)
            pa.lineTo(w2 / 2 - 76, 18)
            c.drawPath(pa, arr)
            c.restore()
            if t >= tap:
                ring(c, 540 + 240, 1150, 60 + 260 * eo(ph(t, tap, tap + 0.5)), 8, WHITE, .7 * (1 - ph(t, tap, tap + 0.5)))
            # curseur (doigt) qui arrive et tape
            fu = eo5(ph(t, b(27.6), tap))
            fx, fy = lerp(980, 790, fu), lerp(1700, 1190, fu) + 14 * press
            if grow < 0.5:
                disk(c, fx, fy, 44 * (1 - 0.15 * press), WHITE, .95)
                ring(c, fx, fy, 44, 6, BLUE, .9)
        c.restore()

    # ======== 29-fin : signature ========
    else:
        c.clear(WHITE)
        paper(c, t)
        u = eo5(ph(t, b(29), b(29) + 0.5))
        c.save()
        push(c, 1 + 0.05 * ph(t, b(29), DUR))
        lg = img("logo-hakily-light.png", 250)
        lw = lg.width()
        ls = lerp(0.6, 1.0, u)
        c.save()
        c.translate(540, 620 + (1 - u) * 60)
        c.scale(ls, ls)
        # révélation par balayage
        c.clipRect(sk.Rect.MakeLTRB(-lw / 2 - 20, -150, -lw / 2 - 20 + (lw + 40) * eo(ph(t, b(29) + 0.05, b(29) + 0.6)), 150))
        p = sk.Paint(AntiAlias=True)
        p.setAlphaf(u)
        c.drawImage(lg, -lw / 2, -lg.height() / 2, sk.SamplingOptions(sk.CubicResampler.Mitchell()), p)
        c.restore()
        row(c, t, [("w", ("Décroche", 76, 500, INK), b(30)), ("w", ("tes soirées.", 76, 800, INK), b(30.5), "grad")], 880)
        pa = back(ph(t, b(33), b(33) + 0.35), 1.8)
        if pa > 0:
            c.save()
            c.translate(540, 1040)
            c.scale(pa, pa)
            c.drawRoundRect(sk.Rect.MakeLTRB(-230, -52, 230, 52), 52, 52, grad_paint(-230, 230))
            text_c(c, "hakily.fr", 0, 0, 52, 700, WHITE)
            c.restore()
        owl(c, 540, 1830 + 10 * math.sin(t * 2.5), 640, scale=back(ph(t, b(31), b(31) + 0.45), 1.8),
            rot=3 * math.sin(t * 1.8))
        c.restore()
        # le bouton blanc qui a envahi l'écran se retire en cercle
        rv = 1 - eo(ph(t, b(29), b(29) + 0.35))
        if rv > 0:
            p = sk.Paint(AntiAlias=True)
            p.setShader(sk.GradientShader.MakeLinear([(0, 0), (W * .6, H)], GRAD2))
            p.setAlphaf(rv)
            c.drawRect(sk.Rect.MakeWH(W, H), p)

    rgb = surf.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)[:, :, :3].astype(np.float32)
    if dark:
        rgb *= VIG
    g = glitch(t)
    if g > 0.02:
        rgb = chroma(rgb, 24 * g)
    fl = flash(t)
    if fl > 0:
        rgb = rgb + (255 - rgb) * fl
    return np.clip(rgb, 0, 255).astype(np.uint8)


CUTS = [b(2), b(4), b(6), b(8), b(10), b(14), b(18), b(22), b(26), b(29)]


def samples(t):
    near = min(abs(t - x) for x in CUTS)
    if near < 0.26:
        return 5
    if b(8) - 0.36 < t < b(8):
        return 5
    return 1


# ---------- son ----------
SFX = {k: A / f"sfx-{k}.mp3" for k in ["whoosh", "snap", "bubble", "scan", "click", "ting", "success"]}
for k in ("riser", "boom", "glitch"):
    SFX[k] = A / f"sfx-{k}.wav"
for k in ("key", "tick"):
    if (A / f"sfx-{k}.wav").exists():
        SFX[k] = A / f"sfx-{k}.wav"


@lru_cache(None)
def onset_ms(path):
    raw = sp.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "48000",
                           "-f", "f32le", "pipe:1"])
    y = np.abs(np.frombuffer(raw, "<f4"))
    return int(np.argmax(y[:48000 // 2])) / 48.0


def cue(name, t, db=-6, pan=0.0, action="", onset=None):
    f = SFX[name]
    dur = float(sp.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(f)]))
    on = onset_ms(f) if onset is None else onset
    return st.Cue(str(f), round(t * FPS), on, 0.0, dur - 0.01, db, action, pan)


def cues():
    key = "key" if "key" in SFX else "click"
    out = [cue("bubble", 0.05, -12, 0, "21:47"),
           cue("whoosh", b(2) - 0.16, -12, 0, "fouet")]
    for k in range(5):
        out.append(cue("snap", b(2.25) + k * P / 2 + 0.3, -12, TASK_POS[k][0] / 200, f"tâche {k + 1}"))
    for k in range(3):
        out.append(cue("glitch", GLITCH_AT[k + 1], -15, 0, "glitch"))
    for k, s_ in enumerate(SLAMS):
        out.append(cue(key, s_, -8, 0.25 if k % 2 else -0.25, "Ctrl+C" if k % 2 == 0 else "Ctrl+V"))
    out.append(cue("whoosh", b(6) - 0.16, -12, 0, "fouet"))
    tk = "tick" if "tick" in SFX else "click"
    for k in range(6):
        out.append(cue(tk, b(6) + k * P / 3 * (1 - k * 0.08), -14, 0, "horloge"))
    out.append(cue("riser", b(8), -10, 0, "montée vers le drop", onset=2450))
    out.append(cue("boom", b(8), -6, 0, "drop"))
    out.append(cue("bubble", b(8.75), -14, 0, "automatise"))
    out.append(cue("whoosh", b(10) - 0.25, -11, 0, "plongée tablette"))
    for k in range(5):
        out.append(cue("bubble", b(10.5) + k * P / 2 + 0.22, -15, [-.4, .4, .3, -.3, 0][k], f"outil {k + 1}"))
    out.append(cue("scan", b(12), -18, 0, "flux"))
    out.append(cue("whoosh", b(14) - 0.16, -11, 0, "fouet"))
    out.append(cue("click", b(14.5) + 0.3, -13, -0.2, "demande"))
    for j in range(3):
        out.append(cue("ting", b(15.5) + j * P * 0.75 + 0.3, -13, 0.3, f"coche {j + 1}"))
    out.append(cue("whoosh", b(18) - 0.25, -12, 0, "plongée"))
    out.append(cue("snap", b(19), -12, -0.2, "casque"))
    out.append(cue("bubble", b(20.5), -12, 0.2, "chouette"))
    out.append(cue("whoosh", b(22) - 0.16, -11, 0, "fouet"))
    for j in range(3):
        out.append(cue("snap", b(22.75) + j * P * 0.75 + 0.1, -13, 0, f"carte {j + 1}"))
    out.append(cue("whoosh", b(26) - 0.25, -12, 0, "iris"))
    for j in range(3):
        out.append(cue("bubble", b(27) + j * P / 2 + 0.05, -13, [-.4, 0, .4][j], "pastille"))
    out.append(cue("click", b(28.25), -8, 0.25, "tap"))
    out.append(cue("whoosh", b(29) - 0.2, -10, 0, "bouton plein écran"))
    out.append(cue("success", b(29) + 0.05, -11, 0, "logo"))
    out.append(cue("ting", b(33), -12, 0, "hakily.fr"))
    return out


# Musique : « Synthwave Electronic » de prettyjohn1 (Pixabay, licence Pixabay, sans Content ID)
# https://pixabay.com/music/synthwave-synthwave-electronic-646013/  85 BPM (temps 0,7062 s),
# drop à 12,05 s de la source, dernier coup à 49,48 s puis queue.
# Le film commence dans l'intro pour que le drop tombe sur b(8) = « Hakily », puis à b(29)
# (signature) on saute 7 mesures plus loin : le dernier coup du morceau tombe sur b(33) = hakily.fr.
MUSIC = A / "music-pixabay-synthwave.mp3"


def score():
    o1 = DROP_SRC - b(8)
    o2 = o1 + 7 * 4 * P
    f2 = round(b(29) * FPS)
    return st.music_cut(str(MUSIC), [(0, o1), (f2, o2 + f2 / FPS)], DUR, FPS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--finish", action="store_true")
    ap.add_argument("--picture", default=str(OUT / "picture.mp4"))
    ap.add_argument("--output", default=str(OUT / "hakily-soirees-9x16.mp4"))
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.stills:
        import cv2 as cv
        for s in a.stills.split(","):
            cv.imwrite(str(OUT / f"s_{float(s):05.2f}.png"), cv.cvtColor(scene(float(s)), cv.COLOR_RGB2BGR))
        print("ok")
    if a.render:
        st.render(scene, a.picture, DUR, width=W, height=H, fps=FPS, samples=samples, shutter=0.5,
                  threads=4, cuts=[round(x * FPS) for x in CUTS])
    if a.finish:
        st.finish(a.picture, a.output, DUR, FPS, score(), cues(), fade=0.5, lufs=-14.5,
                  log=str(OUT / "cues.json"))
        print(a.output)


if __name__ == "__main__":
    main()
