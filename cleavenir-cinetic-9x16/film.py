"""CléAvenir, pub 9:16 (1080x1920, 60 fps, 22 s) faite avec Cinetic v3 (cinetic-studio).

Règle visuelle : tout naît du logo (traits à bouts ronds + pastilles).
Le point d'un « ? » tombe, devient la racine de l'arbre ; les feuilles deviennent
les cartes du produit, puis le CV, l'horloge 24h/24, et l'arbre se redessine en signature.

    python film.py --stills 0.5,1.9,3,6,9.5,12.5,15,17,21.5   # images PNG de contrôle
    python film.py --render                                    # image seule (out/picture.mp4)
    python film.py --finish                                    # mixage + MP4 final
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

W, H, FPS, DUR = 1080, 1920, 60, 22.0

# Charte CléAvenir
NAVY = 0xFF0F1A3D
GRAY = 0xFF64748B
BG = 0xFFF8FAFC
WHITE = 0xFFFFFFFF
INDIGO, VIOLET, PINK = 0xFF4F46E5, 0xFF7C3AED, 0xFFEC4899
MAGENTA, CYAN = 0xFFE91E8C, 0xFF00B4D8
RED, RED2, PURPLE = 0xFFFF4757, 0xFFFF6B7A, 0xFFA020F0
LEAF1, LEAF2 = 0xFF1DD1A1, 0xFF2ED573


# ---------- temps ----------
def cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ph(t, a, b):
    return cl((t - a) / (b - a))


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


def lerp(a, b, p):
    return a + (b - a) * p


def mixc(c1, c2, p):
    p = cl(p)
    out = 0xFF000000
    for sh in (16, 8, 0):
        a, b = (c1 >> sh) & 255, (c2 >> sh) & 255
        out |= int(round(a + (b - a) * p)) << sh
    return out


def alpha(c, a):
    return (int(cl(a) * 255) << 24) | (c & 0xFFFFFF)


# ---------- ressources ----------
@lru_cache(None)
def font(weight, size):
    tf = sk.Typeface.MakeFromFile(str(A / "Outfit.ttf"))
    pos = sk.FontArguments.VariationPosition
    coords = pos.Coordinates([pos.Coordinate(int.from_bytes(b"wght", "big"), float(weight))])
    tf = tf.makeClone(sk.FontArguments().setVariationDesignPosition(pos(coords)))
    f = sk.Font(tf, size)
    f.setSubpixel(True)
    f.setEdging(sk.Font.Edging.kAntiAlias)
    return f


@lru_cache(None)
def img(name, height):
    im = sk.Image.open(str(A / f"cleo-{name}.png"))
    w = round(im.width() * height / im.height())
    surf = sk.Surface(w, height)
    c = surf.getCanvas()
    c.clear(0)
    c.drawImageRect(im, sk.Rect.MakeWH(w, height),
                    sk.SamplingOptions(sk.CubicResampler.Mitchell()))
    return surf.makeImageSnapshot()


SAMP = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kNone)


def cleo(c, name, cx, bottom, height, scale=1.0, rot=0.0, a=1.0, sx=1.0, sy=1.0):
    if a <= 0 or scale <= 0.001:
        return
    im = img(name, height)
    c.save()
    c.translate(cx, bottom)
    c.rotate(rot)
    c.scale(scale * sx, scale * sy)
    p = sk.Paint(AntiAlias=True)
    p.setAlphaf(cl(a))
    # ombre douce au sol
    sh = sk.Paint(AntiAlias=True, Color=alpha(0xFF3B1E6E, 0.16 * a),
                  MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 14))
    c.drawOval(sk.Rect.MakeXYWH(-im.width() * 0.36, -22, im.width() * 0.72, 40), sh)
    c.drawImage(im, -im.width() / 2, -im.height(), SAMP, p)
    c.restore()


# ---------- texte ----------
def fit(text, weight, size, maxw):
    f = font(weight, size)
    w = f.measureText(text)
    if w > maxw:
        size = size * maxw / w
        f = font(weight, round(size, 1))
    return f


def shader_h(x0, x1, cols):
    return sk.GradientShader.MakeLinear([(x0, 0), (x1, 0)], cols)


def words_line(c, t, text, y, size, t_in, t_out=None, weight=700, color=NAVY,
               grad=None, maxw=940, stagger=0.055, rise=46, cx=W / 2):
    """Une ligne centrée. Les mots arrivent vite d'en bas, sortent vers le haut."""
    if t < t_in - 0.01 or (t_out is not None and t > t_out + 0.5):
        return
    f = fit(text, weight, size, maxw)
    parts = text.split(" ")
    space = f.measureText(" ")
    widths = [f.measureText(p) for p in parts]
    total = sum(widths) + space * (len(parts) - 1)
    m = f.getMetrics()
    base = y + (-m.fAscent - m.fDescent) / 2 * 0.86
    x = cx - total / 2
    n = len(parts)
    for k, (p, w) in enumerate(zip(parts, widths)):
        a_in = eo5(ph(t, t_in + k * stagger, t_in + k * stagger + 0.34))
        dy = (1 - a_in) * rise
        a = a_in
        if t_out is not None:
            o = eio(ph(t, t_out + (n - 1 - k) * 0.03, t_out + (n - 1 - k) * 0.03 + 0.26))
            dy -= o * rise * 1.3
            a *= 1 - o
        if a > 0.002:
            paint = sk.Paint(AntiAlias=True)
            if grad:
                paint.setShader(shader_h(cx - total / 2, cx + total / 2, grad))
                paint.setAlphaf(a)
            else:
                paint.setColor(alpha(color, a))
            c.drawString(p, x, base + dy, f, paint)
        x += w + space


def text_c(c, text, x, y, size, weight=700, color=NAVY, a=1.0, grad=None, maxw=980):
    if a <= 0.002:
        return
    f = fit(text, weight, size, maxw)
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


