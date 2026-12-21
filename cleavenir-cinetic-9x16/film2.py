"""CléAvenir · « typo cinétique » 9:16 (1080x1920, 60 i/s, ~15.4 s), Cinetic v3.

Inspirée du format de la vidéo TikTok envoyée le 21/12 (phrases courtes sur aplats de
couleur, pastilles d'icônes glissées dans les phrases, icônes en orbite, logo début/fin),
avec un design original CléAvenir. Trois règles de mouvement reprises de cette vidéo :
  - vitesse-fouets : chaque changement de plan est un fouetté (speed ramp + flou directionnel),
  - stabilisation : aucune secousse, caméra verrouillée, seuls les éléments bougent,
  - mouvement fluide : rien n'est jamais à l'arrêt (dérive lente entre deux temps forts).
Tout est calé sur la grille de la musique (140 BPM, 1 mesure = 1,714 s).

    python film2.py --stills 0.8,2.8,4.4,6.2,7.6,9.4,11.2,14.5
    python film2.py --render --finish   (supprimer out/cues2.json et le master avant de refaire)
    Les 3 règles réutilisables sont dans ../outils-video/regles_mouvement.py
"""
import argparse
import math

import numpy as np
import skia as sk

import film as F
from film import (A, OUT, NAVY, GRAY, WHITE, INDIGO, VIOLET, PINK, CYAN, LEAF1, LEAF2, RED,
                  cl, ph, eo, eo5, eio, back, lerp, alpha, font, img, disk, icon, tick,
                  draw_tree, st)

W, H, FPS = 1080, 1920, 60
BEAT = 60 / 140
BAR = 4 * BEAT
DUR = round(9 * BAR, 3)          # 15.429 s
B = [k * BAR for k in range(10)]  # lignes de mesure du film


def beat(n):
    return n * BEAT


# ---------- fonds ----------
def bg_fill(c, kind, t):
    if kind == "violet":
        p = sk.Paint()
        p.setShader(sk.GradientShader.MakeLinear([(0, 0), (W * .4, H)], [INDIGO, VIOLET]))
        c.drawRect(sk.Rect.MakeWH(W, H), p)
        glow = sk.Paint()
        gx = 540 + 220 * math.sin(t * 0.7)
        glow.setShader(sk.GradientShader.MakeRadial((gx, 1500), 900, [alpha(PINK, .45), alpha(PINK, 0)]))
        c.drawRect(sk.Rect.MakeWH(W, H), glow)
        # feuilles lumineuses qui montent en continu (le fond respire)
        for k in range(26):
            sx = (k * 0.618034) % 1.0
            sy = (k * 0.414214) % 1.0
            yy = (sy * (H + 300) - t * (140 + 60 * (k % 3))) % (H + 300) - 150
            xx = sx * W + 40 * math.sin(t * 1.3 + k)
            r = 8 + 10 * (k % 4)
            disk(c, xx, yy, r, WHITE, 0.10 + 0.05 * (k % 3), shadow=False)
    elif kind == "navy":
        c.clear(NAVY)
        glow = sk.Paint()
        glow.setShader(sk.GradientShader.MakeRadial((540 + 120 * math.sin(t), 960), 900,
                                                    [alpha(0xFF1E2A6E, .9), alpha(NAVY, 0)]))
        c.drawRect(sk.Rect.MakeWH(W, H), glow)
    elif kind == "pink":
        p = sk.Paint()
        p.setShader(sk.GradientShader.MakeLinear([(0, 0), (W, H)], [VIOLET, PINK]))
        c.drawRect(sk.Rect.MakeWH(W, H), p)
    else:  # blanc
        c.clear(0xFFF8FAFC)
        for col, x, y, r in ((0xFFFBCFE8, 160, 300, 600), (0xFFDDD6FE, 940, 1650, 700)):
            p = sk.Paint()
            p.setShader(sk.GradientShader.MakeRadial((x + 40 * math.sin(t), y), r, [alpha(col, .8), alpha(col, 0)]))
            c.drawCircle(x, y, r, p)


# ---------- ligne de mots + pastilles qui se recentre en douceur ----------
def word_w(text, size, weight):
    return font(weight, size).measureText(text)


