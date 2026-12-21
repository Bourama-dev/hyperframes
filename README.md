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
| [cleavenir-cinetic-9x16](./cleavenir-cinetic-9x16/) | 22s + 15s | — | Pubs 9:16 CléAvenir faites avec Cinetic (film.py, film2.py typo cinétique) |

## Rendu local

```bash
cd /path/to/project
npx hyperframes lint
npx hyperframes render --output renders/output.mp4 --quality draft
```

## Outils

- [outils-son](./outils-son/) : Openverse, earshot, Real SFX.
- [outils-video](./outils-video/) : les 3 règles de mouvement (fouetté + flou, caméra stable, jamais à l'arrêt), contrôle du rythme, transcription Whisper.
