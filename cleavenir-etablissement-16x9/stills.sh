#!/bin/sh
# planche d'aperçu : ./stills.sh "1,2,3"
rm -f build/st_*.png; echo "$1" | tr ',' '\n' | awk '{a[NR%4]=a[NR%4]","$0} END{for(i in a)print substr(a[i],2)}' | xargs -P4 -I{} /opt/cinetic/bin/python film.py stills {}
montage build/st_*.png -resize 960x -tile 2x -geometry +6+6 -label '%f' build/planche.jpg
