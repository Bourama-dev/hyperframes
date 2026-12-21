# CléAvenir · pub 9:16 Cinetic (22 s, 1080x1920, 60 i/s)

Faite avec le plugin Cinetic v3 (skill cinetic-studio : Skia + `stage.py` pour rendu, flou de mouvement, mixage et normalisation -14,5 LUFS).

Règle visuelle : tout naît du logo-arbre. Le point du « ? » tombe et devient la racine, les feuilles deviennent les cartes du produit (métiers, formations, offres, CV), puis le CV, l'horloge 24h/24, « 100 % gratuit », et l'arbre se redessine en signature.

```sh
python film.py --stills 3,9.6,17   # PNG de contrôle dans out/
python film.py --render            # image seule (~2 min dans le cloud)
python film.py --finish            # musique + bruitages, MP4 final dans out/
```

Python : `/opt/cinetic/bin/python` (env cloud « hyperframes »). Police Outfit (OFL, Google Fonts). Musique (v2) : « Future Bass » de prettyjohn1, Pixabay (https://pixabay.com/music/electronic-future-bass-494562/), licence Pixabay, pas de Content ID. Non versionnée (la licence interdit de la redistribuer seule) : la retélécharger dans assets/music-pixabay-future-bass.mp3. Montage sur la grille à 140 BPM dans `score()` : le drop tombe sur « 100 % gratuit », le dernier coup du morceau sur cleavenir.com. Cléo et logo : assets CléAvenir.
Les exemples dans les cartes (Infirmier·e, BTS, Stage…) sont illustratifs, pas des captures de l'appli.

## film2.py : typo cinétique 15 s (21/12/2026)

Même format que la vidéo TikTok de référence (phrases courtes sur aplats, pastilles glissées dans les phrases, icônes en orbite, logo au début et à la fin), design CléAvenir original. 9 mesures à 140 BPM, coupes en fouetté sur chaque ligne de mesure, même musique (le drop tombe sur « Tes envies »). Applique les 3 règles de `../outils-video/`.

    /opt/cinetic/bin/python film2.py --stills 0.8,2.9,4.6,6.6,7.6,9.6,11.8,14.5
    /opt/cinetic/bin/python film2.py --render --finish   # environ 1 min 30

## film3.py : « Entretien demain » 25 s (21/12/2026)

Nouvelle douleur : le stress de l'entretien (stage, alternance, premier emploi). Le trac (notification, cœur qui bat, « Et si je bloque ? », questions qui envahissent l'écran) implose sur le drop, puis la réponse : simulateur d'entretien avec Cléo, roue 3D des vraies questions, rapport détaillé, CV et lettre, coach la veille à 23h, le tracé cardiaque qui redevient calme et finit en coche, 100 % gratuit, signature.
16 mesures à ≈153 BPM. Boosters : aberration chromatique sur les glitchs, flash au drop, éclats, plongée dans l'écran du téléphone, iris, confettis, flou de mouvement sur les coupes.

    /opt/cinetic/bin/python film3.py --stills 0.9,4.2,7.0,11.8,16.6,22.3
    /opt/cinetic/bin/python film3.py --render --finish   # environ 3 min 30

Musique : « Sport - Sport Music » de prettyjohn1, Pixabay (https://pixabay.com/music/electronic-sport-sport-music-595094/), licence Pixabay, pas de Content ID. Non versionnée : la retélécharger dans assets/music-pixabay-sport.mp3. Bruitages ajoutés (cœur, glitch, riser, impact) générés hors ligne avec earshot.
Les écrans (simulateur, rapport, questions) sont des illustrations, pas des captures de l'appli.
