"""make_light.py HEMI.npy FONT.ttf ASSETS: the light of the room (light.bin) and the 31 numbers of the date (dates.bin).

HEMI.npy: what a mirror sees in every direction, 1024 x 1024 x 3, stored so that straight up is in the middle.
light.bin: 512, 256 ... 1 wide, three numbers of 9 bits with a common power of two. dates.bin: for each day 160 x 96 points over 40 x 24 units: how far inside the edge, and height squared, 16 bits each.
"""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont


def packed(a):
    a = np.clip(a, 0, 65408); m = np.maximum(a.max(-1), 1e-9); e = np.clip(np.floor(np.log2(m)) + 16, 0, 31); s = 2. ** (e - 24); over = np.floor(m / s + .5) > 511; e = e + over; s = 2. ** (e - 24)
    q = np.clip(np.floor(a / s[..., None] + .5), 0, 511).astype(np.uint32); return (q[..., 0] | q[..., 1] << 9 | q[..., 2] << 18 | e.astype(np.uint32) << 27).astype('<u4').tobytes()


def number(n, font, k=16, z=4):
    """a skin stretched over the shape of the number: the height of a liquid that fills it"""
    W, H = 40 * k, 24 * k; i = Image.new('L', (W, H)); ImageDraw.Draw(i).text((W / 2, H / 2), str(n), font=font, fill=255, anchor='mm'); m = np.asarray(i) > 127
    d = (cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)) / k; q = cv2.resize(m.astype(np.float32), (W // z, H // z), interpolation=cv2.INTER_AREA); u = np.zeros_like(q); h = (z / k) ** 2
    for _ in range(900): u = (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1) + 4 * h) / 4 * np.clip(q, 0, 1)
    u = cv2.GaussianBlur(cv2.resize(u, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 3.) * 1.25; u = np.where(d > 0, np.maximum(u, 2.6 * np.minimum(d, .35)), 2.6 * d); a = np.dstack([d, u]).astype(np.float32); return cv2.resize(a, (160, 96), interpolation=cv2.INTER_AREA).astype('<f2').tobytes()


if __name__ == '__main__':
    a = np.load(sys.argv[1]).astype(np.float32); out = b''
    while a.shape[0] > 1: a = a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, 3).mean((1, 3)); out += packed(a)
    open(sys.argv[3] + '/light.bin', 'wb').write(out); f = ImageFont.truetype(sys.argv[2], 312); open(sys.argv[3] + '/dates.bin', 'wb').write(b''.join(number(n, f) for n in range(1, 32)))