def row(c, t, items, y, gap=22, cx=W / 2, shift=0.0):
    """items: (kind, payload, t_in, extra). kind 'w' = mot (text,size,weight,color),
    kind 'chip' = (width, height, draw_fn). La largeur entre en douceur : la ligne glisse."""
    widths, prog = [], []
    for kind, pay, t_in, *rest in items:
        if kind == "w":
            p = eo5(ph(t, t_in, t_in + 0.32))
            w = word_w(pay[0], pay[1], pay[2])
        else:  # la pastille pousse les mots avec le même rebond que son échelle
            p = max(0.0, back(ph(t, t_in, t_in + 0.34), 2.2))
            w = pay[0]
        widths.append(w * p)
        prog.append(p)
    total = sum(widths) + gap * max(0, sum(1 for p in prog if p > 0.01) - 1)
    x = cx - total / 2 + shift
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
                paint.setShader(F.shader_h(x, x + w, [INDIGO, VIOLET, PINK]))
                paint.setAlphaf(p)
            c.save()
            c.clipRect(sk.Rect.MakeLTRB(x - 4, y - size * 1.2, x + w + 8, y + size * 1.2))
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


def caret(c, t, x, y, h, a=1.0):
    if a <= 0:
        return
    blink = 0.55 + 0.45 * math.cos(t * 9)
    c.drawRoundRect(sk.Rect.MakeXYWH(x - 4, y - h / 2, 8, h), 4, 4,
                    sk.Paint(AntiAlias=True, Color=alpha(WHITE, a * blink)))


# ---------- pastilles ----------
def chip_tree(c, t, cw, ch):
    c.drawRoundRect(sk.Rect.MakeXYWH(-cw / 2, -ch / 2, cw, ch), ch / 2, ch / 2,
                    sk.Paint(AntiAlias=True, Color=WHITE))
    g = {k: 1.0 for k in ("trunk", "b0", "b1", "b2", "b3", "l0", "l1", "l2", "l3")}
    sway = 4 * math.sin(t * 3)
    c.save()
    c.rotate(sway)
    draw_tree(c, 0.0, (0, 4), ch / 640, g)
    c.restore()


def chip_time(c, t, cw, ch):
    c.drawRoundRect(sk.Rect.MakeXYWH(-cw / 2, -ch / 2, cw, ch), ch / 2, ch / 2,
                    sk.Paint(AntiAlias=True, Color=WHITE))
    # petit chrono qui tourne
    cx = -cw / 2 + ch / 2 + 6
    disk(c, cx, 0, ch * 0.34, PINK, shadow=False)
    ang = t * 6
    c.drawLine(cx, 0, cx + math.cos(ang) * ch * .22, math.sin(ang) * ch * .22,
               sk.Paint(AntiAlias=True, Color=WHITE, StrokeWidth=5, StrokeCap=sk.Paint.kRound_Cap))
    F.text_l(c, "5 min", cx + ch * 0.48, 0, ch * 0.5, 700, NAVY)


def chip_cleo(c, t, cw, ch):
    r = ch / 2
    disk(c, 0, 0, r + 6, WHITE, shadow=True)
    p = sk.Paint(AntiAlias=True)
    p.setShader(sk.GradientShader.MakeLinear([(0, -r), (0, r)], [0xFFFDE68A, 0xFFF9A8D4]))
    c.drawCircle(0, 0, r, p)
    im = img("presente", 520)
    c.save()
    c.clipPath(sk.Path().addCircle(0, 0, r))
    c.rotate(5 * math.sin(t * 4))
    c.drawImage(im, -im.width() / 2 + 10, -r * 0.92, F.SAMP)
    c.restore()


def chip_metier(c, t, cw, ch):
    c.drawRoundRect(sk.Rect.MakeXYWH(-cw / 2, -ch / 2, cw, ch), 26, 26,
                    sk.Paint(AntiAlias=True, Color=alpha(WHITE, .14)))
    disk(c, -cw / 2 + ch / 2, 0, ch * .36, LEAF1, shadow=False)
    icon(c, 0, -cw / 2 + ch / 2, 0, ch * .36)
    F.text_l(c, "Fiches métiers", -cw / 2 + ch * .95, 0, ch * .36, 600, WHITE)


# ---------- circuit (plan 2) ----------
NODES = [(170, 600, LEAF1, 0), (880, 700, VIOLET, 1), (220, 1330, CYAN, 2), (900, 1250, PINK, 3)]