def text_l(c, text, x, y, size, weight=600, color=NAVY, a=1.0):
    if a <= 0.002:
        return
    f = font(weight, size)
    m = f.getMetrics()
    c.drawString(text, x, y + (-m.fAscent - m.fDescent) / 2 * 0.86, f,
                 sk.Paint(AntiAlias=True, Color=alpha(color, a)))


# ---------- fond ----------
def background(c, t):
    c.clear(BG)
    glows = [
        (0xFFFBCFE8, 180 + 60 * math.sin(t * 0.5), 330 + 40 * math.cos(t * 0.4), 620),
        (0xFFDDD6FE, 900 + 50 * math.cos(t * 0.45), 760 + 60 * math.sin(t * 0.35), 700),
        (0xFFBFE3FE, 300 + 70 * math.sin(t * 0.3 + 1), 1560 + 50 * math.cos(t * 0.5), 720),
        (0xFFFCE7F3, 880 + 40 * math.sin(t * 0.4 + 2), 1780, 520),
    ]
    for col, x, y, r in glows:
        p = sk.Paint(AntiAlias=True)
        p.setShader(sk.GradientShader.MakeRadial((x, y), r, [alpha(col, 0.85), alpha(col, 0)]))
        c.drawCircle(x, y, r, p)


# ---------- logo-arbre ----------
TRUNK = ((256, 430), (256, 180))
BRANCHES = [((256, 330), (150, 240)), ((256, 280), (380, 200)),
            ((256, 230), (200, 130)), ((256, 180), (350, 100))]
LEAVES = [((150, 240), LEAF1), ((380, 200), LEAF1), ((200, 130), LEAF2), ((350, 100), LEAF2)]


def to_screen(pt, origin, s):
    return origin[0] + (pt[0] - 256) * s, origin[1] + (pt[1] - 256) * s


def stroke(c, p0, p1, prog, width, shader, a=1.0):
    if prog <= 0.001:
        return
    x = lerp(p0[0], p1[0], prog)
    y = lerp(p0[1], p1[1], prog)
    p = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=width,
                 StrokeCap=sk.Paint.kRound_Cap)
    p.setShader(shader)
    p.setAlphaf(cl(a))
    c.drawLine(p0[0], p0[1], x, y, p)


def tree_shader(origin, s):
    y0 = to_screen((256, 450), origin, s)[1]
    y1 = to_screen((256, 100), origin, s)[1]
    return sk.GradientShader.MakeLinear([(0, y0), (0, y1)], [RED, PURPLE])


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


def disk(c, x, y, r, color, a=1.0, shader=None, shadow=True):
    if r <= 0.5 or a <= 0:
        return
    if shadow:
        sp_ = sk.Paint(AntiAlias=True, Color=alpha(0xFF1E1B4B, 0.13 * a),
                       MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, r * 0.18 + 2))
        c.drawCircle(x, y + r * 0.12, r, sp_)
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


def sway(c, t, origin, s, fn):
    """Balancement doux de l'arbre autour de sa racine pendant le test et l'analyse."""
    amt = cl((t - 2.6) / 0.5) * (1 - cl((t - 7.3) / 0.3))
    rx, ry = to_screen((256, 430), origin, s)
    c.save()
    c.translate(rx, ry)
    c.rotate(2.2 * math.sin((t - 2.6) * 2.4) * amt)
    c.translate(-rx, -ry)
    fn()
    c.restore()


def draw_tree(c, t, origin, s, g, leaf_r=None, leaf_a=1.0, root_a=1.0, ticks=None, scan=None,
              skip_leaves=()):
    """g: dict trunk, b0..b3, l0..l3 (progrès 0..1), retract (0..1)."""
    sh = tree_shader(origin, s)
    w = 40 * s
    ret = g.get("retract", 0.0)
    # tronc : grandit de la racine vers le haut ; se rétracte vers la racine
    p0 = to_screen(TRUNK[0], origin, s)
    p1 = to_screen(TRUNK[1], origin, s)
    tp = g.get("trunk", 0) * (1 - ret)
    stroke(c, p0, p1, tp, w, sh)
    for k, (b0, b1) in enumerate(BRANCHES):
        bp = g.get(f"b{k}", 0) * (1 - ret)
        stroke(c, to_screen(b0, origin, s), to_screen(b1, origin, s), bp, w, sh)
    rx, ry = p0
    rr = 45 * s * g.get("root", 1.0)
    disk(c, rx, ry, rr, RED, root_a,
         shader=sk.GradientShader.MakeLinear([(0, ry + rr), (0, ry - rr)], [RED, RED2]))
    for k, (pt, col) in enumerate(LEAVES):
        if k in skip_leaves:
            continue
        lp = g.get(f"l{k}", 0)
        if lp <= 0:
            continue
        x, y = to_screen(pt, origin, s)
        y += math.sin(t * 2.2 + k * 1.3) * 3 * s * cl(lp)
        r = (leaf_r or 40 * s) * back(lp, 2.6)
        if ticks:
            r *= 1 + 0.12 * math.exp(-((t - ticks[k] - 0.08) / 0.09) ** 2)
        boost = 0.0
        if scan is not None:
            d = (scan - y) / 70.0
            boost = math.exp(-d * d) if d > -3 else 0.0
            r *= 1 + 0.16 * boost
        disk(c, x, y, r, col, leaf_a)
        if boost > 0.01:
            ring(c, x, y, r * (1.15 + 0.5 * boost), 5, CYAN, 0.7 * boost)
        if ticks:
            tq = ph(t, ticks[k], ticks[k] + 0.22)
            if 0 < tq < 1:
                ring(c, x, y, r * (1 + 0.6 * eo(tq)), 6, col, 0.7 * (1 - tq))
            tick(c, x, y, r, eo(tq))


# ---------- point d'interrogation (même grammaire de traits) ----------
QC = (540, 860)
QR = 150


