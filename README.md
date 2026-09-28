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
| [cleavenir-launch](./cleavenir-launch/) | 54s | 16 | Vidéo de lancement CléAvenir — orientation IA |
| [offres-emploi](./offres-emploi/) | 24s | 6 | Page Offres d'Emploi — format vertical 9:16 |

## Rendu local

```bash
cd /path/to/project
npx hyperframes lint
npx hyperframes render --output renders/output.mp4 --quality draft
```

## Rendu dans un conteneur cloud (Claude Code)

```bash
sudo apt-get install -y ffmpeg
export PRODUCER_HEADLESS_SHELL_PATH=$(ls -d /opt/pw-browsers/chromium_headless_shell-*/*/headless_shell)
npm install && npx hyperframes render --output renders/out.mp4 --quality high
```

## Références qualité
Règles appliquées, issues de [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (skills `motion-doctrine`, `seam-craft`, `product-launch-video`) :
un seul sens de transition, jamais de fondu vers le vide, `power3` plutôt que rebonds, pas d'animation « respiration » en boucle,
révélations étagées, UI lisible, grain déterministe.
