"""Les 3 règles de mouvement du studio (Cinetic / Skia), tirées de la vidéo TikTok
« Claude m'a créé 10 vidéos » (transcrite le 21/12/2026) :

  1. vitesse-flou (speed ramp) : chaque changement de plan est un fouetté qui accélère,
     passe la coupe à pleine vitesse avec un flou de mouvement, puis freine fort ;
  2. stabilisation de caméra : aucun tremblement, aucune secousse aléatoire ; la caméra
     est verrouillée, seuls les éléments bougent (poussées lentes et régulières) ;
  3. mouvement fluide : rien n'est jamais à l'arrêt ; entre deux temps forts, tout dérive.

Usage dans un film Cinetic :
    from regles_mouvement import whip_offset, whip_samples, push_in, beat_pulse, drift
    st.render(scene, ..., samples=whip_samples(cuts_s), shutter=0.5, cuts=[round(b*fps) for b in cuts_s])
Vérification règle 3 : ./verifier_mouvement.sh film.mp4 (tempo.py de Cinetic).
"""
import math


def _ph(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a))) if b != a else float(t >= a)


def _eo5(x):
    return 1 - (1 - x) ** 5


def whip_offset(t, at, dur=0.22, dist=1500):
    """Règle 1. Décalage (px) d'un plan qui part avant `at` (accélère, x³) ou arrive
    après `at` (arrive vite, freine en ease-out quint). Additionner les offsets des deux coupes
    qui encadrent un plan ; appliquer sur l'axe voulu (vertical par défaut en 9:16)."""
    if at - dur <= t < at:
        return -dist * _ph(t, at - dur, at) ** 3
    if at <= t < at + dur:
        return dist * (1 - _eo5(_ph(t, at, at + dur)))
    return 0.0


def whip_samples(cuts, near=0.25, hi=5, lo=1):
    """Règle 1 (le flou). Fonction samples(t) pour stage.render : beaucoup de sous-images
    près des coupes (flou de mouvement directionnel réel), une seule ailleurs (net)."""
    def samples(t):
        return hi if min(abs(t - c) for c in cuts) < near else lo
    return samples


def push_in(t, t0, length, amount=0.10):
    """Règle 2. Poussée de caméra lente et LINÉAIRE (aucun bruit, aucun shake) :
    facteur d'échelle à appliquer autour du centre du plan."""
    return 1 + amount * _ph(t, t0, t0 + length)


def beat_pulse(t, t0, beat, amount=0.07, decay=8.0):
    """Règle 3. Petit battement qui retombe sur chaque temps de la musique."""
    return 1 + amount * math.exp(-((t - t0) % beat) * decay)


def drift(t, k=0, amp=8.0, speed=2.4):
    """Règle 3. Dérive douce et continue (bob) pour qu'un élément posé ne soit jamais figé."""
    return amp * math.sin(t * speed + k)
