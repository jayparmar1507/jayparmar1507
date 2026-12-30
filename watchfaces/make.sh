#!/bin/bash
# Record a face and build its APK.   ./make.sh deadpool      (run tools/setup.sh once first)
set -e
cd "$(dirname "$0")"; F=$1; R="${2:-$PWD/recordings}"; rm -rf "${R:?}/$F"
python3 -c "
import json;print('stills');print('sprites');[print(t) for t in json.load(open('faces/$F/face.json'))['taps']]" |
  xargs -P 4 -I{} node engine/record.js "$F" "$R/$F" {}
python3 tools/build.py "$F" "$R"
