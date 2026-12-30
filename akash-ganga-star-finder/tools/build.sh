#!/bin/bash
# Builds and signs the star finder app.
# Needs a JDK, aapt2, zipalign, apksigner, dalvik-exchange (dx), an Android framework jar and a keystore.
#   FRAMEWORK=android.jar KEYSTORE=release.jks KS_PASS=secret tools/build.sh WORKDIR OUT.apk
# WORKDIR must exist; intermediate files are left there.
set -euo pipefail
WORK="$(cd "$1" && pwd)"
OUT="$(realpath -m "$2")"
cd "$(dirname "$0")/.."
rm -rf "$WORK/gen" "$WORK/classes" "$WORK/classes.dex"
mkdir -p "$WORK/gen" "$WORK/classes"
aapt2 compile --dir res -o "$WORK/res.zip"
aapt2 link -o "$WORK/unsigned.apk" -I "$FRAMEWORK" --manifest AndroidManifest.xml -A assets --java "$WORK/gen" \
  -0 jpg -0 png --min-sdk-version 30 --target-sdk-version 34 "$WORK/res.zip"
javac -Xlint:-options -Xlint:deprecation --release 8 -encoding UTF-8 -cp "$FRAMEWORK" -d "$WORK/classes" $(find src "$WORK/gen" -name '*.java')
dalvik-exchange --dex --min-sdk-version=26 --output="$WORK/classes.dex" "$WORK/classes"
(cd "$WORK" && zip -q -X unsigned.apk classes.dex)
zipalign -f -p 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"
apksigner sign --ks "$KEYSTORE" --ks-pass env:KS_PASS --ks-key-alias w16 --min-sdk-version 30 --out "$OUT" "$WORK/aligned.apk"
zipalign -c -p 4 "$OUT"
apksigner verify --min-sdk-version 30 "$OUT"
echo "built $OUT"
