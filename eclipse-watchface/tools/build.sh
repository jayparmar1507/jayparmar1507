#!/bin/bash
# Builds and signs the watch face package.
# Needs aapt2, zipalign, apksigner, an Android framework jar and a keystore.
#   FRAMEWORK=android.jar KEYSTORE=release.jks KS_PASS=secret tools/build.sh WORKDIR OUT.apk
# WORKDIR must exist; intermediate files are left there.
set -euo pipefail
WORK="$1"
OUT="$2"
cd "$(dirname "$0")/.."
python3 tools/make_xml.py
aapt2 compile --dir res -o "$WORK/res.zip"
aapt2 link -o "$WORK/unsigned.apk" -I "$FRAMEWORK" --manifest AndroidManifest.xml \
  --min-sdk-version 34 --target-sdk-version 34 "$WORK/res.zip"
zipalign -f -p 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"
apksigner sign --ks "$KEYSTORE" --ks-pass env:KS_PASS --ks-key-alias w16 \
  --min-sdk-version 34 --out "$OUT" "$WORK/aligned.apk"
zipalign -c -p 4 "$OUT"
apksigner verify --min-sdk-version 34 "$OUT"
echo "built $OUT"
