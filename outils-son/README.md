# Outils son pour les pubs (Openverse, earshot, Real SFX)

Les 3 outils montrés dans la vidéo TikTok « effets sonores avec Claude » :

| Outil | Rôle | Source | Licence |
|---|---|---|---|
| **Openverse** | Banque de ~5 M de sons sous licence Creative Commons, interrogeable par API, sans clé | https://api.openverse.org/v1/ | vérifier la licence de chaque son (filtre `license=cc0`) |
| **earshot** | Donne des « oreilles » à Claude : décrit un son, note s'il colle à une description, trouve le bon moment. Fabrique aussi 922 sons par code (`earshot make`) | https://github.com/Leonxlnx/earshot | MIT |
| **Real SFX** (Clipwing) | Skill Claude Code : repère les moments de la vidéo (y compris un projet HyperFrames via `from_hyperframes.py`) et pose de vrais sons enregistrés sur la bonne frame | https://github.com/Clipwing/skills | scripts MIT, sons UI CC0 |

## Installer

- macOS / Linux : `./outils-son/install.sh`
- Windows (PowerShell) : `powershell -ExecutionPolicy Bypass -File outils-son\install.ps1`

Le script crée `outils-son/.venv` (ignoré par git), copie le skill dans `~/.claude/skills/real-sfx`
avec les 78 sons d'interface CC0, et teste l'API Openverse. Redémarre Claude Code ensuite.

Real SFX est livré sans banque de sons : ajoute la tienne (Freesound filtre CC0, Mixkit, Sonniss GDC) :

```
cd ~/.claude/skills/real-sfx
python scripts/setup.py init --library main="/chemin/vers/SFX" --uisfx --index
```

## Exemples

```
# Openverse : 5 whooshs CC0
curl "https://api.openverse.org/v1/audio/?q=whoosh&license=cc0&page_size=5"

# earshot : fabriquer un son, puis l'écouter
outils-son/.venv/bin/earshot make "a fast whoosh" -o whoosh.wav
outils-son/.venv/bin/earshot describe whoosh.wav
```

Puis demander à Claude : *« fais le sound design de ce rendu HyperFrames avec real-sfx »*.

## Dans le cloud de Claude

L'environnement cloud « hyperframes » autorise `api.openverse.org` et `huggingface.co`, et installe earshot
(`/usr/local/bin/earshot`) à chaque session. Real SFX est enregistré comme skill du compte (paquet sans les sons UI,
à réinstaller avec `setup.py init --uisfx`). Ne jamais commiter de sons tiers dans ce repo public.
