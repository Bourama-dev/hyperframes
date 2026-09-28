# STORYBOARD — CléAvenir Launch Video (54s, 30fps, 1920×1080)

## Palette & Typographie
| Élément | Valeur |
|---------|--------|
| Couleur principale | #E91E8C (pink) |
| Secondaire | #06B6D4 (teal) |
| Accent | #22C55E (green) |
| Navy | #0F172A |
| Background | #F8FAFC |
| Font Headings | Outfit 800 |
| Font Body | Inter 400/500 |
| Font Badges | Space Grotesk 700 |
## Direction de mouvement (v5 — doctrine HyperFrames)
- **Un seul courant** : toutes les coupes poussent vers la GAUCHE (push-slide 0.5s, `power3.inOut`), les deux scènes bougent ensemble — jamais de fondu vers le vide.
- **Vecteur réservé** : zoom-through (Z avant) uniquement aux deux tournants — S02→S03 (problème → solution) et S15→S16 (stats → CTA).
- **Easings** : `power3.out` partout, aucun rebond (`back/elastic/bounce` bannis).
- **Pas de respiration idle** : les scènes révèlent leur contenu par étapes (cartes S07/S09/S10/S14), puis tiennent.
- **UI lisible** : contenu des navigateurs agrandi ×1.2–1.5 (CSS `zoom`), texte ≥ 17px effectifs.
- **Curseur surdimensionné** (S03, S04) : glisse, clique, la cible réagit sur la même frame (+ SFX click).
- **Finition** : grain film déterministe 7% sur toute la vidéo, résolution en blanc sur 1.5s.

| Cut | Type | Durée |
|-----|------|-------|
| S01→S02, S03→…→S15 | Push LEFT | 0.5s |
| S02→S03 | Zoom-through | 0.5s + 0.45s |
| S15→S16 | Zoom-through | 0.5s + 0.45s |
| Fin | Fade to white | 1.5s |


## Scènes

### S01 · Logo Reveal (0–6s)
- Background: #F8FAFC avec glow radial rose/teal centré
- SVG arbre animé stroke-dasharray (tronc → branches → feuilles)
- "CléAvenir" gradient rose→teal, Syne 800 96px
- Tagline Inter 300 28px, pill badge rose
- Particules flottantes décoratives, vignette cinématique

### S02 · Le Problème (6–11s)
- Background: #0F172A (dark) — contraste fort
- Barre gradient gauche, grand "?" fantôme 600px
- Texte cinétique "TU NE / SAIS PAS / QUEL MÉTIER / CHOISIR ?" Syne 800 90px
- Chaque ligne entre en slide-left avec stagger 0.12s
- Sous-titre Inter 300 22px, couleur #94A3B8

### S03–S14 · Scènes App (11–83s)
- Panneau gauche (540px) : emoji, badge, titre Syne 800, corps Inter 17px
- Browser frame droit (1320×800, left:560px, top:140px)
- Entrée : panneau gauche fade-up 0.4s, browser slide-right 0.5s

### S15 · Stats (88–94s)
- Background: #F8FAFC, layout centré
- 3 colonnes : icône + chiffre Syne 800 100px gradient + label
- Compteur animé de 0 au chiffre final

### S16 · CTA (94–100s)
- Background: #0A0F1E (dark)
- Logo SVG + "CléAvenir" gradient
- "COMMENCE." Syne 800 150px blanc
- Shimmer effect, URL, trust badges
- Resolve fade-to-white 98–100s
