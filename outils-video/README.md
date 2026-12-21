# Outils vidéo du studio

Tout tourne dans l'environnement cloud « hyperframes ».

| Outil | Rôle |
|---|---|
| `regles_mouvement.py` | Les 3 règles de mouvement (Cinetic/Skia) : fouetté + flou aux coupes, caméra stable, jamais à l'arrêt |
| `verifier_mouvement.sh film.mp4` | Contrôle de la règle 3 avec `tempo.py` de Cinetic |
| `transcrire.py media.mp4` | Transcription locale (Whisper via faster-whisper, venv `/opt/whisper`) pour écouter une vidéo de référence |

## Les 3 règles (source : vidéo TikTok « Claude m'a créé 10 vidéos », transcrite le 21/12/2026)

> « Il y avait trois skills à avoir dans son Claude : vitesse flou, donc le speed ramp ; la
> stabilisation de caméra, aucun tremblement ; et le mouvement fluide. »

1. **Vitesse-flou (speed ramp)** : chaque coupe tombe sur une ligne de mesure ; le plan sortant
   accélère (x³), la coupe passe à pleine vitesse avec 5 sous-images de flou (shutter 0.5), le plan entrant
   freine fort (ease-out quint). `whip_offset` + `whip_samples`.
2. **Stabilisation** : jamais de shake ni de bruit sur la caméra. Seules des poussées lentes et
   linéaires (`push_in`) ; ce sont les éléments qui bougent, pas le cadre.
3. **Mouvement fluide** : rien n'est figé. Dérive (`drift`), battement sur les temps
   (`beat_pulse`), fond qui respire. Vérifier avec `verifier_mouvement.sh` : moins de 10 % des
   comparaisons sous 1 % de changement.

Exemple complet : `../cleavenir-cinetic-9x16/film2.py` (15,4 s, 9 mesures à 140 BPM).
