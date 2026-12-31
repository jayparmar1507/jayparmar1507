# Akash Ganga Live

A watch face and star finder in one, for the Samsung Galaxy Watch 5 (44 mm, 450 x 450). The Akash Ganga watch is a galaxy under glass: the planets on hair-thin orbits round the Sun, polished steel hands, and a comet that runs the seconds. Round the edge stand slim ice-blue hour marks, a fine minute track, and the twelve figures of the zodiac in bronze gold, as their stars draw them, with a light that travels from one to the next. When the watch is held still under a star or planet, the watch fades away and that object steps forward with its name, its Indian name, its distance, and when its light set out, while small digits at the bottom keep the time. After a while the watch comes back.

The same show is in the APK twice:

| | Opens as |
| --- | --- |
| Akash Ganga Live | A watch face, in the watch's list of faces |
| Akash Ganga Sky | An app, from the app list or with one tap on the older "Akash Ganga" face |

It needs Wear OS 3 (Android 11) or later. The live face runs its own code, because faces made in Google's Watch Face Format cannot read the compass. Watches that were first sold with Wear OS 5 or later refuse such faces; there the app still works.

## How the show runs

| Moment | About |
| --- | --- |
| The wrist comes up: the watch is there at once, a ring of light runs out from the Sun, the galaxy lights up | 1 s |
| It looks quietly for what is above the glass; a gold ring closes round what it has found: the planet or the Moon on the dial, or the Sun if it is a star | 2 to 3 s |
| The dial opens: the marks fly out, and the planet or Moon comes forward from its own place on the dial. A star grows out of the Sun. The small time appears | 1.5 s |
| The object stays | 8 s, 11 s in the app |
| It sinks back to its place, and the dial closes round it | 2.1 s, 1.4 s with the button |

After that the watch stays until it is pointed somewhere else. Touch it to open the sky straight away; touch again, or turn the bezel in the app, to be led to the next thing. The numbers are at the top of `Stage.java`.

## The top button

While the sky is open, one press of the top button brings back the clock, with a wave of light from the button. So does the lower button, or a swipe. The clock then stays until it is touched or the screen next lights up.

A watch face is never told about the top button: pressed on the watch face, it opens the apps, and that stays so. On any other screen it leads back to the watch. So while the sky is open the face lays a clear, empty screen over itself (`Cover.java`) and goes on drawing underneath. The button closes that screen, and the face takes it as the sign to come back. On that screen a touch still leads to the next thing, and the bezel works as in the app.

If the watch does not let the face draw under the clear screen, it takes the screen away after 0.9 s, and after two such times in a row it never uses it again. The show then runs without the button. It has been tried on a computer only, not yet on a Watch 5.

The always-on display is a dim, still version of the dial, drawn once a minute with the compass off. The same picture is the first thing seen when the face starts, until the galaxy has been loaded beside it.

## If the galaxy cannot start

The face then shows a plain clock with the reason in small letters (`Spare.java`), never a black glass. It also remembers where a start ended, so after two starts in a row that died, the third shows that clock with the last step reached.

The first version did stay black on the watch. The AndroidX library always makes its drawing context as OpenGL ES 2 and shares it with the loading context, which is ES 3 here. Mali chips are reported to refuse that, and the library says nothing about it. `LiveFace` now makes the drawing context itself, as ES 3.

## What it does

- Real sky for the watch's own place and time: 5,044 stars, 26,000 faint ones along the Milky Way, 88 constellations, Sun, Moon and planets
- 239 things can step forward: 229 named stars, the planets, the Moon in its true phase and tilt, the Sun, and Sagittarius A*, the black hole at the heart of the galaxy
- Mercury to Saturn stand on the dial at their true places round the Sun, each by the figure of the sign it is in, and the Moon at its true place round the Earth. It shows its true phase when it comes forward
- Signs are the Indian (sidereal) ones, with the Lahiri offset
- Works in daylight and under cloud, because it calculates the sky; it does not use a camera
- Place from GPS, with the time zone as a first guess. Nothing is sent anywhere; it has no internet permission
- Edges fade to pure black, so the picture blends with the watch's bezel

## How to hold it

| The watch | What you see |
| --- | --- |
| Glass facing up, looking down at it | The sky the glass faces, above and behind you |
| Raised towards the sky, looking up at it | The sky straight behind the watch, like a window |

It switches by itself.

## What is real and what is drawn

- Directions agree with a standard ephemeris to better than 0.1 degrees. The watch's compass is the weak part and can be several degrees out near metal.
- Star surfaces are artistic: no telescope can show most stars as discs. Their colour follows the star's measured colour.
- The galaxy behind an object that has stepped forward is a chosen view, not the sky behind that object.
- Saturn's rings are drawn a little more open, and Jupiter's moons a little closer in, than they are. The moons are at their true angles.
- The black hole's bent light is calculated ray by ray. Its glowing disc is an artist's version.

## Files

| Path | Contents |
| --- | --- |
| `src/.../Astro.java` | Positions of the Sun, Moon, planets and stars |
| `src/.../Catalog.java` | Stars, names and constellations |
| `src/.../Pointing.java` | Which way the watch points |
| `src/.../Place.java` | Where the watch is |
| `src/.../Finder.java` | What the watch is aimed at, stepping forward, guiding |
| `src/.../Stage.java` | When the watch leaves and when it comes back |
| `src/.../Dial.java` | The watch itself, and how it opens and closes |
| `src/.../Jewels.java` | What it is made of: the galaxy in its well, the orbits, the outer circle, the hands |
| `src/.../LiveFace.java`, `MainActivity.java` | The show as a watch face, and as an app |
| `src/.../Cover.java` | The clear screen that makes the top button lead back to the clock |
| `src/.../Spare.java` | The plain clock for when the galaxy cannot be drawn |
| `src/.../Scene.java`, `Gfx.java`, `Shaders.java`, `Album.java` | Drawing |
| `assets/` | Maps and tables, made by `tools/make_data.py`; the outer circle, the galaxy, the comet and the Sun by `tools/make_frame.py`, which draws the recipe of the `akash-ganga-watchface` project finer; the smaller pieces by `tools/make_dial.py` and `tools/make_look.py` |
| `tools/get_libs.py` | Fetches the AndroidX and Kotlin libraries and the shrinker |
| `tools/build.sh` | Builds, shrinks and signs the APK |
| `test/` | Runs the show's own code and shaders on a computer. `test/android` holds Robolectric tests that put the shrunk face through the watch face library; with the classes in `test/android/gl` in place of Android's, `RealTest` draws on a real driver and can be told to refuse sharing between ES 2 and ES 3 |

## Build

    python3 tools/get_libs.py "$PWD/libs"
    mkdir -p work
    FRAMEWORK=android.jar LIBS=libs KEYSTORE=release.jks KS_PASS=... tools/build.sh "$PWD/work" "$PWD/Akash_Ganga_Live.apk"

Credits and licences are in `licenses/`.
