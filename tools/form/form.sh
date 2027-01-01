#!/bin/bash
# Titta på ett landmärke utan webbläsare: tools/form/form.sh la chinese ut.png [väderstreck | x y z yaw pitch fov] [w h]. Utan namn: skriver listan. Kräver python med numpy och pillow.
cd "$(dirname "$0")/../.." || exit 1; T=${TMPDIR:-/tmp}/form; mkdir -p "$T"
if [ -z "$FORM_FARDIG" ]; then npx esbuild tools/form/ut.ts --bundle --platform=node --format=cjs --outfile="$T/ut.cjs" --define:import.meta.env='{"BASE_URL":"/"}' --define:import.meta.url='"file:///x"' --log-level=error --banner:js='const _c=new Proxy(function(){},{get:(t,k)=>k==="measureText"?(q=>({width:q.length*60})):k===Symbol.toPrimitive?(()=>0):k==="length"?0:_c,apply:()=>_c,set:()=>true});globalThis.document={createElement:()=>_c};' || exit 1; fi
NODE_PATH=node_modules node "$T/ut.cjs" "$T/$1_$2" "$1" $2 || exit 1; [ -z "$2" ] || python3 tools/form/rita.py "$T/$1_$2" "${@:3}"
