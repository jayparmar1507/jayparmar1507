# Watch faces

Animated 3D watch faces for Wear OS 4 and later (Watch Face Format, no app code). Each face is its own APK.

| Folder | What it is |
|---|---|
| `faces/<name>/scene.js` | the 3D characters, their moves, and the list of clips to record |
| `faces/<name>/face.json` | name, package, clips, positions and colours of the time, date, battery, steps, pulse |
| `faces/<name>/art/` | pictures cut from the photos (not on GitHub) |
| `engine/` | three.js, fonts, digit shapes, the clip recorder |
| `tools/build.py` | recorded clips -> checked, signed APK |
| `tools/simulate.py` | draws a face from its finished `watchface.xml`, to check it without a watch |

## Build

    tools/setup.sh          # once per machine
    ./make.sh deadpool      # writes out/deadpool-watchface.apk and out/deadpool-watchface-light.apk

## Add a face

1. Copy the closest folder in `faces/`, put the new pictures in `art/`, and change the characters and `face.clips` in `scene.js`.
   Every clip must finish in the rest pose, so that it blends into the still picture.
2. Give `face.json` a new `package`, `label` and colours, then run `./make.sh <name>`.

To update a face already on the watch, raise `versionCode` and sign with the same key in `signing/`.
If that key is lost, remove the old face from the watch before installing the new one.

`light` builds use half the frames at a lower resolution, so all clips together stay under 100 MB of memory.
`tools/cut_*.py` are the scripts that cut the two source photos into parts.
