#!/bin/bash
# Snabb bild av vapengrepp: bash tools/test/pose.sh ut.png "pistol:1:0,gevar:1:20,kpist:0:0:0.2" "90,5,1.1,1.6;0,5,1.1,1.6"   (vyer: vinkel,höjdvinkel,mitthöjd,bredd[,z,x])
cd "$(dirname "$0")/../.." && T=$(mktemp -d) && npx rolldown tools/test/pose-main.ts --platform node --format esm -o $T/p.mjs --log-level silent > /dev/null && cp $T/p.mjs node_modules/.pose.mjs && node node_modules/.pose.mjs $T/b "${@:2}" && python3 -c "
from PIL import Image; import sys
w,h=map(int,open('$T/b.dim').read().split()); Image.frombytes('RGB',(w,h),open('$T/b.rgb','rb').read()).save(sys.argv[1])" "$1"; rm -rf $T node_modules/.pose.mjs
