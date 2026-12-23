# CléAvenir, espace établissement (82 s, 1920x1080, 25 i/s)
1. `decoupe_voix.py` puis `son.py` : voix ElevenLabs (assets/voix-elevenlabs, non versionnée ; ancienne voix : `VOIX=assets/voix TEMPO=.86`) + musique (`build/atlas.mp3`, à retélécharger, voir CREDITS.md) + `sfx.json` -> `build/master.wav`
2. images des clips Pixabay dans `build/clips/{a,b,c,d}/%04d.jpg` (25 i/s ; a = 389809, b = 372550, c = 215475 depuis 1,5 s passé par `prep_clips.py`, d = 106700 depuis 3 s)
3. `./stills.sh "1,12,30"` : planche d'aperçu ; `./rendu.sh` : rendu complet dans `out/` (`SEGS="4 5"` pour ne refaire que certains segments de 3 s)
4. `film.py cover` : images de couverture
Python : /opt/cinetic/bin/python (skia, numpy, opencv, scipy).
Musique et clips Pixabay ne sont pas versionnés (redistribution interdite), ni les captures : elles sont dans les fichiers du projet, etablissement-16x9/sources/.

## Version 4 (82 s)
Deux plans ajoutés dans `film.py` : `s9` (31 s : CV, lettre, établissements, métiers, offres) et `s10` (58,5 s : données protégées, GAR). Le reste de la chronologie d'origine est décalé par `DEC` (7 s) puis `DEC2` (22 s). `assets/france.json` et `assets/europe.json` sont des contours simplifiés.
