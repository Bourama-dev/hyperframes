# Trio 3 marques : Axya Group, Hakily, CléAvenir (60 s, 9:16, 30 i/s, 1080×1920)

Une seule vidéo qui présente la maison mère puis ses deux marques, et finit sur les 3 sites et @bourama.axyagroup.
Elle est faite de 4 compositions HyperFrames rendues séparément, puis mises bout à bout avec la musique (`assemble.sh`).
Chaque raccord est dessiné dans les images, il n'y a aucun fondu de montage.

## Chartes utilisées (relevées sur les sites le 16/12/2026)

| Marque | Couleurs | Polices | Éléments |
|---|---|---|---|
| Axya Group (axyagroup.fr) | nuit #060a2a, bleu #3b5bfd, cyan #22d9c6, violet #a45bff, dégradé #2fe0e6 → #5b8bff → #a45bff | Outfit, Space Grotesk | X à deux barres, Axi le poulpe |
| Hakily (hakily.fr) | papier #f6f9ff, encre #0a1430, bleu #3366ff, #1597f0, cyan #14c8e6, rouge #e5484d | Lexend, Inter | logo H robot, chouette à lunettes d'aviateur, cartes blanches à tuile dégradée |
| CléAvenir (cleavenir.com) | #4F46E5 → #7C3AED → #EC4899, accent #E91E8C → #00B4D8 | Outfit 900, Inter | arbre-logo, Cléo le panda roux |

Les couleurs Hakily viennent du CSS du site (variables Tailwind `--color-*`). L'ancienne palette #081328 / #006CFF / #00D1C2 n'est plus celle du site.
Toutes les phrases viennent des sites. Aucun chiffre ni aucune offre n'est inventé (pas de prix, pas de compteurs).

## Déroulé

| Temps | Partie | Temps forts | Raccord vers la suite |
|---|---|---|---|
| 0–10,1 s | `seg1-axya` | X 3D qui se verrouille « Innover aujourd'hui, » ; tunnel « construire demain. » ; Axi ; la méthode 01-04 ; « Deux marques, une même énergie. » | La carte Hakily blanchit et grandit jusqu'à remplir l'écran avec le logo Hakily |
| 10,1–34,1 s | `seg2-hakily` | « Décroché. Toujours. » ; téléphone qui sonne « Appel manqué ? » ; « Voici Hakily » ; « Il décroche » ; « Il qualifie » (dialogue du site : fuite sous l'évier) ; « SMS récap » (besoin, urgence, coordonnées) ; « Urgence transférée » (selon tes règles) ; 4 étapes en 4 temps ; 3 offres en carrousel 3D « Sur mesure » ; « Sur devis, sans durée minimale » ; « Appel découverte, gratuit, sans engagement, 30 min », hakily.fr ; « Et les jeunes ? » | Tunnel d'anneaux qui passe du bleu Hakily au dégradé CléAvenir, flash blanc |
| 34,1–48 s | `seg3-cleavenir` | « Quel métier ? » (arbre 3D) ; « Voici Cléo » ; « Le test 5 min » ; « Cléo analyse » ; « Explore ta voie » ; « Tout est inclus » ; « 100 % gratuit », sans abonnement, sans carte bancaire | Le panneau rose se replie et révèle la nuit Axya |
| 48–60 s | `seg4-final` | Moment calme « Une idée, un projet ? » ; « 3 sites, 1 groupe » (3 cartes sur 3 temps, rubans 3D) ; les cartes deviennent les pastilles du plan de fin : X 3D + 3 sphères (une par marque), AXYA GROUP, slogan, axyagroup.fr, hakily.fr, cleavenir.com, @bourama.axyagroup, les 3 mascottes | Accord final de la musique |

## Musique

Version livrée : **« Energetic Upbeat » de The_Mountain**, Pixabay Music
(https://pixabay.com/music/beats-energetic-upbeat-567417/), 95 BPM, 1 min 49.
Licence : Pixabay Content License, usage commercial gratuit, y compris sur les réseaux sociaux, sans attribution obligatoire
(la licence interdit de redistribuer le morceau seul : le MP3 n'est donc pas versionné, il se télécharge depuis la page ci-dessus
et se range dans `music/pixabay-the_mountain-energetic-upbeat-567417.mp3`).
Les 3 coupes entre marques et la fin tombent sur des temps du morceau (16, 54, 76 et 95 temps, détail dans `assemble.sh`),
et la vidéo se termine sur la vraie fin du morceau.

Version de secours : `music/trio-120bpm-60s.mp3`, piste originale électro-pop à 120 BPM composée par `music/compose.py`
(numpy, aucun échantillon), qui appartient au projet. `./assemble.sh original` monte la vidéo avec elle.

## Rendu

```bash
cd trio-pub-9x16
for d in seg1-axya seg2-hakily seg3-cleavenir seg4-final; do (cd $d && npm install); done
./render-all.sh        # ~20 min en GPU logiciel
python3 music/compose.py /tmp/trio.wav   # facultatif : regénérer la musique
./assemble.sh          # renders/trio-3-marques-9x16.mp4 (Pixabay)
./assemble.sh original # renders/trio-3-marques-9x16-musique-originale.mp4
```

## Voix off (`VOIX=1 ./assemble.sh`)

- Script et horaires : `voix/script-voix-off.md`. Génération locale : `python3 voix/make_voice.py fr-siwis-medium.onnx` (Piper 1.9, `pip install piper-tts`).
- Voix : Piper « fr siwis medium » (github.com/rhasspy/piper, release v0.0.2), entraînée sur le corpus SIWIS, licence CC-BY 4.0 : usage commercial autorisé, attribution à SIWIS (Université d'Édimbourg) à garder dans les crédits du projet.
- Mixage : voix compressée et éclaircie, fond (musique + bruitages) à -5 dB puis baissé d'environ 10 dB quand la voix parle (sidechain), -14 LUFS.
