"""make_chandra.py DISC.npy HEMI.npy FONT.ttf ASSETS: the pictures of the Moon face.

DISC.npy: the Moon as seen from the Earth, 8192 x 8192 x 4, the bottom row first: slope to the right, slope upwards, height in km, brightness. make_chandra_disc.py makes it from the maps of LOLA, Clementine and LROC.
HEMI.npy: what a mirror sees in every direction, 1024 x 1024 x 3, straight up in the middle.

slope.eac   how the ground leans, two channels      horizon.eac  how high the horizon stands in the west and in the east, two channels
bright.eac  brightness, one channel                 light.bin    the light round the watch for the steel hands, 9 bits a colour with a common power
dates.bin   the numbers 1 to 31, how far each point is inside the edge

The .eac files are in the EAC form of OpenGL ES 3.0, all sizes from 2048 down to 1, so that a watch can hand them to its graphics chip as they are.
"""
import sys, numpy as np, cv2
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont

SIZE, RADIUS, KM = 2048, .4883, 1737.4      # the Moon fills nearly the whole picture
LEAN, LOW, SPAN, WHITE = .75, -.10, .62, 1.10      # what the numbers from 0 to 1 stand for
TABLE = np.array([[-3, -6, -9, -15, 2, 5, 8, 14], [-3, -7, -10, -13, 2, 6, 9, 12], [-2, -5, -8, -13, 1, 4, 7, 12], [-2, -4, -6, -13, 1, 3, 5, 12], [-3, -6, -8, -12, 2, 5, 7, 11], [-3, -7, -9, -11, 2, 6, 8, 10], [-4, -7, -8, -11, 3, 6, 7, 10], [-3, -5, -8, -11, 2, 4, 7, 10], [-2, -6, -8, -10, 1, 5, 7, 9], [-2, -5, -8, -10, 1, 4, 7, 9], [-2, -4, -8, -10, 1, 3, 7, 9], [-2, -5, -7, -10, 1, 4, 6, 9], [-3, -4, -7, -10, 2, 3, 6, 9], [-1, -2, -3, -10, 0, 1, 2, 9], [-4, -6, -8, -9, 3, 5, 7, 8], [-3, -5, -7, -9, 2, 4, 6, 8]], np.int64)


@njit(parallel=True)
def eac(a, T):
    """one channel, numbers from 0 to 1, into blocks of 4 x 4 points of 64 bits"""
    H, W = a.shape; h, w = (H + 3) // 4, (W + 3) // 4; out = np.zeros((h, w, 8), np.uint8)
    for j in prange(h):
        v = np.zeros(16); pick = np.zeros(16, np.int64); keep = np.zeros(16, np.int64)
        for i in range(w):
            for x in range(4):
                for y in range(4): v[x * 4 + y] = min(max(a[min(j * 4 + y, H - 1), min(i * 4 + x, W - 1)], 0.), 1.) * 2047.
            lo, hi = v.min(), v.max(); best = 1e18; bb = bm = bt = 0
            if hi - lo < 4 or (hi - lo) < 30:      # nearly even: the finest steps
                m0, m1 = 0, 1
            else: m0, m1 = -1, -1
            for t in range(16):
                span = float(T[t].max() - T[t].min()); g = int((hi - lo) / 8. / span + .5)
                for m in range(max(g - 1, 0) if m0 < 0 else 0, min(max(g + 1, 1), 15) + 1):
                    f = 8. * m if m > 0 else 1.; c = (lo + hi) / 2 - f * (T[t].max() + T[t].min()) / 2.; b0 = int((c - 4) / 8. + .5)
                    for b in range(max(b0 - 1, 0), min(b0 + 1, 255) + 1):
                        e = 0.
                        for k in range(16):
                            low = 1e18; at = 0
                            for q in range(8):
                                z = b * 8 + 4 + T[t, q] * f; z = min(max(z, 0.), 2047.); z = (z - v[k]) ** 2
                                if z < low: low = z; at = q
                            e += low; keep[k] = at
                            if e >= best: break
                        if e < best: best = e; bb = b; bm = m; bt = t; pick[:] = keep
            bits = 0
            for k in range(16): bits = (bits << 3) | pick[k]
            out[j, i, 0] = bb; out[j, i, 1] = bm << 4 | bt
            for k in range(6): out[j, i, 2 + k] = (bits >> (40 - 8 * k)) & 255
    return out


