#!/bin/bash
# Renders every layer the watch face needs into out/, then makes the drawables.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
for mode in mask full dial dial_hi hands "orb 0 60"; do python3 ec.py $mode; done
python3 ../make_assets.py ../..
python3 ../make_xml.py
python3 ../make_preview.py
