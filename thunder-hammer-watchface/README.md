# Thunder Hammer

A live watch face for Wear OS. A hammer lies half sunk in a dune at night.

- Raise the wrist and lightning lights the scene.
- At rest the clouds drift, sand blows over the dune, and far lightning shows every eight or nine seconds. The scene answers to a tilt of the wrist.
- Touch the glass and a film of about eleven seconds runs. The hands break up into glowing sand, the hammer tears itself out of the dune and flies into the hero's hand, the eyes light up, and lightning strikes. The time stands small at the bottom meanwhile. Then the watch comes back by itself.
- A second touch goes back to the watch at once.
- The always-on display shows thin hands and the outline of the hammer on black.

The hands are steel with a thin blue light, the date stands under the middle, and the sides fade to black so that the picture runs into the edge of the watch.

## Which watches

The app needs Wear OS 3 or newer (Android 11) and OpenGL ES 3.0. It was made for the Galaxy Watch 5.

The face runs its own code. Watches that came with Wear OS 5 or later, such as the Galaxy Watch Ultra, list only faces in the Watch Face Format. For those there is `thunder-hammer-ultra-watchface`.

## How the film runs

`assets/film.bin` holds 545 pictures, 48 for each second, as JPEGs of 450 x 450 points. A thread of its own unpacks them a few pictures ahead, and the film is read only when the glass is touched. The dark parts are stored brighter than they are and put back by the graphics chip, so the night sky shows no steps.

Hands, marks, grains of sand, date and time are drawn live over the film, so they always start from where the hands really stand.

## If something fails

Hands and marks in plain lines are on the glass from the first picture on, while the scene is loaded. They stay, with the reason in small letters, if the graphics cannot start or if the face finds that its own picture is dark. After a crash while starting, the next start shows them too, and the start after that tries the face again.

To save the battery, the face draws 60 pictures a second only while something moves fast, and 30 when it is calm. On the always-on display it draws one picture a minute. The tilt sensor runs only while the face is lit.

The app asks for no permissions and does not use the internet.

## The code

| File | What it does |
| --- | --- |
| `src/.../HammerStage.java`, `HammerKit.java`, `Shaders.java` | The scene, the run of the film, and what is drawn over it |
| `src/.../Film.java` | Reads and unpacks the film ahead of time |
| `src/.../LiveFace.java` | The watch face itself: loading, pace, and what happens when something fails |
| `src/.../Spare.java` | The plain lines, and the diary of starts |
| `src/.../Tilt.java`, `Hands.java`, `Gfx.java`, `Kit.java`, `Stage.java` | Smaller parts |
| `tools/make_art.py`, `make_film.py`, `make_icon.py` | Make the files in `assets/` and `res/` from the rendered scene |
| `tools/film` | The scene and the film: model, motion, cloth, hair, lightning and finishing. They need Blender as a Python module and, in the variable `FILM`, a folder to work in |

## Build

The build needs a JDK, Python 3, `aapt2`, `zipalign`, `apksigner`, an Android framework jar and a key.

    python3 tools/get_libs.py "$PWD/libs"
    mkdir -p work
    FRAMEWORK=android.jar LIBS=libs KEYSTORE=release.jks KS_PASS=... tools/build.sh work Thunder_Hammer.apk

The key inside the keystore must have the alias `w16`.

## Tests

`test/run.sh` compiles the drawing half and runs one of the checks in `test/src` on a computer, with Mesa's software graphics chip. `FRAMEWORK` is the Android framework jar, and `LWJGL` is a folder with the jars of LWJGL, LWJGL EGL and LWJGL OpenGL ES and their native files. The first lines of each check say what it does. `Icon` is no check: it makes the pictures in `res/`.

`test/android` holds Robolectric tests, which put the finished and shrunk code through the watch face library as the watch does. Classes for them are made with `CLASSFILE=--classfile KEEP_ALSO=test/android/keep_for_tests.pro tools/build.sh`.

| Test | What it tries |
| --- | --- |
| `RealTest` | The face on a real graphics driver: waking, tilting, touching, the film, always-on, hiding, and the picture for the list |
| `BrokenTest`, `StepTest`, `SpareTest` | Broken and silently black graphics, missing files, a crash while starting, and how the plain lines look |
| `TiltTest` | The arithmetic of the tilt and of the pace |

Credits and licences are in `licenses/`.
