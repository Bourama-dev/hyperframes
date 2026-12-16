# CléAvenir : pub motion design 9:16 (17 s, 30 i/s, 1080×1920)

Charte relevée sur cleavenir.com le 16/12/2026 :
- Marine #0F1A3D / #0F172A, gris #64748B, fond #F8FAFC + halo pastel rose, lavande et bleu
- Dégradé marque #4F46E5 → #7C3AED → #EC4899, dégradé accent #E91E8C → #00B4D8
- Logo arbre : tronc #FF4757 → #A020F0, feuilles #1DD1A1 / #2ED573
- Titres Outfit 900 (le site utilise la police système en 900), textes Inter 700
- Mascotte Cléo (6 poses officielles du site, dans `assets/`)

Toutes les affirmations viennent du site : test en 5 min, analyse IA par Cléo, coach IA 24h/24,
fiches métiers (salaires, débouchés, évolutions), formations selon niveau et région, CV et lettre,
simulateur d'entretien, offres d'emploi, plan d'action, 100 % gratuit, sans abonnement, sans carte bancaire.

| Temps | Temps fort | Transition vers la suite |
|---|---|---|
| 0–2,1 s | Le logo-arbre se dessine trait par trait, les feuilles éclatent en confettis. « Quel / métier ? » | Une feuille grossit jusqu'à remplir l'écran (correspondance) |
| 2,1–3,6 s | La feuille devient le disque dégradé, Cléo surgit et fait coucou, anneaux qui pulsent, étincelles. « Voici / Cléo », puis pastille « Ton coach IA · 24h/24 » | Cléo plonge, le disque se transforme en téléphone |
| 3,6–5,4 s | Téléphone en 3D qui pivote, test d'orientation : 2 réponses tapées au doigt, barre de progression, horloge. « Le test / 5 min » | Le téléphone pivote sur la tranche → tunnel d'anneaux |
| 5,4–7,3 s | Fond marine, radar et balayage, Cléo à l'ordinateur, pastilles Intérêts / Valeurs / Compétences / Affinités en orbite 3D. « Cléo / analyse » | Cléo fonce vers la caméra + flash blanc |
| 7,4–9,3 s | Carrousel 3D de fiches métiers, Cléo qui présente. « Explore / ta voie » | Le carrousel accélère avec flou |
| 9,3–11,1 s | Les 3 outils du site (Métiers, Formations, Coach IA) arrivent en rebond + 4 pastilles de fonctionnalités. « Tout est / inclus » | Tout est aspiré au centre, cercle dégradé qui s'ouvre |
| 11,1–13,4 s | Dégradé rose → cyan du site, compteur 0 → 100 %, « gratuit », confettis, Cléo qui saute. Mot qui change : « Sans abonnement » → « Sans carte bancaire » | Le panneau se replie vers le haut |
| 13,4–15 s | Moment calme : « Prêt à dessiner » puis « ton avenir ? » souligné au crayon | Fondu flou vers le haut |
| 15–17 s | Plan de fin : arbre redessiné, CléAvenir, « L'IA au service de ton avenir », bouton « Faire le test gratuit » avec reflet, cleavenir.com, Cléo bras ouverts | Fin de la musique |

## Couche 3D (three.js 0.170, en local)

`assets/scene3d.js` dessine la 3D dans deux canevas WebGL : `#c3b` derrière le HTML et `#c3f` devant.
Les rubans et anneaux sont coupés par un plan z = 0 : leur moitié arrière passe derrière le téléphone et Cléo, leur moitié avant passe devant.
Tout est calculé à partir du temps de la timeline GSAP, donc chaque image est identique d'un rendu à l'autre, même avec plusieurs processus de rendu.

| Temps | Objets 3D |
|---|---|
| 0–2,1 s | Logo-arbre en tubes brillants qui pousse, 2 rubans en spirale, confettis 3D ; une feuille fonce vers la caméra et devient le disque de Cléo |
| 2,3–3,6 s | 2 anneaux en gyroscope autour de Cléo |
| 3,6–5,5 s | 3 rubans qui s'enroulent autour du téléphone + anneaux qui pulsent derrière |
| 5,3–6 s | Tunnel de 11 anneaux traversé par la caméra |
| 5,6–7,3 s | Gyroscope à 3 anneaux autour de Cléo + poussière de données |
| 7,4–9,3 s | Carrousel de 8 fiches métiers en vraie 3D avec reflet au sol, accélération floue en sortie |
| 9,3–11,1 s | Formes brillantes qui flottent autour des cartes |
| 11,9–13,3 s | Confettis 3D du « 100 % gratuit » |
| 15–17 s | Logo-arbre 3D qui repousse + anneau en orbite |

`assets/vendor/three-bundle.js` vient de `npm run build:three` (three + RoomEnvironment en un seul script classique). Les appels `Math.random` et `requestAnimationFrame` inutilisés de three y sont remplacés pour que `hyperframes lint` reste propre ; refaire ce remplacement après une reconstruction.

Audio : musique et bruitages repris de `offres-emploi/assets` (musique coupée à 17 s avec fondu).

Rendu :
```bash
cd cleavenir-pub-9x16
npm install
npx hyperframes@0.10.46 render --output renders/cleavenir-pub-9x16.mp4
```
