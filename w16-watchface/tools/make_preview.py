"""Renders the picker preview and the launcher icon from the watch face file itself."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_check import Image, R, np, render


def shot(scale):
    return Image.fromarray((render(time='10:09:36', frame=20, ss=scale) * 255 + .5).astype(np.uint8))


shot(1).save(f'{R}/res/drawable-nodpi/preview.png', optimize=True)
icon = shot(2).resize((192, 192), Image.LANCZOS).convert('RGBA')
yy, xx = np.mgrid[0:192, 0:192] + .5 - 96
icon.putalpha(Image.fromarray((np.clip(96 - np.hypot(xx, yy), 0, 1) * 255).astype(np.uint8)))
os.makedirs(f'{R}/res/mipmap-nodpi', exist_ok=True)
icon.save(f'{R}/res/mipmap-nodpi/ic_launcher.png', optimize=True)
print('preview and icon written')
