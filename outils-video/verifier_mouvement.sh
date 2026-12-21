#!/usr/bin/env bash
# Règle 3 « jamais à l'arrêt » : signale les passages trop calmes d'un master.
# Cible du studio : « under 1% » < 10 % des comparaisons, aucun « quiet » hors plan voulu.
set -euo pipefail
f=$(realpath "$1")
S=$(ls -d /root/.claude/plugins/cache/cinetic/cinetic/*/skills/cinetic-studio/scripts | tail -1)
cd "$S" && /opt/cinetic/bin/python tempo.py "$f"