def circuit(c, t, a0):
    draw = eo(ph(t, B[1] - 0.05, B[1] + 0.6))
    if a0 <= 0 or draw <= 0:
        return
    lp = sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=4,
                  Color=alpha(WHITE, .28 * a0), StrokeCap=sk.Paint.kRound_Cap)
    for k, (x, y, col, ic) in enumerate(NODES):
        # chemin orthogonal du nœud vers le texte
        tx = 540 + (-1 if x < 540 else 1) * 300
        ty = 960 + (-1 if y < 960 else 1) * 70
        path = sk.Path()
        path.moveTo(x, y)
        path.lineTo(x, ty)
        path.lineTo(tx, ty)
        meas = sk.PathMeasure(path, False)
        L = meas.getLength()
        seg = sk.Path()
        q = cl(draw * 1.3 - k * 0.1)
        meas.getSegment(0, L * q, seg, True)
        c.drawPath(seg, lp)
        # impulsion lumineuse qui parcourt la ligne (jamais à l'arrêt)
        u = ((t - B[1]) * 0.9 + k * 0.25) % 1.0
        if q >= 1:
            pt = meas.getPosTan(L * u)
            px, py = pt[0].x(), pt[0].y()
            disk(c, px, py, 7, WHITE, .8 * a0, shadow=False)
        # nœud : carré arrondi qui rebondit sur chaque temps
        nb = back(ph(t, B[1] + k * BEAT * 0.5, B[1] + k * BEAT * 0.5 + 0.3), 2.4)
        pulse = 1 + 0.08 * math.exp(-((t - B[1]) % BEAT) * 9)
        s = 66 * nb * pulse
        if s > 1:
            bob = 8 * math.sin(t * 2.4 + k)
            c.drawRoundRect(sk.Rect.MakeXYWH(x - s, y - s + bob, 2 * s, 2 * s), s * .42, s * .42,
                            sk.Paint(AntiAlias=True, Color=alpha(col, a0)))
            icon(c, ic, x, y + bob, s * 0.95, a0)


# ---------- orbite d'icônes (plan 5) ----------
RNG = np.random.default_rng(3)
TILES = [(RNG.uniform(0, 2 * math.pi), RNG.uniform(-1, 1), k % 6,
          [LEAF1, VIOLET, CYAN, PINK, INDIGO, LEAF2][k % 6]) for k in range(22)]


def tile(c, x, y, s, kind, col, a=1.0, rot=0.0):
    if s < 1 or a <= 0.005:
        return
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.drawRoundRect(sk.Rect.MakeXYWH(-s, -s, 2 * s, 2 * s), s * .42, s * .42,
                    sk.Paint(AntiAlias=True, Color=alpha(col, a)))
    if kind < 4:
        icon(c, kind, 0, 0, s * 0.95, a)
    elif kind == 4:
        tick(c, 0, 0, s * 0.9, 1.0, color=alpha(WHITE, a))
    else:
        c.drawRoundRect(sk.Rect.MakeXYWH(-s * .5, -s * .36, s, s * .6), s * .2, s * .2,
                        sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=s * .13,
                                 Color=alpha(WHITE, a)))
    c.restore()


def orbit(c, t):
    t0 = B[4]
    for k, (ang0, jit, kind, col) in enumerate(TILES):
        # arrivée en fouetté depuis l'extérieur, puis rotation lente en anneau
        u = eo5(ph(t, t0 + k * 0.025, t0 + 0.75 + k * 0.025))
        ang = ang0 + (t - t0) * 0.35 + (1 - u) * 2.2
        rx, ry = 430 + 40 * jit, 640 + 60 * jit
        far = 1 + 2.2 * (1 - u)
        x = 540 + math.cos(ang) * rx * far
        y = 960 + math.sin(ang) * ry * far
        s = 38 + 10 * ((k * 7) % 3)
        out = eio(ph(t, B[6] - 0.25, B[6]))
        x = lerp(x, 540, out)
        y = lerp(y, 960, out)
        tile(c, x, y, s * (1 - out), kind, col, cl(u * 2), rot=math.degrees(ang) * 0.15)


# ---------- transition « fouet » ----------
def whip_offset(t, at, dur=0.22, dist=1500):
    """Décalage vertical d'un plan qui part (avant at) ou arrive (après at) en speed ramp."""
    if at - dur <= t < at:
        return -dist * ph(t, at - dur, at) ** 3      # accélère vers le haut
    if at <= t < at + dur:
        return dist * (1 - eo5(ph(t, at, at + dur)))  # arrive vite, freine fort
    return 0.0


