#!/bin/bash
# Compiles the classes that the face and the app share and runs one of the checks on a software graphics chip (Mesa).
#   FRAMEWORK=android.jar LWJGL=folder-with-lwjgl-jars test/run.sh WearCheck
#   test/run.sh Look out.png 2027-01-18T16:30:00Z Saturn Moon @45,180:1
set -euo pipefail
export APP="$(cd "$(dirname "$0")/.." && pwd)" EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1
O="$APP/test/out"; L="$(ls "$LWJGL"/*.jar | tr '\n' ':')"
mkdir -p "$O/shim" "$O/app" "$O/test"
echo 'package com.akashganga.sky; public final class R { public static final class string { public static final int app_name = 1, about_picture = 2; } }' > "$O/R.java"
javac -nowarn -cp "$L" -d "$O/shim" "$APP"/test/shim/*.java
javac -nowarn --release 8 -cp "$FRAMEWORK" -d "$O/app" $(ls "$APP"/src/com/akashganga/sky/*.java | grep -v "LiveFace\|Spare") "$O/R.java"
javac -nowarn -cp "$O/shim:$O/app:$L:$FRAMEWORK" -d "$O/test" "$APP"/test/src/*.java
check="$1"; shift
exec java -Djava.awt.headless=true -Dorg.lwjgl.system.SharedLibraryExtractPath="$O/lib" -cp "$O/shim:$O/app:$O/test:$L:$FRAMEWORK" "com.akashganga.sky.$check" "$@"
