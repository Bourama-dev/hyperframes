# HANDOFF — CléAvenir Launch Video v5.0

## État actuel
- **Durée** : 54 s, 30 fps, 1920×1080 — 16 scènes (S01–S16)
- **Lint** : 0 erreur, 0 warning (`npx hyperframes lint`)
- **Rendu** : `renders/` (ignoré par git)

## Architecture
```
index.html          Root : 16 slots #el-sXX (pistes 0/1 alternées), coutures GSAP, grain, audio
compositions/       s01-logo-reveal.html … s16-cta.html
assets/music.mp3    Piste 128 BPM (celle d'offres-emploi) étendue à 54 s sur les mesures
assets/sfx/         SFX Pixabay (licence libre, voir assets/sfx/CREDITS.md)
package.json        gsap + scripts hyperframes@0.8.33
hyperframes.json    Config registry / chemins
```

## Ce qui a changé en v5 (sources : heygen-com/hyperframes skills `motion-doctrine`,
## `seam-craft`, `product-launch-video` ; registry `grain-overlay`, `oversized-cursor`)
- Flash blanc / grid pixelate / bubble wipe → coutures à vitesse continue (push LEFT + 2 zoom-through)
- Fondus de sortie par scène supprimés (la couture fait la sortie)
- `back.out` → `power3.out` ; shimmer S16 animé en `xPercent` (plus de `left`)
- Police Satoshi (Fontshare, non embarquable au rendu) → **Outfit** (Google Fonts, même marque que offres-emploi)
- Chemins `../node_modules` → `node_modules` (résolus depuis la racine du projet)
- UI des navigateurs agrandie (zoom par scène) pour la lisibilité
- Curseur flèche 56px sur S03/S04 aux vraies coordonnées des boutons
- Révélations étagées des cartes S07, S09, S10, S14
- Design sonore : whoosh sur chaque couture, whoosh cinématique sur les zooms, impacts logo/CTA, clicks, chime, pops

## Reste à faire
- [ ] Voix-off (SCRIPT.md) — puis recaler les révélations sur les mots (doctrine : « l'audio est l'horloge »)
- [ ] Musique originale dédiée (actuellement : boucle de la piste offres-emploi)

## Rendu
```bash
npm install
npx hyperframes lint
npx hyperframes render --output renders/cleavenir-v5.mp4 --quality draft
npx hyperframes render --output renders/cleavenir-v5-hq.mp4 --quality high
```
