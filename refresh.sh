#!/bin/bash
# Rebuild GapRoute from live NYC Open Data. Pantry list, boundaries and geocodes are kept as stored files.
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
curl -sf --max-time 120 'https://data.cityofnewyork.us/resource/4kc9-zrs2.json?$limit=5000' -o "$TMP/gap.json"
curl -sf --max-time 120 'https://data.cityofnewyork.us/resource/mpqk-skis.json?$limit=5000' -o "$TMP/cfc.json"
python3 -I -c "import json,sys;[json.load(open(f)) for f in sys.argv[1:]]" "$TMP/gap.json" "$TMP/cfc.json"
cp "$TMP/gap.json" "$TMP/cfc.json" "$T/data/"
python3 -I "$T/build.py" "$T/data" "$TMP/out.json"
python3 -I "$T/check.py" "$TMP/out.json"
python3 -I "$T/build_page.py" "$T/template.html" "$TMP/out.json" "$TMP/index.html"
mkdir -p "$T/out"
mv "$TMP/index.html" "$T/out/index.html"
echo "READY $T/out/index.html"
