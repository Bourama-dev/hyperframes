#!/usr/bin/env bash
# Rend les 4 parties (bruitages inclus, sans musique). ~3-6 min chacune en GPU logiciel.
set -e
cd "$(dirname "$0")"
for d in seg1-axya seg2-hakily seg3-cleavenir seg4-final; do
  (cd "$d" && npx --yes hyperframes@0.10.46 render --output "../renders/$d.mp4")
done
