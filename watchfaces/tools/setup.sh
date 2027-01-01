#!/bin/bash
# One-time setup on a fresh Ubuntu machine with Node, Playwright, Java and Python: packaging tools, Android framework file, Google's validator.
set -e
B="$(cd "$(dirname "$0")" && pwd)/bin"; mkdir -p "$B/val/lib" "$B/val/classes/watch_face_format_validation"
command -v aapt2 apksigner zipalign mvn >/dev/null || { apt-get update -qq || true; apt-get install -y -qq aapt apksigner zipalign maven; }
python3 -c 'import PIL,numpy,fontTools,brotli' 2>/dev/null || pip install -q pillow numpy fonttools brotli
# Maven Central sometimes limits downloads (error 429), so each file is tried on three official addresses.
fetch(){ for m in https://repo1.maven.org/maven2 https://maven-central.storage-download.googleapis.com/maven2 https://repo.maven.apache.org/maven2; do
  curl -fsS --retry 1 --retry-delay 3 -o "$1.part" "$m/$2" && mv "$1.part" "$1" && return; done; echo "could not download $2"; return 1; }
[ -s "$B/android-33.jar" ] || fetch "$B/android-33.jar" org/robolectric/android-all/13-robolectric-9030017/android-all-13-robolectric-9030017.jar
get(){ [ -s "$B/val/lib/${1##*/}" ] || fetch "$B/val/lib/${1##*/}" "$1"; }
get xml-apis/xml-apis/1.4.01/xml-apis-1.4.01.jar
get org/exist-db/thirdparty/xerces/xercesImpl/2.12.0/xercesImpl-2.12.0-xml-schema-1.1.jar
get com/rackspace/eclipse/webtools/sourceediting/org.eclipse.wst.xml.xpath2.processor/2.1.100/org.eclipse.wst.xml.xpath2.processor-2.1.100.jar
get edu/princeton/cup/java-cup/10k/java-cup-10k.jar
get com/ibm/icu/icu4j/4.6/icu4j-4.6.jar
if [ ! -f "$B/val/classes/com/samsung/watchface/DWFValidationApplication.class" ]; then
  [ -d "$B/watchface" ] || GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/google/watchface "$B/watchface"
  S="$B/watchface/third_party/wff/specification"
  python3 - "$S/documents" "$B/val/classes/watch_face_format_validation/docs.zip" <<'P'
import os,sys,zipfile
z=zipfile.ZipFile(sys.argv[2],'w'); os.chdir(sys.argv[1])
for r,d,f in os.walk('.'):
    for n in d+f: p=os.path.join(r,n)[2:]; z.write(p)
P
  javac -nowarn -d "$B/val/classes" -cp "$B/val/lib/*" $(find "$S/validator/src/main/java" -name '*.java')
fi
echo "tools ready"
