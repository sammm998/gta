#!/bin/bash
# Flera bilder, två åt gången (JOBS=n; varje webbläsare tar 3-4 GB minne): tools/test/multi.sh <gemensam query> <w> <h> namn1 "query1" namn2 "query2" ...  -> $OUT/namn.png
Q="$1"; W=$2; H=$3; shift 3; D=$(dirname "$0"); O=${OUT:-/tmp}; mkdir -p "$O"
J=${JOBS:-2}
while [ $# -gt 0 ]; do while [ $(jobs -rp | wc -l) -ge $J ]; do wait -n; done; (WAIT=${WAIT:-45000} node "$D/lab.cjs" "$Q&$2" "$O/$1.png" $W $H ${FR:-6} > "$O/$1.log" 2>&1; grep -E "PAGEERROR|error:|HTTP|ingen bild|REJ" "$O/$1.log" | cut -c1-400 | head -5) & shift 2; done; wait
