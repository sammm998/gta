#!/bin/bash
# Titta på ett kvarter i New York eller Los Angeles utan webbläsare: tools/form/kvarter.sh nyc x z radie ut.png [väderstreck | x y z yaw pitch fov] [w h]. Landmärkena är inte med (använd form.sh). Kräver python med numpy och pillow.
cd "$(dirname "$0")/../.." || exit 1; T=${TMPDIR:-/tmp}/form; mkdir -p "$T"
if [ -z "$FORM_FARDIG" ]; then npx esbuild tools/form/kvarter.ts --bundle --platform=node --format=cjs --outfile="$T/kvarter.cjs" --define:import.meta.env='{"BASE_URL":"/"}' --define:import.meta.url='"file:///x"' --log-level=error --banner:js='const _c=new Proxy(function(){},{get:(t,k)=>k==="measureText"?(q=>({width:q.length*60})):k===Symbol.toPrimitive?(()=>0):k==="length"?0:_c,apply:()=>_c,set:()=>true});globalThis.document={createElement:()=>_c};globalThis.location={search:"?city="+process.env.STAD};' || exit 1; fi
U="$T/kv_$1_$2_$3_$4"; STAD=$1 NODE_PATH=node_modules node "$T/kvarter.cjs" "$U" "$1" "$2" "$3" "$4" || exit 1; python3 tools/form/rita.py "$U" "${@:5}"
