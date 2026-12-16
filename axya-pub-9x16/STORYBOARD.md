# Axya Group : pub motion design 9:16 (18 s, 30 i/s, 1080×1920)

Charte relevée sur axyagroup.fr le 16/12/2026 (variables CSS du site) :
- Fond nuit #060a2a, #0a0f3d, #111766 ; texte #f3f5ff, gris #aeb4dc / #7c82ad
- Bleu #3b5bfd / #5b7bff, cyan #22d9c6, ciel #35c6f4, violet #a45bff / #7b3ff2 (magenta #ef2f77 et orange #ff8a3d en touches)
- Dégradé des mots forts (--grad-hl) : #2fe0e6 → #5b8bff → #a45bff ; dégradé du X (--grad-x) : #3b5bfd → #9fb2ff → #22d9c6
- Cartes en verre rgba(24,30,92,.42), contour rgba(140,160,255,.18/.34), rayon 26 px, boutons pilule
- Polices : Outfit (titres 700-800, textes 400-500), Space Grotesk (logo, étiquettes en capitales)
- Logo : « A**X**YA » (X en dégradé) + « GROUP » espacé entre un trait cyan et un trait violet ; icône X à deux barres
- Mascottes du site : Axi le poulpe (Axya), la chouette Hakily, le panda roux CléAvenir (images officielles dans `assets/`)

Toutes les phrases viennent du site : « Innover aujourd'hui, construire demain. », « un bras par étape »,
méthode Explorer / Construire / Mesurer / Faire grandir, « Deux marques, une même énergie. », Hakily (IA & Automatisation
pour les TPE & PME), CléAvenir (orientation, formation et avenir professionnel), « le groupe qui relie technologie, métiers
et talents », principes Utile avant tout / Simple à utiliser / Données respectées, « Une idée, un projet ? ».
Les compteurs animés du site (marques, projets, %) ne sont pas utilisés.

| Temps | Temps fort | Transition |
|---|---|---|
| 0–2,1 s | Le X 3D se verrouille (deux barres venues de coins opposés), onde de choc, rubans, étincelles. « Innover / aujourd'hui, » | Le X pivote sur la tranche et fonce vers la caméra |
| 2,0–3,8 s | Tunnel d'anneaux traversé, qui se pose derrière « construire / demain. » | Le texte est aspiré, éclat de lumière |
| 3,7–5,8 s | Axi surgit, gyroscope 3D et 8 sphères (ses 8 bras). « Voici / Axi » puis pastille « Un bras par étape » | Un anneau grossit et traverse la caméra + flash |
| 5,7–8,1 s | La méthode : loupe, blocs empilés, barres, flèche en 3D sur un socle lumineux, gros chiffres 01-04, barre de progression | La flèche s'envole, tout part vers le haut |
| 8,1–10,4 s | Cartes Hakily et CléAvenir en 3D, mascottes qui sortent des cartes, rubans « même énergie ». « Deux marques » → « une même / énergie. » | Les cartes basculent à plat |
| 10,3–12,4 s | Réseau : 3 pôles du site (Innovation & IA, Solutions digitales, Entreprises & talents) reliés au X central, impulsions. « Axya relie » + technologie / métiers / talents | Tout est aspiré dans le X qui explose |
| 12,2–14,3 s | Panneau dégradé : Utile avant tout / Simple à utiliser / Données respectées, confettis et formes 3D | Le panneau remonte |
| 14,2–15,6 s | Moment calme : « Une idée, / un projet ? » souligné | Fondu flou vers le haut |
| 15,5–18 s | Plan de fin : X 3D + anneau, AXYA GROUP, slogan, bouton « Découvrir le groupe », axyagroup.fr, @bourama.axyagroup, les 3 mascottes | Fin de la musique |

Couche 3D : `assets/scene3d.js` (même principe que cleavenir-pub-9x16 : deux canevas WebGL, plan de coupe z = 0, état calculé depuis `tl.time()`).

Rendu (~3 min 30 en GPU logiciel) :
```bash
cd axya-pub-9x16
npm install
npx hyperframes@0.10.46 render --output renders/axya-pub-9x16.mp4
```
