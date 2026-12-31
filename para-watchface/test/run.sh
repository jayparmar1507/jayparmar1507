#!/bin/bash
# Compiles the drawing half of the face and runs one of the checks on a software graphics chip (Mesa).
#   FRAMEWORK=android.jar LWJGL=folder-with-lwjgl-jars test/run.sh Look out.png 450 4 .3,.8,1.4,4
set -euo pipefail
export APP="$(cd "$(dirname "$0")/.." && pwd)" EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1
O="${OUT:-$APP/test/out}"; L="$(ls "$LWJGL"/*.jar | tr '\n' ':')"
if [ "${1:-}" != again ]; then
  rm -rf "$O/shim" "$O/app" "$O/test"; mkdir -p "$O/shim" "$O/app" "$O/test"
  javac -nowarn -cp "$L" -d "$O/shim" "$APP"/test/shim/*.java
  javac -nowarn --release 8 -cp "$FRAMEWORK" -d "$O/app" "$APP"/src/com/para/silver/{Liquid,Silver,Shaders,Gfx,Kit,Dial,Scene}.java
  javac -nowarn -cp "$O/shim:$O/app:$L:$FRAMEWORK" -d "$O/test" "$APP"/test/src/*.java
else shift; fi
[ $# -gt 0 ] || exit 0
check="$1"; shift
exec java -Djava.awt.headless=true -Dorg.lwjgl.system.SharedLibraryExtractPath="$O/lib" -cp "$O/shim:$O/app:$O/test:$L:$FRAMEWORK" "com.para.silver.$check" "$@"
