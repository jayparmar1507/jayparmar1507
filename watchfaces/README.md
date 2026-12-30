# Watch faces

Animated 3D watch faces for Wear OS 4 and later (Watch Face Format, no app code). Each face is its own APK.

| Folder | What it is |
|---|---|
| `faces/<name>/scene.js` | the 3D characters, their moves, the still cut-outs (`face.sprites`) and the tap clips (`face.clips`) |
| `faces/<name>/face.json` | name, package, which pose shows in which second, tap clips, positions and colours of the time, date, battery, steps, pulse |
| `faces/<name>/art/` | pictures cut from the photos (not on GitHub) |
| `engine/` | three.js, fonts, digit shapes, the clip recorder |
| `tools/build.py` | cut-outs and tap clips -> checked, signed APK |
| `tools/simulate.py` | draws a face from its finished `watchface.xml`, to check it without a watch |

## Build

    tools/setup.sh          # once per machine
    ./make.sh deadpool      # writes out/deadpool-watchface.apk

## Add a face

1. Copy the closest folder in `faces/`, put the new pictures in `art/`, and change the characters, `face.sprites` and `face.clips` in `scene.js`.
   Every tap clip must finish in the rest pose, so that it blends into the still pictures.
2. Give `face.json` a new `package`, `label` and colours, then run `./make.sh <name>`.

To update a face already on the watch, raise `versionCode` and sign with the same key in `signing/`.
If that key is lost, remove the old face from the watch before installing the new one.

## Keep it light

The watch unpacks every frame of every clip into memory, and full-screen clips that start by themselves made it hang.
So nothing plays by itself: `actors` and `effects` in `face.json` are still pictures that the watch slides and tilts at 15 frames a second.
Clips run on a tap only, cover part of the screen and have about 13 frames. `build.py` prints the memory total: stay under 20 MB.
Below 16% battery all self-made motion stops.

`tools/cut_*.py` are the scripts that cut the two source photos into parts.