@njit(parallel=True)
def horizon(h, q0, dq):
    """how high the ground stands before the sun, for a sun low in the west (0) and in the east (1); sine of the angle against the smooth ball"""
    n = h.shape[0]; o = np.zeros((n, n, 2), np.float32); dq1 = 1. / dq
    for j in prange(n):
        Y = q0 + j * dq
        for i in range(n):
            X = q0 + i * dq; r2 = X * X + Y * Y
            if r2 >= .9995: continue
            Z = np.sqrt(1 - r2); l = np.sqrt(X * X + Z * Z); h0 = 1 + (h[j, i] + .01) / 1737.4
            for side in range(2):
                s = -1. if side == 0 else 1.; dx, dz = s * Z / l, -s * X / l; best = -.10; d = dq * 1.2
                while d < .16:
                    c, e = np.cos(d), np.sin(d); z = Z * c + dz * e
                    if z <= .01: break
                    x = (X * c + dx * e - q0) * dq1; y = (Y * c - q0) * dq1; a, b = int(x), int(y)
                    if a < 0 or b < 0 or a >= n - 1 or b >= n - 1: break
                    u, v = x - a, y - b; k = 1 + ((h[b, a] * (1 - u) + h[b, a + 1] * u) * (1 - v) + (h[b + 1, a] * (1 - u) + h[b + 1, a + 1] * u) * v) / 1737.4
                    t = (k * c - h0) / (k * e)
                    if t > best: best = t
                    d = d * 1.07 + dq * .35
                o[j, i, side] = best / np.sqrt(1 + best * best)
    return o


def smaller(a): return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, -1).mean((1, 3))


def steps(a, path):
    """all sizes, one after another; channels one block after the other, as the graphics chip wants them"""
    out = b''; worst = []
    while True:
        out += np.concatenate([eac(np.ascontiguousarray(a[..., c]).astype(np.float64), TABLE) for c in range(a.shape[2])], -1).tobytes()
        if a.shape[0] == 1: break
        a = smaller(a)
    open(path, 'wb').write(out); print(path, len(out), flush=True)


def packed(a):
    a = np.clip(a, 0, 65408); m = np.maximum(a.max(-1), 1e-9); e = np.clip(np.floor(np.log2(m)) + 16, 0, 31); s = 2. ** (e - 24); e = e + (np.floor(m / s + .5) > 511); s = 2. ** (e - 24)
    q = np.clip(np.floor(a / s[..., None] + .5), 0, 511).astype(np.uint32); return (q[..., 0] | q[..., 1] << 9 | q[..., 2] << 18 | e.astype(np.uint32) << 27).astype('<u4').tobytes()


def number(n, font, w=64, h=40, k=8):
    """how far inside the number: 128 is the edge, 8 steps are one point of the picture"""
    i = Image.new('L', (w * k, h * k)); ImageDraw.Draw(i).text((w * k / 2, h * k / 2), str(n), font=font, fill=255, anchor='mm'); m = (np.asarray(i) > 127).astype(np.uint8)
    d = (cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)) / k; return np.clip(np.rint(128 + 16 * cv2.resize(d, (w, h), interpolation=cv2.INTER_AREA)), 0, 255).astype(np.uint8)


if __name__ == '__main__':
    disc, hemi, font, to = sys.argv[1:5]; O = np.load(disc, mmap_mode='r'); half = np.zeros((4096, 4096, 4), np.float32)
    for j in range(0, 4096, 256): half[j:j + 256] = smaller(np.asarray(O[2 * j:2 * j + 512]).astype(np.float32))
    n = 4096; dq = 1 / (n * RADIUS); H = horizon(np.ascontiguousarray(half[..., 2]), (.5 - n / 2) * dq, dq); print('horizon', np.percentile(H, [1, 50, 99, 100]), flush=True)
    steps(smaller(half[..., :2]) / (2 * LEAN) + .5, to + '/slope.eac'); steps(smaller(np.sqrt(np.clip((H - LOW) / SPAN, 0, 1))), to + '/horizon.eac'); steps(np.sqrt(np.clip(smaller(half[..., 3:]) / WHITE, 0, 1)), to + '/bright.eac')
    a = np.load(hemi).astype(np.float32); out = b''
    while a.shape[0] > 1:
        a = smaller(a)
        if a.shape[0] <= 256: out += packed(a)
    open(to + '/light.bin', 'wb').write(out); f = ImageFont.truetype(font, 8 * 34); open(to + '/dates.bin', 'wb').write(np.vstack([np.hstack([number(r * 8 + c + 1, f) if r * 8 + c < 31 else np.zeros((40, 64), np.uint8) for c in range(8)]) for r in range(4)]).tobytes())