def question(c, t):
    if t > 2.1:
        return
    # entrée en rotation + balancier amorti autour du haut du crochet
    sw = -24 * (1 - eo(ph(t, -0.12, 0.55))) + 7 * math.sin(t * 5.2) * math.exp(-1.2 * t) * cl(t / 0.4)
    sc = lerp(0.78, 1.0, eo(ph(t, -0.12, 0.6)))
    c.save()
    c.translate(QC[0], QC[1] - QR)
    c.rotate(sw)
    c.scale(sc, sc)
    c.translate(-QC[0], -(QC[1] - QR))
    _question(c, t)
    c.restore()


def _question(c, t):
    # dessin du crochet 0..0.5 s (déjà entamé à l'image 0), effacement 1.3..1.75
    draw = eo(ph(t, -0.12, 0.5))
    erase = eio(ph(t, 1.32, 1.78))
    if draw > erase:
        path = sk.Path()
        path.addArc(sk.Rect.MakeXYWH(QC[0] - QR, QC[1] - QR, 2 * QR, 2 * QR), 180, 270)
        path.lineTo(QC[0], QC[1] + QR + 70)
        meas = sk.PathMeasure(path, False)
        L = meas.getLength()
        seg = sk.Path()
        meas.getSegment(erase * L, draw * L, seg, True)
        p = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=88,
                     StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)
        p.setShader(sk.GradientShader.MakeLinear([(QC[0] - QR, QC[1] - QR), (QC[0] + QR, QC[1] + QR + 70)],
                                                 [INDIGO, VIOLET, PINK]))
        c.drawPath(seg, p)


ROOT_T1 = (540, 1050)  # origine du logo (centre du viewBox) pendant la pousse
S1 = 2.4


def falling_dot(t):
    """Position, rayon, couleur, déformation du point qui devient racine."""
    y_start = QC[1] + QR + 70 + 140
    root = to_screen((256, 430), ROOT_T1, S1)
    pop = back(ph(t, 0.30, 0.62), 2.2)
    r0 = 54 * pop
    if t < 1.30:
        b = abs(math.sin(max(0.0, t - 0.62) * 7.5)) * 34 * math.exp(-2.2 * max(0.0, t - 0.62))
        x_sw = 7 * math.sin(t * 5.2) * math.exp(-1.2 * t) * cl(t / 0.4) * 4.2
        return QC[0] - x_sw, y_start - b, r0, INDIGO, 1.0, 1.0
    if t < 1.46:  # anticipation : s'écrase, monte un peu
        q = eio(ph(t, 1.30, 1.46))
        return QC[0], y_start - 26 * q, r0, INDIGO, 1 + 0.14 * q, 1 - 0.16 * q
    if t < 1.80:  # chute
        q = ph(t, 1.46, 1.80)
        y = lerp(y_start - 26, root[1], q * q)
        r = lerp(r0, 45 * S1, eo(q))
        return QC[0], y, r, mixc(INDIGO, RED, q), 0.9, 1.12
    q = ph(t, 1.80, 2.1)
    sq = math.exp(-5 * q) * math.cos(q * 9)
    return QC[0], root[1], 45 * S1, RED, 1 + 0.24 * sq, 1 - 0.24 * sq


# ---------- cartes ----------
CARD_X0, CARD_X1 = 100, 980
CARD_H = 196
CARD_Y = [610, 850, 1090, 1330]
CARD_COL = [LEAF1, VIOLET, CYAN, PINK]
CARD_LBL = ["Fiches métiers", "Formations", "Offres d'emploi", "CV et lettre"]
CARD_SUB = [
    ["Infirmier·e", "Développeur·se", "Électricien·ne", "Graphiste", "Kiné", "Pilote de drone", "Fiches ROME"],
    ["BTS", "Licence", "CAP", "Alternance", "BUT", "Master", "Alternance"],
    ["Stage", "Alternance", "Job d'été", "CDI", "Apprentissage", "CDD", "Stage"],
    ["Modèle clair", "Mots-clés", "Accroche", "Expériences", "Lettre", "Relecture", "Lettre de motivation"],
]
ICON_R = 64


def icon(c, k, x, y, r, a=1.0):
    p = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=r * 0.13,
                 StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join,
                 Color=alpha(WHITE, a))
    if k == 0:  # mallette
        c.drawRoundRect(sk.Rect.MakeLTRB(x - r * .5, y - r * .25, x + r * .5, y + r * .4), r * .1, r * .1, p)
        c.drawRoundRect(sk.Rect.MakeLTRB(x - r * .18, y - r * .43, x + r * .18, y - r * .25), r * .06, r * .06, p)
        c.drawLine(x - r * .5, y + r * .05, x + r * .5, y + r * .05, p)
    elif k == 1:  # toque
        path = sk.Path()
        path.moveTo(x, y - r * .42)
        path.lineTo(x + r * .58, y - r * .15)
        path.lineTo(x, y + r * .12)
        path.lineTo(x - r * .58, y - r * .15)
        path.close()
        c.drawPath(path, p)
        c.drawLine(x - r * .3, y, x - r * .3, y + r * .3, p)
        c.drawLine(x + r * .3, y, x + r * .3, y + r * .3, p)
        c.drawLine(x - r * .3, y + r * .3, x + r * .3, y + r * .3, p)
    elif k == 2:  # loupe
        c.drawCircle(x - r * .08, y - r * .08, r * .3, p)
        c.drawLine(x + r * .14, y + r * .14, x + r * .42, y + r * .42, p)
    else:  # document
        c.drawRoundRect(sk.Rect.MakeLTRB(x - r * .34, y - r * .44, x + r * .34, y + r * .44), r * .08, r * .08, p)
        for j in range(3):
            c.drawLine(x - r * .18, y - r * .18 + j * r * .18, x + r * (.18 if j < 2 else .02),
                       y - r * .18 + j * r * .18, p)


