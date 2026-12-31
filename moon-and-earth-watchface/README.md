# Chandra and Prithvi

Two live watch faces for Wear OS in one app. Chandra (चन्द्र) is the Moon and Prithvi (पृथ्वी) is the Earth.

**Chandra** shows the real Moon with today's phase.

- Raise the wrist and the sunlight sweeps over the ground until it stands as it does today.
- Touch the glass and the watch flies down to the craters. It picks a place where the shadows are long, and another one each time. A second touch brings it back, and so does waiting.
- The hands are blue steel, a small light runs round for the seconds, and the date stands under the middle.

**Prithvi** shows the Earth over the ground of the Moon.

- Raise the wrist and the Earth rises.
- It turns with the day and is lit by the sun as it is now, with the lights of the cities on the night side.
- Touch the glass and the Earth comes close.
- The hands are white steel, and the date stands under the twelve.

Both answer to a tilt of the wrist. On the always-on display each face shows thin hands with a dim Moon or a small dim Earth.

## What is real

The mountains and craters of the Moon come from heights measured in orbit, so their shadows fall where they should. Only the very smallest craters of the close view are made up. The direction of the sunlight is worked out from the date and agrees with an ephemeris to within half a degree. The Moon is not turned for the place where you stand, and it does not wobble as the real one does.

The land, sea and city lights are NASA pictures. The clouds are one fixed NASA picture and not today's weather.

## Which watches

The app needs Wear OS 3 or newer (Android 11) and OpenGL ES 3.0. It was made for the Galaxy Watch 5.

The faces run their own code, because this cannot be written in the Watch Face Format. Watches that came with Wear OS 5 or later, such as the Galaxy Watch Ultra, list only faces in that format. The app can be installed there, but its faces do not appear in the list.

## If something fails

Hands and marks in plain lines are on the glass from the first picture on, while the maps are loaded on a thread of their own. They stay, with the reason in small letters, if the graphics cannot start or if a face finds that its own picture is dark. After a crash while starting, the next start shows them too, and the start after that tries the face again.

To save the battery, a face draws 60 pictures a second only while something moves fast, and 30 when it is calm. On the always-on display it draws one picture a minute. The tilt sensor runs only while the face is lit.

The app asks for no permissions and does not use the internet.

## The code

| File | What it does |
| --- | --- |
| `src/.../ChandraScene.java`, `ChandraKit.java`, `ChandraShaders.java`, `ChandraSky.java` | The Moon, its maps, and where the sun stands |
| `src/.../PrithviStage.java`, `PrithviKit.java`, `PrithviShaders.java`, `PrithviSky.java` | The Earth, its maps, and its place in the light |
| `src/.../SkyFace.java`, `ChandraFace.java`, `PrithviFace.java` | The watch faces themselves: loading, pace, and what happens when something fails |
| `src/.../Spare.java` | The plain lines, and the diary of starts |
| `src/.../Tilt.java`, `Hands.java`, `Gfx.java`, `Kit.java`, `Stage.java` | What both faces share |
| `tools/make_*.py` | Make the files in `assets/` from the maps |

## Build

The build needs a JDK, Python 3, `aapt2`, `zipalign`, `apksigner`, an Android framework jar and a key.

    python3 tools/get_libs.py "$PWD/libs"
    mkdir -p work
    FRAMEWORK=android.jar LIBS=libs KEYSTORE=release.jks KS_PASS=... tools/build.sh work Moon_and_Earth.apk

The key inside the keystore must have the alias `w16`.

## Tests

`test/run.sh` compiles the drawing half and runs one of the checks in `test/src` on a computer, with Mesa's software graphics chip. `FRAMEWORK` is the Android framework jar, and `LWJGL` is a folder with the jars of LWJGL, LWJGL EGL and LWJGL OpenGL ES and their native files.

    FRAMEWORK=android.jar LWJGL=lwjgl test/run.sh Look Chandra look.png 450 4 .3,.8,3,6.2 touch=4:200:180

The first lines of each check say what it does. `Icon` is no check: it makes the pictures in `res/`.

`test/android` holds Robolectric tests, which put the finished and shrunk code through the watch face library as the watch does. Classes for them are made with `CLASSFILE=--classfile KEEP_ALSO=test/android/keep_for_tests.pro tools/build.sh`.

| Test | What it tries |
| --- | --- |
| `RealTest` | Both faces on a real graphics driver: waking, tilting, touching, always-on, hiding, and the pictures for the list. It can be told to refuse sharing between ES 2 and ES 3, as Mali chips do |
| `BrokenTest`, `StepTest`, `SpareTest` | Broken and silently black graphics, missing files, a crash while starting, and how the plain lines look |
| `TiltTest` | The arithmetic of the tilt and of the pace |

Credits and licences are in `licenses/`.
