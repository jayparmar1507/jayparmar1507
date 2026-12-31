#!/bin/bash
# Builds and signs the app with its two watch faces.
# Needs a JDK, aapt2, zipalign, apksigner, an Android framework jar, a keystore, and the libraries that tools/get_libs.py fetches.
#   FRAMEWORK=android.jar LIBS=folder KEYSTORE=release.jks KS_PASS=secret tools/build.sh WORKDIR OUT.apk
# WORKDIR must exist; intermediate files are left there.
# KEEP_ALSO=file adds rules for the shrinker, and CLASSFILE=--classfile stops after shrinking, with plain Java classes in WORKDIR/dex; both are for the tests.
set -euo pipefail
WORK="$(cd "$1" && pwd)"
OUT="$(realpath -m "$2")"
LIBS="$(cd "$LIBS" && pwd)"
FRAMEWORK="$(realpath "$FRAMEWORK")"
KEYSTORE="$(realpath -m "${KEYSTORE:-none}")"
[ -z "${KEEP_ALSO:-}" ] || KEEP_ALSO="$(realpath "$KEEP_ALSO")"
JDK="$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")"
cd "$(dirname "$0")/.."
rm -rf "$WORK/gen" "$WORK/classes" "$WORK/dex" "$WORK/lib" "$WORK/res"
mkdir -p "$WORK/gen" "$WORK/classes" "$WORK/dex" "$WORK/lib" "$WORK/res"
# the parts of AndroidX and Kotlin that a watch face is made of
USED="wear.watchface.watchface wear.watchface.watchface-data wear.watchface.watchface-style wear.watchface.watchface-complications wear.watchface.watchface-complications-data
 wear.protolayout.protolayout-expression wear.protolayout.protolayout-expression-pipeline wear.protolayout.protolayout-external-protobuf wear.protolayout.protolayout-proto
 core.core annotation.annotation-jvm annotation.annotation-experimental collection.collection-jvm concurrent.concurrent-futures arch.core.core-common arch.core.core-runtime
 lifecycle.lifecycle-common-jvm lifecycle.lifecycle-runtime-android versionedparcelable.versionedparcelable tracing.tracing-android interpolator.interpolator"
RULES=() ; JARS=()
for u in $USED; do
  JARS+=("$LIBS/jars/androidx.$u.jar"); a="$LIBS/libs/androidx.$u.aar"; [ -f "$a" ] || continue
  if unzip -qp "$a" proguard.txt > "$WORK/lib/$u.pro" 2>/dev/null; then RULES+=(--pg-conf "$WORK/lib/$u.pro"); fi
done
JARS+=("$LIBS"/jars/kotlin-stdlib-*.jar "$LIBS"/jars/kotlinx-coroutines-*.jar "$LIBS"/jars/listenablefuture-*.jar "$LIBS"/jars/jspecify-*.jar)
CP="$(IFS=:; echo "${JARS[*]}")"
# pictures, words and numbers: ours, and those the watch face library reads
ZIPS=()
for u in wear.watchface.watchface wear.watchface.watchface-data wear.watchface.watchface-complications-data core.core; do
  mkdir -p "$WORK/res/$u"; unzip -qo "$LIBS/libs/androidx.$u.aar" 'res/*' -d "$WORK/res/$u"; aapt2 compile --dir "$WORK/res/$u/res" -o "$WORK/res/$u.zip"; ZIPS+=("$WORK/res/$u.zip")
done
aapt2 compile --dir res -o "$WORK/res/own.zip"
aapt2 link -o "$WORK/unsigned.apk" -I "$FRAMEWORK" --manifest AndroidManifest.xml -A assets --java "$WORK/gen" --auto-add-overlay -c en \
  --extra-packages androidx.wear.watchface:androidx.wear.watchface.data:androidx.wear.watchface.complications.data:androidx.core --proguard "$WORK/lib/manifest.pro" \
  -0 png --min-sdk-version 30 --target-sdk-version 34 "${ZIPS[@]}" "$WORK/res/own.zip"
javac -Xlint:-options -Xlint:deprecation --release 8 -encoding UTF-8 -cp "$FRAMEWORK:$CP" -d "$WORK/classes" $(find src "$WORK/gen" -name '*.java')
(cd "$WORK/classes" && jar cf "$WORK/lib/own.jar" .)
java -cp "$LIBS/sdk/r8.jar" com.android.tools.r8.R8 --release ${CLASSFILE:---min-api 30} --lib "$FRAMEWORK" --lib "$JDK" --pg-conf tools/keep.pro ${KEEP_ALSO:+--pg-conf "$KEEP_ALSO"} --pg-conf "$WORK/lib/manifest.pro" "${RULES[@]}" --output "$WORK/dex" "$WORK/lib/own.jar" "${JARS[@]}"
[ -z "${CLASSFILE:-}" ] || exit 0     # plain Java classes, for trying the shrunk code off the watch
# the code, and the notes by which Kotlin finds its Android half
(cd "$WORK/dex" && zip -q -X -r "$WORK/unsigned.apk" classes*.dex META-INF/services)
zipalign -f -p 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"
apksigner sign --ks "$KEYSTORE" --ks-pass env:KS_PASS --ks-key-alias w16 --min-sdk-version 30 --out "$OUT" "$WORK/aligned.apk"
zipalign -c -p 4 "$OUT"
apksigner verify --min-sdk-version 30 "$OUT"
echo "built $OUT"
