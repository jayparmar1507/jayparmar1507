"""Two small pictures of the dial: the lamps that the polished hands reflect, and the Moon beside the Earth. The outer circle, the galaxy, the comet and the Sun come from make_frame.py, the rest from make_dial.py."""
import os, math, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'assets')
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def room(n=128):
    """what a polished surface sees in every direction, for three finishes, side by side: direction r at r.xy / sqrt(2 + 2 r.z), stored as the root of light / 7"""
    q = ((np.arange(n) + .5) / n * 2 - 1); x, y = np.meshgrid(q, q); r2 = np.minimum(x * x + y * y, .9999); z = 1 - 2 * r2; s = 2 * np.sqrt(1 - r2); r = np.stack([x * s, y * s, z], -1); unit = lambda v: np.array(v, float) / np.linalg.norm(v)
    def lamp(c, turn, h, k):
        c = unit(c); u = unit(np.cross(c, [math.sin(turn), math.cos(turn), .01])); v = np.cross(c, u); z = r @ c; q0 = np.abs(r @ u) / np.maximum(z, .02) - h[0]; q1 = np.abs(r @ v) / np.maximum(z, .02) - h[1]; return (np.where(z > .02, (1 - ss(-k, k, q0)) * (1 - ss(-k, k, q1)), 0))[..., None]
    o = []
    for k in (.09, .16, .27):
        g = ss(-.7, 1., r[..., 1])[..., None]; c = np.array([.012, .016, .028]) * (1 - g) + np.array([.13, .17, .25]) * g
        for col, gain, d, turn, h in (((1., 1.03, 1.10), 5.2, (-.55, .70, .55), .5, (.42, .20)), ((.62, .80, 1.12), 3.0, (.95, .18, .45), .1, (.13, .62)), ((1.18, .92, .62), 2.4, (-.35, -.85, .48), 1.35, (.50, .11)), ((.95, 1., 1.10), 2.2, (.40, .80, .95), -.6, (.055, .50)), ((.55, .70, 1.), 1.1, (-.95, -.20, .42), 0., (.10, .45))): c = c + np.array(col) * gain * lamp(d, turn, h, k)
        o.append(np.sqrt(np.clip(c / 7, 0, 1)))
    a = np.hstack(o); Image.fromarray(np.dstack([np.clip(a * 255 + .5, 0, 255), np.full(a.shape[:2], 255.)]).astype(np.uint8)).save(OUT + '/dial/room.png', optimize=True)

if __name__ == '__main__':
    room(); Image.open(OUT + '/moon.jpg').resize((512, 256), Image.LANCZOS).save(OUT + '/moon_s.jpg', quality=90)
