# HyperFrames — Productions vidéo

Ce dépôt contient les compositions HyperFrames organisées par projet.

## Structure

```
<project-name>/
  index.html          Root composition — timeline, slots, audio, transitions
  compositions/       Sub-compositions (une par scène)
    s01-*.html … s16-*.html
  assets/             Médias (audio, images)
  meta.json           Durée, résolution, fps
  SCRIPT.md           Script voix-off
  STORYBOARD.md       Direction visuelle scène par scène
  HANDOFF.md          Notes de production
```

## Projets

| Projet | Durée | Scènes | Description |
|--------|-------|--------|-------------|
| [cleavenir-launch](./cleavenir-launch/) | 100s | 16 | Vidéo de lancement CléAvenir — orientation IA |
| [cleavenir-pub-9x16](./cleavenir-pub-9x16/) | 17s | 9 | Pub motion design 9:16 CléAvenir (charte du site, mascotte Cléo, téléphone 3D, carrousel métiers) |
| [hakily-promo](./hakily-promo/) | 10s | 4 | Starter pub 9:16 aux couleurs Hakily (blocs du registre : headline-slam, count-up, cta-lockup, tiktok-follow) |
| [axya-pub-9x16](./axya-pub-9x16/) | 18s | 9 | Pub motion design 9:16 Axya Group, 3D three.js |
| [trio-pub-9x16](./trio-pub-9x16/) | 60s | 4 parties, 30 temps forts | Vidéo 9:16 des 3 sites (Axya Group, Hakily, CléAvenir), 3D three.js, musique Pixabay « Energetic Upbeat » (non versionnée) + variante musique originale |
| [worldsun-pub-9x16](./worldsun-pub-9x16/) | 27,5s | 8 | Pub motion design 9:16 WorldSun (énergie solaire) : soleil, panneau et boîtier MyLight en 3D three.js, photos réelles du site, voix off locale Piper + musique originale |

## Rendu local

```bash
cd /path/to/project
npx hyperframes lint
npx hyperframes render --output renders/output.mp4 --quality draft
```

## Blocs et composants du registre

Le catalogue complet (448 éléments, classés par usage) est dans [CATALOGUE.md](./CATALOGUE.md).

```bash
cd <project-name>
npx hyperframes catalog <mot>      # chercher
npx hyperframes add <nom>          # installer dans compositions/
```

Les composants lisent les variables CSS `--brand`, `--accent`, `--fg` et `--font-display` :
les définir dans `:root` de `index.html` suffit pour appliquer une charte (voir `hakily-promo/index.html`).
