#!/usr/bin/env bash
# Installe les 3 outils son : Openverse (API, rien a installer), earshot, real-sfx (skill Claude Code).
# Usage : ./outils-son/install.sh            (macOS / Linux)
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "== 1/3 earshot (fabrique et ecoute des sons, CPU) =="
python3 -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install -q --upgrade pip
# listen = modeles d'ecoute (~1,1 Go telecharges depuis huggingface.co au premier usage)
"$DIR/.venv/bin/pip" install -q "earshot[mcp,listen,images] @ git+https://github.com/Leonxlnx/earshot"
"$DIR/.venv/bin/earshot" make "a fast whoosh" -o "$DIR/test-whoosh.wav"

echo "== 2/3 real-sfx (skill Claude Code de Clipwing) =="
TMP="$(mktemp -d)"
git clone -q --depth 1 https://github.com/Clipwing/skills.git "$TMP/clipwing"
mkdir -p "$HOME/.claude/skills"
rm -rf "$HOME/.claude/skills/real-sfx"
cp -R "$TMP/clipwing/skills/real-sfx" "$HOME/.claude/skills/"
( cd "$HOME/.claude/skills/real-sfx"
  # --uisfx = 78 sons d'interface CC0. Ajoute ta banque : --library main="/chemin/vers/tes/SFX"
  python3 scripts/setup.py init --uisfx --index
  python3 scripts/setup.py check )

echo "== 3/3 Openverse (API publique, sans cle) =="
curl -s "https://api.openverse.org/v1/audio/?q=whoosh&license=cc0&page_size=3" | head -c 300; echo

echo
echo "MCP earshot pour Claude Code :"
echo "  claude mcp add earshot -- \"$DIR/.venv/bin/earshot\" mcp"
echo "Redemarre Claude Code pour charger le skill real-sfx."
