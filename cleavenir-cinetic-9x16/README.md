# CléAvenir · pub 9:16 Cinetic (22 s, 1080x1920, 60 i/s)

Faite avec le plugin Cinetic v3 (skill cinetic-studio : Skia + `stage.py` pour rendu, flou de mouvement, mixage et normalisation -14,5 LUFS).

Règle visuelle : tout naît du logo-arbre. Le point du « ? » tombe et devient la racine, les feuilles deviennent les cartes du produit (métiers, formations, offres, CV), puis le CV, l'horloge 24h/24, « 100 % gratuit », et l'arbre se redessine en signature.

```sh
python film.py --stills 3,9.6,17   # PNG de contrôle dans out/
python film.py --render            # image seule (~2 min dans le cloud)
python film.py --finish            # musique + bruitages, MP4 final dans out/
```

Python : `/opt/cinetic/bin/python` (env cloud « hyperframes »). Police Outfit (OFL, Google Fonts). Musique (v2) : « Future Bass » de prettyjohn1, Pixabay (https://pixabay.com/music/future-bass-future-bass-523169/), licence Pixabay, pas de Content ID. Non versionnée (la licence interdit de la redistribuer seule) : la retélécharger dans assets/music-pixabay-future-bass.mp3. Montage sur la grille à 140 BPM dans `score()` : le drop tombe sur « 100 % gratuit », le dernier coup du morceau sur cleavenir.com. Cléo et logo : assets CléAvenir.
Les exemples dans les cartes (Infirmier·e, BTS, Stage…) sont illustratifs, pas des captures de l'appli.
