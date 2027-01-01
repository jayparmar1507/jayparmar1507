# Thunder Hammer for Galaxy Watch Ultra

An analog watch face, 480 x 480, in Google's Watch Face Format version 2. It needs Wear OS 5 or later. It has not been tried on a real Galaxy Watch Ultra yet.

What it does:

- A hammer lies in the sand on a dark night. Its rune glows slowly and far-off lightning lights the sky now and then
- Steel hands with a smooth second hand, and the date above 6 o'clock
- One tap: a ring of lightning sweeps the watch away, the hammer rises and flies to its owner's hand, his eyes light up, lightning strikes, a white flash, and the watch comes back. It takes 11.5 seconds
- Small live numbers show the time at the bottom while the scene runs. They follow the watch's 12 or 24 hour setting
- A separate dim always-on picture: outlines of the hammer, marks and hands
- The picture fades to black at the sides

## Files

| Path | Contents |
| --- | --- |
| `res/raw/watchface.xml` | The watch face, written by `tools/make_xml.py` |
| `res/drawable-nodpi/film.webp` | The scene: 194 pictures of 348 x 348 |
| `tools/make_art.py` | Draws every picture from the rendered film. The film itself is not in this folder |
| `tools/render_check.py` | Draws the face at any moment without a watch |
| `tools/check_face.py`, `check_numbers.py`, `check_memory.py` | Checks |
| `tools/make_preview.py` | Picker picture and icon |
| `tools/build.sh` | Builds and signs the package |

## Memory

Counted the way Google's rules count it (4 bytes a point, every picture of the film): 94.9 MB of 100 in use, 1.0 MB of 10 always-on. Nearly all of it is the film, so a longer or sharper film would not fit.

## How the scene works

The format plays a tapped picture by itself and tells nobody when it is running. So the numbers are always there, and the first and last picture of the film cover them with a piece of the resting night. While the film runs it is nearly clear at that place.
