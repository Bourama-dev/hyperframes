# WorldSun : pub motion design 9:16 (27,5 s, 30 i/s, 1080×1920)

Charte relevée sur worldsun.fr le 17/12/2026 :
- Vert du site #497E1F (boutons pilule), vert sauge #6C8B6F, texte #333 ; polices Montserrat (titres) + Poppins (texte)
- Logo : globe bleu #00A0D0 / vert #70B020, mot « worldsun » orange-or #F0A010 cerné de bleu nuit #003050
- Macarons du site : Garantie décennale 10 ans, Expérience 10 ans, SAV 7j/7 sur toute la France ; avis Google 4,8 ; 99 % de clients satisfaits
- Visuels du site réutilisés : logo, macarons, technicien, hangar agricole, tuiles solaires, conseiller, carte des antennes,
  photos réelles de la page Réalisations, bande de champ du hero (`assets/`)

Toutes les phrases viennent du site : « La nature notre énergie », « chaque rayon de soleil devient une source d'énergie »,
« étude, installation et suivi clé en main », batterie virtuelle MyLight (« 1 kWh stocké = 1 kWh rendu », jours ensoleillés → nuit ou hiver),
hangars photovoltaïques agricoles, tuiles solaires, « Passez au solaire », « Un projet solaire en tête ? Parlons-en ! ».
Le compteur « 10,000,000k Watts installés » du site n'est pas utilisé.

| Temps | Temps fort | Transition |
|---|---|---|
| 0–2,2 s | Le soleil 3D jaillit du champ (anneaux, rubans dorés, confettis). « La nature / notre énergie » | La caméra monte, le soleil part en haut |
| 2,2–6 s | Les photons tombent du soleil, un panneau solaire 3D s'assemble cellule par cellule puis s'illumine. « Chaque rayon » → « devient énergie » | Le panneau bascule et fonce vers la caméra, flash blanc |
| 6–9 s | Carrousel 3D des vraies réalisations. « Étude » → « Installation » → « Suivi » → « Clé en main » | Le carrousel s'enroule et se concentre, iris vers le ciel |
| 9–14,4 s | Boîtier MyLight 3D, jauge qui se remplit avec l'énergie du soleil, pastille « 1 kWh stocké = 1 kWh rendu ». La nuit tombe : lune, étoiles, l'énergie part vers la maison, neige. « la nuit / ou l'hiver » | Iris crème depuis le bas (l'aube) |
| 14,4–17,6 s | Trois solutions en cartes 3D empilées : panneaux, hangars agricoles, tuiles solaires | Éventail puis envol, le vert du site monte |
| 17,6–21,4 s | Macarons qui tournent (garantie décennale, expérience, SAV 7j/7), avis Google, carte « Partout en France » | Le panneau vert remonte |
| 21,4–22,8 s | Moment calme : « Passez / au solaire. » + soleil dessiné au trait | Le crème remonte, retour du ciel |
| 22,8–27,5 s | Plan de fin : logo, rayons et anneau 3D, ruban, « La nature notre énergie », « Parlons-en ! », worldsun.fr, le conseiller du site pointe le bouton | Accord final |

Couche 3D : `assets/scene3d.js` (deux canevas WebGL, plan de coupe z = 0, état calculé depuis `tl.time()`).
Musique : `music/compose.py` (originale, synthétisée avec numpy, libre de droits). Voix off : `voix/make_voice.py` (Piper fr siwis, local).

Rendu (~6 min en GPU logiciel) puis mixage :
```bash
cd worldsun-pub-9x16
npm install
npx hyperframes@0.10.46 render --output renders/worldsun-video.mp4 --quality delivery
./assemble.sh
```

Visuels de worldsun.fr non versionnés (dépôt public) : `logo-worldsun.webp`, `badge-garantie.webp`, `badge-experience.webp`, `badge-sav.webp`
(découpés dans macaron-worldsun.webp), `sol-technicien.webp`, `sol-hangar.webp`, `sol-tuiles.webp`, `conseiller.webp`, `carte-france.webp`,
`google-4-8.webp`, `mylight-boitier.webp`, `real-1..8.jpg` (photos de la page Réalisations, recadrées 600×800), `hero-champ.jpg` (bande de champ du hero).
Une copie complète du dossier `assets/` est dans les fichiers du projet Claude (`worldsun/pub-9x16/assets-worldsun.tar.gz`).