def card_body(c, rect, rad, a=1.0, shadow=1.0):
    if a <= 0:
        return
    if shadow > 0:
        s = sk.Paint(AntiAlias=True, Color=alpha(0xFF312E81, 0.10 * a * shadow),
                     MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 22))
        c.drawRoundRect(rect.makeOffset(0, 14), rad, rad, s)
    c.drawRoundRect(rect, rad, rad, sk.Paint(AntiAlias=True, Color=alpha(WHITE, a)))


# ---------- confettis ----------
RNG = np.random.default_rng(7)
CONF = [(RNG.uniform(-1, 1), RNG.uniform(0.45, 1), RNG.uniform(10, 22),
         [INDIGO, VIOLET, PINK, CYAN, LEAF1, RED][i % 6], RNG.uniform(0, 6.28)) for i in range(46)]
DATA = [(RNG.integers(0, 4), RNG.uniform(5.5, 6.9), RNG.uniform(-60, 60)) for _ in range(26)]


# =====================================================================
def scene(t, i=None):
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    background(c, t)

    # ---------------- 0 · « Plus tard, je fais quoi ? » ----------------
    words_line(c, t, "Plus tard, je fais quoi ?", 400, 84, -0.18, 1.45, weight=700)
    question(c, t)

    # ---------------- 1-2 · arbre / test / analyse ----------------
    if t < 8.4:
        # recadrage 4.5..5.1 : l'arbre monte et rétrécit pour laisser la place à Cléo
        q = eio(ph(t, 4.45, 5.05))
        s = lerp(S1, 1.8, q)
        origin = (540, lerp(ROOT_T1[1], 800, q))
        g = {
            "trunk": eo(ph(t, 1.84, 2.22)),
            "b0": eo(ph(t, 1.98, 2.30)), "b1": eo(ph(t, 2.10, 2.42)),
            "b2": eo(ph(t, 2.22, 2.54)), "b3": eo(ph(t, 2.30, 2.62)),
            "retract": eio(ph(t, 7.55, 7.95)),
        }
        pops = [2.30, 2.42, 2.54, 2.62]
        for k in range(4):
            g[f"l{k}"] = ph(t, pops[k], pops[k] + 0.30)
        g["root"] = 1 - eio(ph(t, 7.8, 8.1))
        ticks = [2.9, 3.25, 3.6, 3.95]
        scan = lerp(380, 1200, eio(ph(t, 5.45, 6.55))) if 5.4 < t < 6.6 else None
        if t >= 1.80:
            # à partir de 7.6 s les feuilles appartiennent aux cartes : on les cache ici
            hide = tuple(range(4)) if t >= 7.62 else ()
            # écrasement de la racine à l'impact
            if t < 2.1:
                _, _, _, _, sx, sy = falling_dot(t)
                c.save()
                rx, ry = to_screen((256, 430), origin, s)
                c.translate(rx, ry + 45 * s)
                c.scale(sx, sy)
                c.translate(-rx, -(ry + 45 * s))
                sway(c, t, origin, s, lambda: draw_tree(c, t, origin, s, g, ticks=ticks, scan=scan, skip_leaves=hide))
                c.restore()
            else:
                sway(c, t, origin, s, lambda: draw_tree(c, t, origin, s, g, ticks=ticks, scan=scan, skip_leaves=hide))
            # onde d'impact
            rq = ph(t, 1.80, 2.4)
            if 0 < rq < 1:
                rx, ry = to_screen((256, 430), origin, s)
                ring(c, rx, ry, 45 * s * (1 + 1.6 * eo(rq)), 10 * (1 - rq), RED, 0.6 * (1 - rq))
            # flux de données vers l'ordinateur de Cléo
            for k, t0, off in DATA:
                u = ph(t, t0, t0 + 0.75)
                if 0 < u < 1:
                    lx, ly = to_screen(LEAVES[k][0], origin, s)
                    tx, ty = 540 + off * 0.3, 1430
                    cxp, cyp = (lx + tx) / 2 + off * 2.5, min(ly, ty) - 40
                    e = eio(u)
                    x = (1 - e) ** 2 * lx + 2 * (1 - e) * e * cxp + e * e * tx
                    y = (1 - e) ** 2 * ly + 2 * (1 - e) * e * cyp + e * e * ty
                    disk(c, x, y, 9 * (1 - 0.5 * u), CYAN, math.sin(math.pi * u), shadow=False)
        else:
            x, y, r, col, sx, sy = falling_dot(t)
            if r > 0.5:
                c.save()
                c.translate(x, y + r)
                c.scale(sx, sy)
                disk(c, 0, -r, r, col)
                c.restore()
        words_line(c, t, "Un test de 5 minutes", 400, 84, 2.02, 4.35, weight=700)
        # barre de progression du test
        pa = eo(ph(t, 2.4, 2.7)) * (1 - eio(ph(t, 4.25, 4.5)))
        if pa > 0:
            bw = 520
            c.drawLine(540 - bw / 2, 500, 540 + bw / 2, 500, sk.Paint(
                AntiAlias=True, StrokeWidth=18, StrokeCap=sk.Paint.kRound_Cap, Color=alpha(0xFFE2E8F0, pa)))
            fill = sum(eo(ph(t, tk, tk + 0.25)) for tk in [2.9, 3.25, 3.6, 3.95]) / 4
            if fill > 0:
                pp = sk.Paint(AntiAlias=True, StrokeWidth=18, StrokeCap=sk.Paint.kRound_Cap)
                pp.setShader(shader_h(540 - bw / 2, 540 + bw / 2, [INDIGO, VIOLET, PINK]))
                pp.setAlphaf(pa)
                c.drawLine(540 - bw / 2, 500, 540 - bw / 2 + bw * fill, 500, pp)
        words_line(c, t, "L'IA Cléo analyse ton profil", 300, 74, 4.75, 7.35, weight=700)
        # Cléo à l'ordinateur
        if 4.7 < t < 8.0:
            e_in = back(ph(t, 4.75, 5.3), 1.6)
            e_out = ei(ph(t, 7.35, 7.75))
            y = lerp(H + 760, 1890, e_in) + e_out * 900
            bob = math.sin((t - 5.3) * 5.0) * 4 if t > 5.3 else 0
            cleo(c, "ordinateur", 540, y + bob, 700)

    # ---------------- 3 · les feuilles deviennent des cartes ----------------
    if 7.55 <= t < 11.6:
        old_origin, old_s = (540, 800), 1.8
        exit_others = eio(ph(t, 10.85, 11.25))
        words_line(c, t, "Ta voie, concrètement", 400, 84, 8.0, 10.7, weight=700)
        for k in range(4):
            t0 = 7.62 + k * 0.07
            u = eo5(ph(t, t0, t0 + 0.55))
            sx, sy = to_screen(LEAVES[k][0], old_origin, old_s)
            tx, ty = CARD_X0 + 24 + ICON_R, CARD_Y[k]
            # vol en arc
            mx, my = (sx + tx) / 2 - 140, (sy + ty) / 2 - 60
            x = (1 - u) ** 2 * sx + 2 * (1 - u) * u * mx + u * u * tx
            y = (1 - u) ** 2 * sy + 2 * (1 - u) * u * my + u * u * ty
            r = lerp(72, ICON_R, u)
            col = mixc(LEAVES[k][1], CARD_COL[k], eo(ph(t, t0 + 0.2, t0 + 0.55)))
            # carte qui s'étire depuis la pastille
            ex = eo5(ph(t, t0 + 0.45, t0 + 0.85))
            if k == 3:
                dx, a = 0.0, 1.0
            else:
                dx = exit_others * (-1300 if k % 2 == 0 else 1300)
                a = 1.0
            if k == 3 and t >= 11.0:
                continue  # la carte CV est reprise par la scène 4
            c.save()
            c.translate(dx, 0)
            if ex > 0:
                left = tx - ICON_R - 24
                right = lerp(tx + ICON_R + 24, CARD_X1, ex)
                rect = sk.Rect.MakeLTRB(left, ty - CARD_H / 2 * lerp(0.75, 1, ex),
                                        right, ty + CARD_H / 2 * lerp(0.75, 1, ex))
                card_body(c, rect, 46, a)
                tx0 = tx + ICON_R + 40
                la = eo(ph(t, t0 + 0.65, t0 + 0.95))
                c.save()
                c.clipRect(rect)
                text_l(c, CARD_LBL[k], tx0 + (1 - la) * 40, ty - 26, 50, 700, NAVY, la)
                # alternatives rapides sur une grille fixe
                subs = CARD_SUB[k]
                if t < 9.0:
                    j = 0
                else:
                    j = min(len(subs) - 1, int((t - 9.0 - k * 0.05) / 0.2))
                    j = max(j, 0)
                text_l(c, subs[j], tx0 + (1 - la) * 40, ty + 34, 38, 500, col, la)
                c.restore()
            disk(c, x, y, r, col, a, shadow=ex <= 0)
            icon(c, k, x, y, r, eo(ph(t, t0 + 0.4, t0 + 0.7)))
            c.restore()
        # focus qui saute de carte en carte (9.0 -> 10.45) puis se pose sur CV
        hops = [9.0, 9.4, 9.8, 10.2]
        fa = eo(ph(t, 8.95, 9.15)) * (1 - eio(ph(t, 10.75, 10.95)))
        if fa > 0:
            fy = CARD_Y[0]
            for k in range(1, 4):
                fy = lerp(fy, CARD_Y[k], back(ph(t, hops[k] - 0.02, hops[k] + 0.26), 1.4))
            rect = sk.Rect.MakeLTRB(CARD_X0 - 10, fy - CARD_H / 2 - 10, CARD_X1 + 10, fy + CARD_H / 2 + 10)
            fp = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=8)
            fp.setShader(shader_h(CARD_X0, CARD_X1, [INDIGO, VIOLET, PINK]))
            fp.setAlphaf(fa)
            c.drawRoundRect(rect, 54, 54, fp)
        # Cléo prend des notes pendant que les cartes défilent
        cq = back(ph(t, 8.55, 9.0), 1.6)
        cx_out = eio(ph(t, 10.7, 11.05))
        if cq > 0:
            cleo(c, "carnet-idee", 830 + cx_out * 600, 1905 + (1 - cq) * 520 - abs(math.sin(t * 4.4)) * 10, 440,
                 rot=2.5 * math.sin(t * 2.2))
        # tape du doigt sur la carte CV
        tq = ph(t, 10.5, 10.85)
        if 0 < tq < 1:
            ring(c, 760, CARD_Y[3], 30 + 70 * eo(tq), 8, PINK, 0.8 * (1 - tq))
            disk(c, 760, CARD_Y[3], 26 * (1 - tq), alpha(PINK, 0.5), 0.5 * (1 - tq), shadow=False)

    # ---------------- 4 · CV, lettre, entretien ----------------
    if 11.0 <= t < 14.4:
        m = eo5(ph(t, 11.0, 11.55))
        shrink = eio(ph(t, 13.95, 14.3))
        src = (CARD_X0, CARD_Y[3] - CARD_H / 2, CARD_X1, CARD_Y[3] + CARD_H / 2)
        dst = (200, 560, 880, 1420)
        L, T, R, B = [lerp(a_, b_, m) for a_, b_ in zip(src, dst)]
        cxm, cym = (L + R) / 2, (T + B) / 2
        sc = (1 - shrink) * (0.97 + 0.03 * eio(ph(t, 11.5, 13.9)))
        c.save()
        c.translate(cxm, cym)
        c.scale(sc, sc)
        c.translate(-cxm, -cym)
        # lettre derrière, qui glisse
        lq = eo5(ph(t, 12.35, 12.8))
        if lq > 0:
            c.save()
            c.translate(cxm + 70 * lq, cym - 30 * lq)
            c.rotate(7 * lq)
            r2 = sk.Rect.MakeLTRB(L - cxm, T - cym, R - cxm, B - cym)
            card_body(c, r2, 34, lq)
            for j in range(7):
                ww = [0.78, 0.86, 0.7, 0.82, 0.6, 0.84, 0.4][j]
                p = sk.Paint(AntiAlias=True, Color=alpha(0xFFE2E8F0, lq), StrokeWidth=18,
                             StrokeCap=sk.Paint.kRound_Cap)
                x0 = r2.left() + 70 + 140 * (j == 0)
                c.drawLine(x0, r2.top() + 300 + j * 62, r2.left() + 70 + (r2.width() - 140) * ww,
                           r2.top() + 300 + j * 62, p)
            c.restore()
        rect = sk.Rect.MakeLTRB(L, T, R, B)
        card_body(c, rect, lerp(46, 34, m))
        # contenu du CV
        ax, ay = lerp(CARD_X0 + 24 + ICON_R, L + 140, m), lerp(CARD_Y[3], T + 150, m)
        disk(c, ax, ay, lerp(ICON_R, 74, m), PINK, shadow=False)
        icon(c, 3, ax, ay, lerp(ICON_R, 74, m), 1 - m)
        if m > 0.3:
            # silhouette dans l'avatar
            av = eo(ph(t, 11.3, 11.6))
            c.drawCircle(ax, ay - 14, 22 * av, sk.Paint(AntiAlias=True, Color=alpha(WHITE, 0.95)))
            c.save()
            c.clipPath(sk.Path().addCircle(ax, ay, 74))
            c.drawCircle(ax, ay + 52, 42 * av, sk.Paint(AntiAlias=True, Color=alpha(WHITE, 0.95)))
            c.restore()
            bars = [(L + 250, T + 120, 0.5, NAVY, 30), (L + 250, T + 172, 0.36, GRAY, 20)]
            for j, (x0, y0, ww, col, sw) in enumerate(bars):
                g_ = eo(ph(t, 11.4 + j * 0.08, 11.75 + j * 0.08))
                c.drawLine(x0, y0, x0 + (R - L - 300) * ww * g_ / 0.5 * 0.5, y0,
                           sk.Paint(AntiAlias=True, Color=col, StrokeWidth=sw, StrokeCap=sk.Paint.kRound_Cap))
            # section titres en dégradé + lignes
            for j in range(9):
                yy = T + 300 + j * 66
                g_ = eo(ph(t, 11.55 + j * 0.07, 11.85 + j * 0.07))
                head = j in (0, 4)
                if head:
                    p = sk.Paint(AntiAlias=True, StrokeWidth=22, StrokeCap=sk.Paint.kRound_Cap)
                    p.setShader(shader_h(L + 70, L + 330, [INDIGO, PINK]))
                    c.drawLine(L + 70, yy, L + 70 + 260 * g_, yy, p)
                else:
                    ww = [0, .84, .72, .8, 0, .76, .86, .6, .7][j]
                    xe = L + 70 + (R - L - 140) * ww * g_
                    c.drawLine(L + 70, yy, xe, yy,
                               sk.Paint(AntiAlias=True, Color=0xFFE2E8F0, StrokeWidth=16,
                                        StrokeCap=sk.Paint.kRound_Cap))
                    if 0 < g_ < 1:
                        disk(c, xe, yy, 13, PINK, shadow=False)
            # coche « prêt »
            ok = ph(t, 12.0, 12.3)
            if ok > 0:
                disk(c, R - 90, T + 140, 46 * back(ok, 2.4), LEAF1, shadow=False)
                tick(c, R - 90, T + 140, 46, eo(ph(t, 12.1, 12.4)))
        c.restore()
        # bulles d'entretien
        b1 = back(ph(t, 12.9, 13.2), 1.8) * (1 - shrink)
        b2 = back(ph(t, 13.35, 13.65), 1.8) * (1 - shrink)
        if b1 > 0:
            c.save()
            c.translate(330, 1500)
            c.scale(b1, b1)
            r_ = sk.Rect.MakeLTRB(-230, -62, 300, 62)
            p = sk.Paint(AntiAlias=True)
            p.setShader(shader_h(-230, 300, [VIOLET, PINK]))
            c.drawRoundRect(r_, 62, 62, p)
            text_c(c, "Pourquoi ce métier ?", 35, 0, 44, 600, WHITE)
            c.restore()
        if b2 > 0:
            c.save()
            c.translate(740, 1650)
            c.scale(b2, b2)
            card_body(c, sk.Rect.MakeLTRB(-150, -56, 150, 56), 56)
            for j in range(3):
                bounce = max(0, math.sin((t - 13.5) * 9 - j * 0.9)) * 12
                disk(c, -50 + j * 50, -bounce, 14, mixc(INDIGO, PINK, j / 2), shadow=False)
            c.restore()
        words_line(c, t, "Ton CV et ta lettre", 400, 84, 11.2, 12.7, weight=700)
        words_line(c, t, "Entraîne-toi à l'entretien", 400, 80, 12.95, 14.0, weight=700)

    # ---------------- 5 · coach 24h/24 ----------------
    if 14.0 <= t < 16.8:
        cxr, cyr, R0 = 540, 1080, 360
        zoom = ei(ph(t, 16.3, 16.65))
        rr = R0 * (1 + 2.4 * zoom)
        draw = eo(ph(t, 14.25, 15.25))
        a_r = 1 - ph(t, 16.45, 16.65)
        if draw > 0:
            rect = sk.Rect.MakeXYWH(cxr - rr, cyr - rr, 2 * rr, 2 * rr)
            track = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=26 * (1 + zoom),
                             Color=alpha(0xFFE9E5FF, a_r))
            c.drawCircle(cxr, cyr, rr, track)
            p = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=26 * (1 + zoom),
                         StrokeCap=sk.Paint.kRound_Cap)
            p.setShader(sk.GradientShader.MakeSweep(cxr, cyr, [MAGENTA, CYAN, MAGENTA]))
            p.setAlphaf(a_r)
            c.drawArc(rect, -90, 360 * draw, False, p)
            # graduations horaires
            sat = (-90 + 360 * draw + max(0, t - 15.25) * 260) % 360
            for h in range(12):
                hq = back(ph(t, 14.35 + h * 0.06, 14.6 + h * 0.06), 2.5)
                dd = ((sat - (h * 30 - 90) + 180) % 360) - 180
                hq *= 1 + 0.8 * math.exp(-(dd / 14) ** 2) * cl((t - 14.5) * 3)
                ang = math.radians(h * 30 - 90)
                x = cxr + math.cos(ang) * (rr - 62 * (1 + zoom))
                y = cyr + math.sin(ang) * (rr - 62 * (1 + zoom))
                disk(c, x, y, (9 if h % 3 else 14) * hq * (1 + zoom),
                     [LEAF1, VIOLET, CYAN, PINK][h % 4], a_r, shadow=False)
            # satellite qui tourne (aiguille)
            ang = math.radians(-90 + 360 * draw + max(0, t - 15.25) * 260)
            disk(c, cxr + math.cos(ang) * rr, cyr + math.sin(ang) * rr, 26 * (1 + zoom), WHITE, a_r)
            disk(c, cxr + math.cos(ang) * rr, cyr + math.sin(ang) * rr, 15 * (1 + zoom), PINK, a_r,
                 shadow=False)
        # Cléo présente au centre
        ci = back(ph(t, 14.4, 14.85), 1.7)
        co = eio(ph(t, 16.2, 16.5))
        cleo(c, "presente", 540, 1370 + co * 120 - abs(math.sin((t - 14.8) * 3.6)) * 14 * cl(t - 14.8),
             560, scale=ci * (1 - co), a=1 - co, rot=3 * math.sin((t - 14.8) * 1.8) * cl(t - 14.8))
        words_line(c, t, "Un coach 24h/24", 400, 90, 14.2, 16.15, weight=700)

    # ---------------- 6 · 100 % gratuit ----------------
    if 16.35 <= t < 19.2:
        s_in = ph(t, 16.4, 16.72)
        sc = lerp(1.9, 1.0, eo5(s_in)) + 0.05 * math.exp(-8 * max(0, t - 16.72)) * math.sin(
            max(0, t - 16.72) * 20)
        out = eio(ph(t, 18.6, 18.95))
        a = cl(s_in * 3) * (1 - out)
        c.save()
        c.translate(540, 860 - out * 140)
        c.scale(sc, sc)
        text_c(c, "100 %", 0, -30, 250, 900, a=a, grad=[INDIGO, VIOLET, PINK])
        text_c(c, "gratuit", 0, 170, 170, 800, NAVY, a)
        c.restore()
        words_line(c, t, "Sans abonnement, sans carte bancaire", 1215, 46, 16.85, 18.55,
                   weight=500, color=GRAY, maxw=900)
        # confettis
        for dx, sp_, size, col, ph0 in CONF:
            u = t - 16.5
            if 0 < u < 2.2:
                x = 540 + dx * 620 * (1 - math.exp(-2.6 * u))
                y = 860 - sp_ * 900 * u + 700 * u * u
                rot = ph0 + u * 7
                aa = cl(1.8 - u) * (1 - out)
                c.save()
                c.translate(x, y)
                c.rotate(math.degrees(rot))
                c.drawRoundRect(sk.Rect.MakeXYWH(-size / 2, -size / 4, size, size / 2), 4, 4,
                                sk.Paint(AntiAlias=True, Color=alpha(col, aa)))
                c.restore()
        # Cléo fait la fête
        ce = back(ph(t, 16.75, 17.15), 1.6)
        hop = abs(math.sin(max(0, t - 17.15) * 6.0)) * 46 * math.exp(-0.6 * max(0, t - 17.15))
        cleo(c, "celebre", 540, 1890 + (1 - ce) * 700 + out * 600 - hop, 560)

    # ---------------- 7 · signature ----------------
    if t >= 18.75:
        origin, s = (540, 700), 1.1
        g = {
            "trunk": eo(ph(t, 18.85, 19.15)),
            "b0": eo(ph(t, 18.98, 19.25)), "b1": eo(ph(t, 19.05, 19.32)),
            "b2": eo(ph(t, 19.12, 19.39)), "b3": eo(ph(t, 19.18, 19.45)),
            "root": back(ph(t, 18.8, 19.05), 2.0),
        }
        for k, t0 in enumerate([19.25, 19.32, 19.39, 19.45]):
            g[f"l{k}"] = ph(t, t0, t0 + 0.28)
        draw_tree(c, 0.0, origin, s, g)  # temps figé : pas de flottement à la fin
        # mot-symbole : lettres décalées
        word = "CléAvenir"
        f = font(800, 128)
        wsum = f.measureText(word)
        x = 540 - wsum / 2
        m = f.getMetrics()
        base = 1130 + (-m.fAscent - m.fDescent) / 2 * 0.86
        for k, ch in enumerate(word):
            q = eo5(ph(t, 19.45 + k * 0.035, 19.8 + k * 0.035))
            p = sk.Paint(AntiAlias=True, Color=alpha(NAVY, q))
            c.drawString(ch, x, base + (1 - q) * 60, f, p)
            x += f.measureText(ch)
        # pilule URL
        pq = back(ph(t, 19.85, 20.25), 1.7)
        if pq > 0:
            c.save()
            c.translate(540, 1290)
            c.scale(pq, pq)
            rect = sk.Rect.MakeLTRB(-250, -54, 250, 54)
            p = sk.Paint(AntiAlias=True)
            p.setShader(shader_h(-250, 250, [INDIGO, VIOLET, PINK]))
            c.drawRoundRect(rect, 54, 54, p)
            text_c(c, "cleavenir.com", 0, 0, 52, 700, WHITE)
            c.restore()
        ce = back(ph(t, 19.7, 20.2), 1.5)
        cleo(c, "bienvenue", 540, 1900 + (1 - ce) * 650, 500)

    return surf.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)[:, :, :3].copy()


