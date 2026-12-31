"""Pictures of the premium dial: the galaxy in the well, the lamps that the metal reflects, the signs of the zodiac, and the small pieces.

  python make_look.py GALAXY.npy DEVANAGARI.ttf OLD_PARTS_DIR

GALAXY.npy: linear light, 2:1 map in galactic coordinates, centre in the middle, longitude growing to the left.
The font is Tiro Devanagari Hindi (OFL). OLD_PARTS_DIR holds the parts.png and parts.tsv that make_dial.py writes.
The always-on frame is drawn by the app itself: test/run.sh Bake assets/dial/frame_aod.png"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'assets')
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
tone = lambda x: np.clip((lambda x: (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14))(x * 1.02), 0, 1) ** (1 / 2.2)

def well(path, n=880, k=.80):
    """the view galaxy(3, -2.5, 60) of Finder.java, 440 units of the 450 wide, in the colours of SKY_F"""
    m = np.load(path).astype(np.float32); m = cv2.resize(m, (4096, 2048), interpolation=cv2.INTER_AREA); soft = cv2.GaussianBlur(m, (0, 0), 7)
    N = n * 2; c = ((np.arange(N) + .5) / N - .5) * 440 / 225; X, Y = np.meshgrid(c * k, -c * k); r2 = X * X + Y * Y; d = np.stack([X * 4 / (4 + r2), Y * 4 / (4 + r2), (4 - r2) / (4 + r2)], -1)
    l, b, t = math.radians(3), math.radians(-2.5), math.radians(60); f = np.array([math.cos(b) * math.cos(l), math.cos(b) * math.sin(l), math.sin(b)]); r = np.array([math.sin(l), -math.cos(l), 0]); u = np.cross(r, f)
    g = d @ np.stack([r * math.cos(t) - u * math.sin(t), u * math.cos(t) + r * math.sin(t), f]); x = ((.5 - np.arctan2(g[..., 1], g[..., 0]) / (2 * math.pi)) % 1) * 4096 - .5; y = (.5 - np.arcsin(np.clip(g[..., 2], -1, 1)) / math.pi) * 2048 - .5
    at = lambda a: cv2.remap(a, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); c, bl = at(m), at(soft)
    c = np.maximum(c + (c - bl) * .12, 0); l = (c @ np.float32([.25, .6, .15]))[..., None]; c = np.maximum(l + (c - l) * 1.42, 0); l = (c @ np.float32([.3, .6, .1]))[..., None]; c = (c * 2.7) ** 1.26; hi = ss(.10, .75, l * 2.7)
    c = c * (np.float32([.82, .95, 1.12]) * (1 - hi) + np.float32([1.10, .86, .58]) * hi); c /= 1 + .80 * c.mean(-1, keepdims=True); l = (c @ np.float32([.3, .6, .1]))[..., None]; c = l * np.float32([.78, .95, 1.30]) * .14 + c * .86; c = c + np.float32([.0028, .0070, .0185]) * (1 + 8.4 * bl[..., 2:])
    R = np.sqrt(r2)[..., None] / k; sh = 1 - .93 * ss(.36, .86, R); c = c * sh * sh * (3 - 2 * sh) * .70; rng = np.random.default_rng(1)
    v = cv2.resize(tone(c).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA) * 255 + rng.uniform(-.5, .5, (n, n, 1)); Image.fromarray(np.clip(v + .5, 0, 255).astype(np.uint8)).save(OUT + '/dial/deep.jpg', quality=91, subsampling=0)
    a = cv2.resize(tone(c * .036).astype(np.float32), (440, 440), interpolation=cv2.INTER_AREA); R = cv2.resize(R.astype(np.float32), (440, 440), interpolation=cv2.INTER_AREA); a = np.where(a < .045, 0, a) * (1 - ss(.70, .80, R))[..., None]; Image.fromarray(np.dstack([np.clip(a * 255 + .5, 0, 255), np.full((440, 440), 255.)]).astype(np.uint8)).save(OUT + '/dial/galaxy_aod.png', optimize=True)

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

def signs(font):
    N = 'मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुम्भ मीन'.split(); C = 828; im = Image.new('L', (12 * C, 128)); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, 92, layout_engine=ImageFont.Layout.RAQM)
    for i, n in enumerate(N):                      # those in the lower half stand the other way up, so all can be read
        t = Image.new('L', (C, 128)); ImageDraw.Draw(t).text((C / 2, 88), n, font=f, fill=255, anchor='ms', stroke_width=2); im.paste(t.rotate(180) if 3 <= i <= 8 else t, (i * C, 0))
    a = np.asarray(im.resize((3072, 48), Image.LANCZOS)); Image.fromarray(np.dstack([a, a, a])).save(OUT + '/signs.png', optimize=True)

def parts(old):
    rows = [l.rstrip('\n').split('\t') for l in open(old + '/parts.tsv')]; s = Image.open(old + '/parts.png'); o = Image.new('RGBA', (620, 292)); x = 2; out = ['sheet\t620\t292']
    for r in rows[1:]:
        if r[0] not in ('corona_0', 'corona_1', 'sun', 'moon'): continue
        u, v, w, h = map(int, r[1:5]); o.paste(s.crop((u, v, u + w, v + h)), (x, 2)); out.append('\t'.join([r[0], str(x), '2', r[3], r[4], *r[5:]])); x += w + 3
    r = [r for r in rows if r[0] == 'meteor'][0]; u, v, w, h = map(int, r[1:5]); o.paste(s.crop((u, v, u + w, v + h)), (2, 262)); out.append('\t'.join(['meteor', '2', '262', r[3], r[4], *r[5:]])); o.save(OUT + '/dial/parts.png', optimize=True); open(OUT + '/dial/parts.tsv', 'w').write('\n'.join(out) + '\n')

if __name__ == '__main__':
    well(sys.argv[1]); room(); signs(sys.argv[2]); parts(sys.argv[3])
    Image.open(OUT + '/moon.jpg').resize((512, 256), Image.LANCZOS).save(OUT + '/moon_s.jpg', quality=90)
