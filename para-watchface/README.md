# Para

Liquid silver on black glass, as a live watch face for Wear OS. Para (पारा) is the Hindi word for quicksilver.

- **Raise the wrist** and scattered drops run together. They become the hands, the marks for the hours and the date. The time can be read from the first picture on, because its outline is already there.
- **Tilt the wrist** and the pool in the middle flows that way. It breaks into drops, and they join again when the watch is held still.
- **Touch the glass** and the silver moves away from the finger.
- One drop runs round the edge once a minute, for the seconds. A ripple marks each new minute.
- On the always-on display only thin grey outlines are left. The same outlines are on the glass while the silver is being loaded.

## Which watches

It needs Wear OS 3 or newer (Android 11) and OpenGL ES 3.0. It was made for the Galaxy Watch 5.

Para runs its own code, because a liquid cannot be written in the Watch Face Format. Watches that came with Wear OS 5 or later, such as the Galaxy Watch Ultra, list only faces in that format. Para can be installed there, but it does not appear among the watch faces.

## How it works

The liquid is about nine hundred particles that push and pull each other. Their positions are drawn into a height map, and small waves travel over it. A shader then works out how that surface reflects a softly lit studio. The hands and marks are made of the same silver and melt into the pool where they touch it.

To save the battery, the face draws 60 pictures a second only while something moves fast, and 30 when it is calm. If the watch cannot keep up with 60, the face stays at 30. When the silver has come to rest it is no longer worked out. The tilt sensor runs only while the face is lit, and on the always-on display one picture is drawn each minute.

Tilt is measured against the way the watch was held in the last few seconds, so reading it at any angle leaves the silver in the middle.

## If something fails

The glass should never stay black, so the time does not depend on the silver.

- The outlines of the dial are drawn by the processor and need only one very simple graphics program. The silver is loaded meanwhile on a thread of its own.
- If the silver cannot be loaded or drawn, the outlines stay, with the reason in small letters.
- A graphics chip can also fail without a word. So the face looks at its own picture twice after the first wake. If that is dark, the outlines come back with what is known about the chip.
- The face keeps a short diary of how far it came. If it crashed while starting, the next start shows only the outlines and says where it stopped. The start after that tries the silver again.

Version 1.0 stayed black on a real Galaxy Watch 5. It loaded everything before its first picture, and the cause was never seen directly. Version 1.1 brought the list above. It also makes its smaller copies of the reflections itself instead of asking the chip for them, and it reads the pattern of the glass from a file.

The app asks for no permissions and does not use the internet.

| File | What it does |
| --- | --- |
| `src/.../Liquid.java` | How the silver flows, parts and joins |
| `src/.../Silver.java` | Hands, marks, the running drop and the ripples |
| `src/.../Scene.java`, `Kit.java`, `Gfx.java`, `Shaders.java` | Drawing |
| `src/.../Tilt.java` | How the wrist tilts |
| `src/.../LiveFace.java` | The watch face itself, its pace and what happens when something fails |
| `src/.../Dial.java` | The outlines of hands, marks and date |
| `src/.../Spare.java` | The outlines without graphics, and the diary |
| `assets/` | Where the drops lie at first, the light of the studio, the numbers of the date, the pattern of the glass |

## Build

The build needs a JDK, Python 3, `aapt2`, `zipalign`, `apksigner`, an Android framework jar and a key.

    python3 tools/get_libs.py "$PWD/libs"
    mkdir -p work
    FRAMEWORK=android.jar LIBS=libs KEYSTORE=release.jks KS_PASS=... tools/build.sh work Para.apk

The key inside the keystore must have the alias `w16`.

## Tests

`test/run.sh` compiles the drawing half of the face and runs one of the checks in `test/src` on a computer, with Mesa's software graphics chip. Three settings tell it where things are:

- `FRAMEWORK` is the Android framework jar.
- `LWJGL` is a folder with the jars of LWJGL, LWJGL EGL and LWJGL OpenGL ES, together with their native files for this computer.
- `OUT` is a folder for the compiled classes. Without it they go to `test/out`.

For example, this draws the face at four moments after waking, and the second line tries a day on the wrist without compiling again:

    FRAMEWORK=android.jar LWJGL=lwjgl OUT=/tmp/para test/run.sh Look look.png 450 4 .3,.8,1.4,4
    FRAMEWORK=android.jar LWJGL=lwjgl OUT=/tmp/para test/run.sh again Wear 450

The first lines of each check say what it does. The number after `Wear` is the width of the screen. `Carve` is no check: it makes `assets/glass.bin`.

`test/android` holds Robolectric tests, which put the finished and shrunk code through the watch face library as the watch does. Classes for them are made with `CLASSFILE=--classfile KEEP_ALSO=test/android/keep_for_tests.pro tools/build.sh`.

| Test | What it tries |
| --- | --- |
| `TiltTest` | The arithmetic of the tilt and of the pace |
| `FaceTest` | Waking, tilting, touching, always-on and hiding, with nothing really drawn |
| `RealTest` | The same on a real driver, with a look at the pictures. It can be told to refuse sharing between ES 2 and ES 3, as Mali chips do |
| `BrokenTest`, `StepTest`, `SpareTest` | Broken and silently black graphics, missing files, a crash while starting, and how the outlines look with a reason |

The classes in `test/android/gl` take the place of Android's own graphics classes in the last two rows.

Credits and licences are in `licenses/`.