# ---------- rendu ----------
def samples(t):
    fast = [(1.44, 1.84), (4.45, 5.3), (7.55, 8.5), (10.8, 11.55), (13.95, 14.3), (16.3, 16.8),
            (18.6, 19.0)]
    return 3 if any(a <= t <= b for a, b in fast) else 1


SFX = {k: A / f"sfx-{k}.mp3" for k in ["whoosh", "snap", "bubble", "scan", "click", "ting", "success"]}


@lru_cache(None)
def onset_ms(path):
    raw = sp.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "48000",
                           "-f", "f32le", "pipe:1"])
    y = np.abs(np.frombuffer(raw, "<f4"))
    k = int(np.argmax(y[:48000 // 2]))
    return k / 48.0


def cue(name, t, db=-6, pan=0.0, action=""):
    f = SFX[name]
    dur = float(sp.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(f)]))
    return st.Cue(str(f), round(t * FPS), onset_ms(f), 0.0, dur - 0.01, db, action, pan)


def cues():
    c = [cue("whoosh", 0.05, -12, 0, "ouverture"),
         cue("whoosh", 1.5, -11, 0, "le point tombe"),
         cue("snap", 1.80, -4, 0, "impact racine")]
    for k, (tt, x) in enumerate(zip([2.30, 2.42, 2.54, 2.62], [150, 380, 200, 350])):
        c.append(cue("bubble", tt + 0.08, -10, (x - 256) / 260, f"feuille {k + 1}"))
    for k, tt in enumerate([2.9, 3.25, 3.6, 3.95]):
        c.append(cue("click", tt + 0.1, -12, 0, f"coche {k + 1}"))
    c += [cue("whoosh", 4.5, -12, 0, "recadrage"),
          cue("ting", 5.15, -12, 0.1, "Cléo arrive"),
          cue("scan", 5.5, -10, 0, "analyse IA"),
          cue("whoosh", 7.62, -8, -0.3, "feuilles -> cartes")]
    for k in range(4):
        c.append(cue("snap", 7.62 + k * 0.07 + 0.55, -14, 0.2, f"carte {k + 1}"))
    for j in range(7):
        c.append(cue("click", 9.0 + j * 0.2, -20, 0, "alternatives"))
    c += [cue("click", 10.5, -8, 0.4, "tap CV"),
          cue("whoosh", 10.85, -10, 0, "sortie cartes"),
          cue("ting", 12.05, -10, 0.5, "CV prêt"),
          cue("bubble", 12.92, -8, -0.4, "question"),
          cue("bubble", 13.38, -10, 0.4, "réponse"),
          cue("whoosh", 13.95, -11, 0, "vers horloge"),
          cue("ting", 15.25, -11, 0, "horloge complète"),
          cue("whoosh", 16.25, -7, 0, "zoom"),
          cue("success", 16.45, -11, 0, "100 % gratuit"),
          cue("whoosh", 18.62, -12, 0, "vers signature"),
          cue("bubble", 19.3, -12, 0, "feuilles logo"),
          cue("ting", 19.86, -12, 0, "cleavenir.com")]
    return c


# Musique : « Future Bass » de prettyjohn1 (Pixabay, licence Pixabay, sans Content ID)
# https://pixabay.com/music/future-bass-future-bass-523169/  140 BPM, temps = 0.035 + k * 60/140.
# Montage sur les mesures : l'intro (montée sans basse) dure jusqu'au drop à 13.75 s de la source.
# On répète 2 mesures de l'intro pour que le drop tombe sur « 100 % gratuit » (16.40 s du film),
# puis, 2 mesures après le drop, on saute au dernier coup du morceau (54.89 s) posé sur l'apparition
# de « cleavenir.com » : la queue du morceau sert de vraie fin.
MUSIC = A / "music-pixabay-future-bass.mp3"


def score():
    beat = 60 / 140
    bar = 4 * beat
    f2 = round(6.112 * FPS)                     # retour en arrière de 2 mesures
    src2 = 0.779 + f2 / FPS - 2 * bar
    f3 = round((16.40 + 2 * bar) * FPS)         # 2 mesures après le drop
    src3 = src2 + (f3 - f2) / FPS + 22 * bar    # dernier coup du morceau (54.89 s)
    edits = [(0, 0.779), (f2, src2), (f3, src3)]
    return st.music_cut(str(MUSIC), edits, DUR, FPS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--finish", action="store_true")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--stop", type=int)
    ap.add_argument("--picture", default=str(OUT / "picture.mp4"))
    ap.add_argument("--output", default=str(OUT / "cleavenir-pub-9x16-cinetic.mp4"))
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.stills:
        import cv2 as cv
        for s in a.stills.split(","):
            im = scene(float(s))
            cv.imwrite(str(OUT / f"still_{float(s):05.2f}.png"), cv.cvtColor(im, cv.COLOR_RGB2BGR))
        print("ok")
    if a.render:
        st.render(scene, a.picture, DUR, width=W, height=H, fps=FPS, samples=samples, shutter=0.4,
                  threads=4, start=a.start, stop=a.stop,
                  check=lambda i: print(f"{i}/{int(DUR * FPS)}", flush=True) if i % 60 == 0 else None)
    if a.finish:
        st.finish(a.picture, a.output, DUR, FPS, score(), cues(), fade=0.6,
                  lufs=-14.5, log=str(OUT / "cues.json"))
        print(a.output)


if __name__ == "__main__":
    main()