def logo(c, t, t_in, y=960, end=False):
    # jamais à l'arrêt : lente poussée vers l'avant + écartement qui continue de dériver
    push = 1 + 0.10 * ph(t, t_in + 0.3, t_in + 0.3 + 2 * BAR)
    c.save()
    c.translate(540, y)
    c.scale(push, push)
    c.translate(-540, -y)
    gap = 128 * eo5(ph(t, t_in, t_in + 0.45)) + 26 * ph(t, t_in + 0.3, t_in + 0.3 + 2 * BAR)
    f = font(800, 112)
    w1, w2 = f.measureText("Clé"), f.measureText("Avenir")
    m = f.getMetrics()
    base = y + (-m.fAscent - m.fDescent) / 2 * 0.86
    a = eo(ph(t, t_in + 0.05, t_in + 0.4))
    p = sk.Paint(AntiAlias=True, Color=alpha(WHITE, a))
    xl = 540 - gap - w1 + 30
    xr = 540 + gap - 30
    c.drawString("Clé", xl, base, f, p)
    c.drawString("Avenir", xr, base, f, p)
    cs = back(ph(t, t_in - 0.05, t_in + 0.3), 2.0)
    cs *= 1 + 0.07 * math.exp(-((t - t_in) % BEAT) * 8)   # petit battement sur chaque temps
    c.save()
    c.translate(540, y)
    c.scale(cs, cs)
    c.rotate(8 * math.sin(t * 2.2))
    chip_tree(c, t, 136, 136)
    c.restore()
    c.restore()


# =====================================================================
def scene(t, i=None):
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    sizes = dict(size=84)

    # quel plan ? coupes sur les lignes de mesure
    if t < B[1]:
        kind = "violet"
    elif t < B[3]:
        kind = "navy"
    elif t < B[4]:
        kind = "pink"
    elif t < B[6]:
        kind = "white"
    elif t < B[7]:
        kind = "navy"
    else:
        kind = "violet"
    bg_fill(c, kind, t)

    # 0 · logo qui s'ouvre (déjà en mouvement à l'image 0)
    if t < B[1] + 0.25:
        c.save()
        c.translate(0, whip_offset(t, B[1]))
        logo(c, t, -0.15)
        c.restore()

    # 1 · circuit + « l'orientation qui te ressemble »
    if B[1] - 0.25 <= t < B[3] + 0.25:
        dy = whip_offset(t, B[1]) + whip_offset(t, B[3])
        c.save()
        c.translate(0, dy)
        out = eio(ph(t, B[2] - 0.2, B[2]))
        circuit(c, t, 1 - 0.0 * out)
        if t < B[2]:
            words = [("w", ("l'orientation", 124, 700, WHITE), B[1] + beat(0)),
                     ("w", ("qui", 96, 500, WHITE), B[1] + beat(1)),
                     ("w", ("te", 96, 500, WHITE), B[1] + beat(2)),
                     ("w", ("ressemble", 136, 800, WHITE), B[1] + beat(3), "grad")]
            # trois lignes serrées, l'œil reste au centre
            row(c, t, words[:1], 830)
            row(c, t, words[1:3], 960)
            row(c, t, words[3:], 1095)
        else:
            row(c, t, [("w", ("Un", 130, 500, WHITE), B[2]),
                       ("w", ("test", 130, 800, WHITE), B[2] + beat(1))], 890)
            row(c, t, [("chip", (380, 132, chip_time), B[2] + beat(2))], 1060)
        c.restore()

    # 3 · coach 24h/24 avec Cléo dans la phrase
    if B[3] - 0.25 <= t < B[4] + 0.25:
        dy = whip_offset(t, B[3]) + whip_offset(t, B[4])
        c.save()
        c.translate(0, dy)
        row(c, t, [("w", ("Ton", 120, 500, WHITE), B[3]),
                   ("w", ("coach", 120, 800, WHITE), B[3] + beat(1)),
                   ("chip", (190, 190, chip_cleo), B[3] + beat(2))], 880, gap=30)
        row(c, t, [("w", ("24h/24", 190, 900, WHITE), B[3] + beat(2.5))], 1100)
        c.restore()

    # 4-5 · (drop) les envies deviennent des métiers, icônes en orbite
    if B[4] - 0.25 <= t < B[6] + 0.25:
        dy = whip_offset(t, B[4])
        c.save()
        c.translate(0, dy)
        orbit(c, t)
        swap = B[5]
        if t < swap:
            a = 1 - eio(ph(t, swap - 0.18, swap))
            F.text_c(c, "Tes", 540, 880 - 30 * (1 - a), 110, 500, NAVY, a)
            F.text_c(c, "envies", 540, 1030 - 30 * (1 - a), 170, 900, NAVY, a)
        else:
            row(c, t, [("w", ("deviennent", 96, 500, GRAY), swap)], 870)
            row(c, t, [("w", ("métiers", 180, 900, NAVY), swap + beat(1), "grad")], 1030)
        c.restore()

    # 6 · « Et c'est 100 % gratuit »
    if B[6] - 0.25 <= t < B[7] + 0.25:
        dy = whip_offset(t, B[6]) + whip_offset(t, B[7])
        c.save()
        c.translate(0, dy)
        row(c, t, [("w", ("Et", 104, 500, WHITE), B[6]),
                   ("w", ("c'est", 104, 500, WHITE), B[6] + beat(1))], 760)
        row(c, t, [("w", ("100 %", 230, 900, WHITE), B[6] + beat(2), "grad")], 950)
        row(c, t, [("w", ("gratuit", 170, 800, WHITE), B[6] + beat(3))], 1150)
        c.restore()

    # 7-8 · signature
    if t >= B[7] - 0.05:
        c.save()
        c.translate(0, whip_offset(t, B[7]))
        logo(c, t, B[7], y=900)
        pa = back(ph(t, B[7] + beat(2), B[7] + beat(2) + 0.35), 1.7)
        if pa > 0:
            c.save()
            c.translate(540, 1080)
            c.scale(pa, pa)
            c.drawRoundRect(sk.Rect.MakeLTRB(-230, -46, 230, 46), 46, 46,
                            sk.Paint(AntiAlias=True, Color=alpha(WHITE, .18)))
            F.text_c(c, "cleavenir.com", 0, 0, 46, 600, WHITE)
            c.restore()
        c.restore()

    return surf.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)[:, :, :3].copy()


