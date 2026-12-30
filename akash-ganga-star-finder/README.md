# Akash Ganga Sky

A star finder for the Samsung Galaxy Watch 5 (44 mm, 450 x 450). Point the watch anywhere and it shows the sky exactly above its glass. Hold it still on a star or planet and that object steps forward out of the galaxy with its name, its Indian name, its distance, and when its light set out.

It opens from the "Akash Ganga" watch face with one tap, and also from the app list. It needs Wear OS 3 (Android 11) or later.

## What it does

- Real sky for the watch's own place and time: 5,044 stars, 26,000 faint ones along the Milky Way, 88 constellations, Sun, Moon and planets
- 239 things can step forward: 229 named stars, the planets, the Moon in its true phase and tilt, the Sun, and Sagittarius A*, the black hole at the heart of the galaxy
- Tap, or turn the bezel, to be guided to the next bright thing that is up now
- Works in daylight and under cloud, because it calculates the sky; it does not use a camera
- Place from GPS, with the time zone as a first guess. Nothing is sent anywhere; the app has no internet permission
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
| `src/.../Scene.java`, `Gfx.java`, `Shaders.java` | Drawing |
| `assets/` | Maps and tables, made by `tools/make_data.py` |
| `tools/build.sh` | Builds and signs the APK |
| `test/` | Runs the app's own code and shaders on a computer |

## Build

    mkdir -p work
    FRAMEWORK=android.jar KEYSTORE=release.jks KS_PASS=... tools/build.sh "$PWD/work" "$PWD/Akash_Ganga_Star_Finder.apk"

Credits and licences are in `licenses/`.
