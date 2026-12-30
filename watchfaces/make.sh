#!/bin/bash
# Record a face and build its APKs.   ./make.sh deadpool      (run tools/setup.sh once first)
set -e
cd "$(dirname "$0")"; F=$1; R="${2:-$PWD/recordings}"; rm -rf "${R:?}/$F"
python3 -c "
import json;c=json.load(open('faces/$F/face.json'))['clips'];print('stills');[print(x) for v in c.values() for x in (v if isinstance(v,list) else [v])]" |
  xargs -P 4 -I{} node engine/record.js "$F" "$R/$F" {}
python3 tools/build.py "$F" "$R" & python3 tools/build.py "$F" "$R" light & wait %1 && wait %2