def samples(t):
    near = min(abs(t - b) for b in B[1:8])
    return 5 if near < 0.24 else 1


def score():
    # intro de la source jusqu'au drop (13.75 s) posé sur B[4], 3 mesures de drop,
    # puis dernier coup du morceau (54.89 s) sur la signature B[7] : sa résonance fait la fin.
    s0 = 13.75 - B[4]
    f3 = round(B[7] * FPS)
    src3 = s0 + f3 / FPS + 22 * BAR
    return st.music_cut(str(F.MUSIC), [(0, s0), (f3, src3)], DUR, FPS)


def cues():
    c = F.cue
    out = []
    for b in (1, 3, 4, 6, 7):
        out.append(c("whoosh", B[b] - 0.16, -11, 0, f"fouet mesure {b}"))
    for k in range(4):
        out.append(c("click", B[1] + beat(k), -17, 0, "mot"))
    out.append(c("bubble", B[2] + beat(2) + 0.05, -10, 0.2, "pastille 5 min"))
    out.append(c("bubble", B[3] + beat(2) + 0.05, -10, 0.2, "pastille Cléo"))
    out.append(c("ting", B[5] + beat(1), -12, 0, "métiers"))
    out.append(c("snap", B[6] + beat(2), -10, 0, "100 %"))
    out.append(c("ting", B[7] + beat(2), -13, 0, "cleavenir.com"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--finish", action="store_true")
    ap.add_argument("--picture", default=str(OUT / "picture2.mp4"))
    ap.add_argument("--output", default=str(OUT / "cleavenir-typo-9x16.mp4"))
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.stills:
        import cv2 as cv
        for s in a.stills.split(","):
            cv.imwrite(str(OUT / f"s2_{float(s):05.2f}.png"), cv.cvtColor(scene(float(s)), cv.COLOR_RGB2BGR))
        print("ok")
    if a.render:
        st.render(scene, a.picture, DUR, width=W, height=H, fps=FPS, samples=samples, shutter=0.5,
                  threads=4, cuts=[round(b * FPS) for b in B[1:8]])
    if a.finish:
        st.finish(a.picture, a.output, DUR, FPS, score(), cues(), fade=0.5, lufs=-14.5,
                  log=str(OUT / "cues2.json"))
        print(a.output)


if __name__ == "__main__":
    main()
