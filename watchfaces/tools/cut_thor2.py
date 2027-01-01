"""Cut the sharpened Thor picture into jointed parts with surface, depth and glow maps.  usage: cut_thor2.py <thor 4x> <axe 4x> <art dir>
All coordinates are pixels of the original photo. thor 4x covers x 150-460, y 0-440; axe 4x covers 256 x 516."""
import sys, json, cv2, numpy as np
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as D, label, map_coordinates as MC
rs = np.random.default_rng(7); out = sys.argv[3]; K = 4; X0 = 150
im = cv2.imread(sys.argv[1])[:, :, ::-1].astype(float); H, W = im.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; SX, SY = xx / K + X0, yy / K
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def poly(p, soft=1.2, k=K, x0=X0, y0=0, shape=None):
    m = np.zeros(shape or (H, W), 'uint8'); cv2.fillPoly(m, [np.int32(np.round((np.array(p, float) - [x0, y0]) * k * 16))], 255, cv2.LINE_AA, 4); return G(m / 255., soft)
pale = (im.min(2) > 236) & (im.max(2) - im.min(2) < 12); lab, n = label(pale); big = np.bincount(lab.ravel()) > 2500; big[0] = False
for e in (lab[0], lab[:, 0], lab[:, -1]): big[np.unique(e)] = True
big[0] = False; fig = np.clip((G((~cv2.dilate(big[lab].astype('uint8'), np.ones((5, 5), 'uint8')).astype(bool)).astype(float), 1.3) - .35) / .5, 0, 1)
P = dict(
 head=[(290,0),(375,0),(375,98),(359.5,101),(355.5,103.2),(351,103.8),(346,103.2),(341,101.4),(334,97.3),(328,91.7),(323.5,87),(320.5,82),(318.6,77),(317.6,73.8),(311.5,73.2),(309.4,76),(307,76.8),(303,74.5),(290,50)],
 uarmR=[(246,134),(251,130),(258,126.5),(266,125),(275,127.2),(284,132),(290,138),(293.5,147),(293,158),(289,168),(283,178),(279,190),(275.5,205),(270,220),(263,229.5),(255,234),(248,232.5),(242,229),(236,224.5),(230,222.3),(224,222.8),(219,225),(214.5,230),(215.5,222),(220,210),(223.5,196),(224,182),(226.5,174),(230,167.5),(232,160),(234,148),(239,140.5)],
 farmR=[(215,229),(222,224.4),(229,224.2),(235,226.3),(241,231),(246,234),(252,234.5),(254,240),(252.5,247),(255,262),(254,280),(251,290),(250.5,318),(250,328),(243,330),(222,331),(216.5,331),(216,322),(213,317),(213.8,308),(210.5,290),(207,272),(204,256),(204.6,250),(208.5,245),(209.5,239)],
 handR=[(219.5,333),(226,327.2),(240,325.8),(249,327.3),(256,332.5),(261,341),(264.7,350),(263,355),(257.5,354),(254,348.6),(251,349),(248.5,354),(247.8,362),(249.5,368),(252.5,371.5),(244.3,375),(229,367.5),(222,357),(218.8,351),(218.3,342)],
 uarmL=[(395,139),(401,145),(405.5,154),(408,165),(407.5,175),(405,184),(405.5,195),(407.5,207),(408.5,222),(407.5,229),(402,232.4),(396,234),(389,232),(385.5,227),(385.5,219),(388,213),(392,203),(393.5,195),(393,190),(390,186.8),(387,186.6),(390,182),(395,170),(399,153),(397.3,149)],
 farmL=[(387,229),(395,233.2),(403,231.6),(409,235),(414,240),(416.5,243.5),(419.5,242.8),(423,247),(427,257),(430,270),(434,288),(438,304),(438.5,313),(436,317.5),(420,319.5),(414,324),(408.5,322.5),(406.5,315),(404,309),(400.8,305),(400.8,299),(396.5,292),(392.5,287.6),(391,278),(390.5,265),(389,250),(386,240)],
 handL=[(415,321),(424,317.3),(434,316),(439,322),(445,332),(448,338),(446.5,346),(445,355),(438,358.5),(428,358.5),(420,355.5),(419,350),(424,347),(419,338),(415,331)])
hammer = [(163,310),(189,311),(221,327),(251,347),(277,352.5),(277.5,337),(288,333),(351,357.5),(353,371),(333,420),(323,426),(300,425),(255,402),(248,386),(251,374),(248,366),(218,356),(183,342),(164,331)]
grey = im.mean(2); sat = im.max(2) - im.min(2); lum = grey / 255
red = G(((im[..., 0] > 1.7 * im[..., 1] + 14) & (im[..., 0] > 1.5 * im[..., 2]) & (im[..., 1] < 95)).astype(float), 1.5)
red = G(cv2.dilate((red > .35).astype('uint8'), np.ones((7, 7), 'uint8')).astype(float), 1)
M = {k: poly(v) for k, v in P.items()}
def noise(shape, s, seed=0): r = np.random.default_rng(seed); n = G(r.standard_normal(shape), s); return n / n.std()
def bleed(rgb, good):
    i = D(~good, return_distances=False, return_indices=True); return rgb[i[0], i[1]]
def braid(s, t, per):                 # three woven strands: height 0..1 and the gaps between them;  s along, t across (-1..1)
    h = np.zeros_like(s); gap = np.zeros_like(s)
    for i in range(3):
        ph = 2 * np.pi * (s / per + i / 3); c = .58 * np.sin(ph); over = np.cos(ph * 2 + .6) * .25; d = np.abs(t - c) / .30; b = np.clip(1 - d * d, 0, 1) ** .5 * (1 + over); top = b > h; h = np.where(top, b, h)
    return h * (np.abs(t) < 1)
def axis(a, b, half):                 # local coordinates along a band of the armour
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); u = (b - a) / L; X, Y = SX - a[0], SY - a[1]; s = X * u[0] + Y * u[1]; t = (-X * u[1] + Y * u[0]) / half; return s, t, st(0, 3, s) * st(0, 3, L - s) * st(1.12, .98, np.abs(t))
# ---- surface detail on the whole figure: steel, leather
metal = G(((lum > .50) & (sat < 26) & (fig > .9)).astype(float), 1.5) > .5; metal = cv2.morphologyEx(metal.astype('uint8'), cv2.MORPH_OPEN, np.ones((9, 9), 'uint8'))
l2, _ = label(metal); c = np.bincount(l2.ravel()); metal = (c[l2] > 900) & (l2 > 0) & (M['uarmR'] < .3); inside = D(metal) / K
line = lambda d, at, w: np.exp(-((d - at) / w) ** 2)
groove = (line(inside, 2.1, .34) + .7 * line(inside, 3.1, .24)) * metal
knots = np.zeros((H, W))
for a, b, hw, per in (((306, 128), (354, 166), 5.2, 17), ((389, 132), (369, 166), 5.0, 17), ((223, 254), (227, 306), 7.5, 22)):
    s, t, w = axis(a, b, hw); knots = np.maximum(knots, braid(s, t, per) * w * metal)
    groove = np.maximum(groove * (1 - w * .9), 0) + .8 * np.exp(-((np.abs(t) - 1.12) / .07) ** 2) * st(-1.5, 1, s) * metal * (w > -1) * (np.abs(t) < 1.4) * st(-2, 0, (np.hypot(b[0]-a[0], b[1]-a[1])) - s)
scr = np.zeros((H, W), 'uint8')
for _ in range(1500):
    x, y = rs.integers(0, W), rs.integers(0, H); a, l = rs.normal(.5, .5), rs.exponential(26); cv2.line(scr, (x, y), (int(x + np.cos(a) * l), int(y + np.sin(a) * l)), int(rs.integers(60, 255)), 1, cv2.LINE_AA)
scr = G(scr / 255., .5); dent = noise((H, W), 5, 2) * .5 + noise((H, W), 2, 3) * .5
leather = (lum < .30) & (sat < 30) & (fig > .9); lw = G(leather.astype(float), 2); cell = noise((H, W), 1.5, 4); cell = -np.sqrt(np.abs(cell) + .05)                # fine wrinkled grain
seam = G(np.clip(G(lum, 1) - G(lum, 5), None, 0) * -1, .8); seam = np.clip(seam * 26, 0, 1) * lw                                            # panel lines already in the suit
mw = G(metal.astype(float), 1.0); hgt = 11 * (G(lum, 1.1) - G(lum, 16)) + mw * (-1.5 * groove + 1.9 * knots + .35 * dent * .5 - .5 * scr) + lw * .20 * cell - 1.1 * seam
tone = 1 + mw * (-.34 * groove + .30 * (knots - .42 * (knots > .02)) + .05 * dent + .16 * scr) + lw * .05 * cell - .35 * seam
rgb0 = np.clip(im * tone[..., None], 0, 255); glow0 = np.clip(groove * 1.0 + .75 * seam * st(.1, .5, seam) + .55 * G((knots > .02).astype(float), .6) * (1 - st(.25, .6, knots)) * mw, 0, 1)
meta = {}
def save(name, rgb, a, h, depth, glow, met, k, x0, y0):
    """colour+alpha, then (normal x, normal y, depth), then (glow, metal, strands)"""
    gy, gx = np.gradient(h + depth * k * .55); n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    ys, xs = np.where(a > .01); p = 6; y1, y2, x1, x2 = max(0, ys.min() - p), min(a.shape[0], ys.max() + p), max(0, xs.min() - p), min(a.shape[1], xs.max() + p); s = np.s_[y1:y2, x1:x2]
    rgb = bleed(rgb, a > .93); wr = lambda f, x: cv2.imwrite(f'{out}/{f}.png', x.clip(0, 255).round().astype('uint8')[:, :, [2, 1, 0, 3] if x.shape[2] == 4 else [2, 1, 0]], [cv2.IMWRITE_PNG_COMPRESSION, 4])
    dm = max(depth.max(), 1e-3); wr(name, np.dstack([rgb, a * 255])[s]); wr(name + '_n', np.dstack([n[..., 0] * 127.5 + 127.5, n[..., 1] * 127.5 + 127.5, depth / dm * 255])[s]); wr(name + '_m', np.dstack([glow, met[0], met[1]])[s] * 255)
    meta[name] = [x0 + x1 / k, y0 + y1 / k, (x2 - x1) / k, (y2 - y1) / k, float(dm)]
def inflate(a, R, k=K): d = D(a > .5) / k; t = np.minimum(d / R, 1); return G(np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * R, 1.2 * k) * (a > .01)
off = {}
for n in ('uarmR', 'farmR', 'handR', 'uarmL', 'farmL', 'handL'):
    a = fig * M[n] * (1 - np.clip(red * (n in ('farmR', 'uarmR')), 0, 1)) if n != 'handR' else fig * M[n] * (1 - G(cv2.dilate(((im[..., 0] > 2.3 * im[..., 1]) & (im[..., 1] < 105)).astype('uint8'), np.ones((9, 9), 'uint8')).astype(float), 1.2)).clip(0, 1)
    l2, _ = label(a > .4); c = np.bincount(l2.ravel()); c[0] = 0; a = a * cv2.dilate((l2 == c.argmax()).astype('uint8'), np.ones((3, 3), 'uint8'))
    skin = n.startswith('hand'); R = dict(uarmR=30, farmR=22, handR=15, uarmL=14, farmL=20, handL=13)[n]
    save(n, rgb0, a, hgt * (1.4 if skin else 1), inflate(a, R), glow0 * (not skin), (mw, np.zeros_like(a)), K, X0, 0)
# ---- torso: what the arms, head and hammer covered is filled in
gone = np.clip(np.maximum.reduce([M[k] for k in P] + [poly(hammer)]), 0, 1); hole = gone > .02
torso = poly([(300,86),(309,84),(312,60),(350,60),(349.5,104),(356,105),(362,112),(376,114.5),(386,117),(394,126),(396,136),(399,151),(394,172),(388,187),(393,190),(393.5,196),(391,206),(387,216),(386.5,228),(389,245),(390.5,262),(391,290),(394,308),(399,340),(402,440),(262,440),(266,380),(271,330),(276,300),(282,272),(283.5,250),(282,228),(278,205),(272,185),(262,160),(252,140),(248,128),(255,117),(268,110),(284,107)], 1.6)
body = np.clip(fig - red, 0, 1); good = (body > .97) & ~cv2.dilate(hole.astype('uint8'), np.ones((13, 13), 'uint8')).astype(bool)
skinarea = poly([(306,55),(354,55),(349,108),(326,112),(320,93),(306,86.5)], 1) > .5
f1 = bleed(im, good & ~skinarea & (lum < .35)); f1 = np.dstack([G(f1[..., c], 9) for c in range(3)]) * .62
sk = good & skinarea & (sat > 40); f2 = bleed(im, sk); f2 = np.dstack([G(f2[..., c], 10) for c in range(3)]) * .72
fill = np.where(skinarea[..., None], f2, f1); hs = G(hole.astype(float), 2.2)[..., None]; rgb = rgb0 * (1 - hs) + fill * hs
a = np.where(hole, torso, np.minimum(body, 1)) * np.maximum(torso, 0); rim = poly([(266,122),(278,123.5),(290,131),(297.5,144),(297,160),(291,176),(284,190),(274,200),(262,190),(250,140)], 2) * hs[..., 0]; rgb *= (1 - .55 * rim)[..., None]
m = cv2.morphologyEx((a > .5).astype('uint8'), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (19, 19))); a *= np.clip(G(cv2.dilate(m, np.ones((5, 5), 'uint8')).astype(float), 1) * 1.1, 0, 1)
save('torso', rgb, a, hgt * (1 - hs[..., 0]), inflate(a, 44), glow0 * (1 - hs[..., 0]), (mw * (1 - hs[..., 0]), np.zeros_like(a)), K, X0, 0)
# ---- head at twice the size: real strands for hair, beard and brows
k = 8; hx, hy, hw, hh = 294, 0, 82, 112; c = im[hy*4:(hy+hh)*4, (hx-X0)*4:(hx-X0+hw)*4]; I = cv2.resize(c, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC).astype(float).clip(0, 255); h8, w8 = I.shape[:2]
Y, X = np.mgrid[0:h8, 0:w8]; X, Y = X / k + hx, Y / k + hy; a = cv2.resize(fig[hy*4:(hy+hh)*4, (hx-X0)*4:(hx-X0+hw)*4], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC).clip(0, 1) * poly(P['head'], 2, k, hx, hy, (h8, w8))
orange = st(60, 92, I[..., 0] - I[..., 2]) ; pl = lambda p, s=10: poly(p, s, k, hx, hy, (h8, w8))
hair = pl([(290,-5),(375,-5),(375,31),(366,30.5),(361,31.6),(355,32.5),(350,30.5),(345,28.5),(338,29),(331,33),(329,40),(325,48),(322.5,58),(322.3,70),(317.8,72),(317.3,57),(314,50.5),(310,48.6),(306,50.5),(305.2,56),(307,64),(311,70),(310,76),(290,80)], 6)
beard = pl([(318,66),(322.5,66),(324,72),(330,77.5),(338,80),(342,77.5),(347,75.2),(353,75),(358,76.5),(363,78),(366,84),(366,106),(340,106),(326,94),(319,82)], 9) * (1 - .85 * pl([(344,83),(347,82),(353,82),(358,83.2),(360,85.5),(356,86.3),(346,86.3)], 5)); beard *= 1 - .45 * pl([(341,88),(347,86.5),(357,86.5),(360,90),(357,97),(345,97)], 12)
brow = pl([(338,48.6),(342,47.1),(348,47.2),(353,49.6),(354.5,53),(350,54.2),(344,52),(339.5,50.4)], 7) + pl([(357.5,53.8),(359,51),(363,49.3),(367.5,49),(367,53),(363,54.8),(359,55.8)], 6)
ang = lambda cx, cy, tang: np.arctan2(Y - cy, X - cx) + (np.pi / 2 if tang else 0)
t_h = ang(341, 66, 1) + .22 * np.sin(X * .35 + Y * .2); t_b = np.arctan2(Y - 62, (X - 345) * .55) + .25 * np.sin(X * .5); t_w = np.full_like(X, -.12)
def lic(th, seed, L=26, s=.75):
    n = G(np.random.default_rng(seed).standard_normal((h8, w8)), s); acc = np.zeros((h8, w8)); gy, gx = np.mgrid[0:h8, 0:w8].astype(float)
    for d in (1, -1):
        px, py = gx.copy(), gy.copy()
        for i in range(L): acc += MC(n, [py, px], order=1, mode='reflect'); t = MC(th, [py, px], order=0, mode='nearest'); px += d * np.cos(t) * 1.4; py += d * np.sin(t) * 1.4
    return acc / acc.std()
Lh, Lb, Lw = lic(t_h, 1, 30), lic(t_b, 2, 13), lic(t_w, 3, 9); Lc = lic(t_h, 5, 30, 3.2)                                       # Lc: wider locks
strand = hair * (.62 * Lh + .75 * Lc) + beard * Lb * .9 + brow * Lw * .7; hm = np.clip(hair + beard * .8 + brow * .8, 0, 1)
L8 = I.mean(2) / 255; v = np.clip(1 + .20 * strand, .35, 1.75); dark = np.clip(-strand, 0, 2) * .5
I2 = I * v[..., None]; I2 *= 1 - hm[..., None] * (np.array([.10, .26, .44]) * dark[..., None] + np.array([.10, .15, .22])); I2 += (np.clip(strand - .9, 0, 2) * 22 * hm)[..., None] * np.array([1.25, 1., .62])
pore = noise((h8, w8), 1.3, 8); skinm = np.clip(1 - hm, 0, 1); I2 *= (1 + .022 * pore * skinm)[..., None]
bump = lambda cx, cy, sx, sy, r=0: np.exp(-((((X - cx) * np.cos(r) + (Y - cy) * np.sin(r)) / sx) ** 2 + ((-(X - cx) * np.sin(r) + (Y - cy) * np.cos(r)) / sy) ** 2))
dep = inflate(a, 30, k) * 1.0 + 7.5 * bump(356.5, 66, 4.2, 9, -.08) + 3.5 * bump(357, 71, 4.5, 3) + 3.2 * bump(346, 50.5, 7, 3) + 3 * bump(363, 51.5, 5, 3) - 2.6 * bump(343.5, 57, 5, 3) - 2.2 * bump(361, 58.5, 3.4, 3) + 3.2 * bump(338, 66, 7, 7) + 2.2 * bump(352, 79, 8, 3) + 1.5 * bump(351.5, 84.5, 6, 2) + 4.2 * bump(351, 96, 9, 7) + 3 * hair - 2 * bump(311.5, 60, 3.5, 7) + 1.5 * bump(309, 52, 4, 3); dep = G(dep, 5) * (a > .01); dep -= dep[a > .5].min(); dep = np.clip(dep, 0, None)
hg = 9 * (G(L8, 2) - G(L8, 24)) + 1.15 * strand * hm + .10 * pore * skinm
save('head', I2, a, hg, dep, np.zeros_like(a), (np.zeros_like(a), hm), k, hx, hy)
# ---- axe
b = cv2.imread(sys.argv[2])[:, :, ::-1].astype(float); h, w = b.shape[:2]; ay, ax = np.mgrid[0:h, 0:w] / 4.; bl = b.mean(2) / 255; bs = b.max(2) - b.min(2)
pale = (b.min(2) > 232) & (bs < 10); lab, _ = label(pale); cnt = np.bincount(lab.ravel()); paper = (cnt[lab] > 5200) & pale; paper |= ((ax - 200) ** 2 + (ay - 72) ** 2 > 200.5 ** 2) & (ax < 90); paper[:36, -60:] = True
fa = np.clip((G((~cv2.dilate(paper.astype('uint8'), np.ones((5, 5), 'uint8')).astype(bool)).astype(float), 1.3) - .35) / .5, 0, 1); l2, _ = label(fa > .3); c = np.bincount(l2.ravel()); c[0] = 0; fa *= l2 == c.argmax()
wood = G(((b[..., 0] - b[..., 2] > 12)).astype(float), 3) > .5; pur = np.clip((b[..., 2] - b[..., 1] - 12) / 60, 0, 1) * ~wood; bm = (fa > .9) & ~wood
n1, n2 = noise((h, w), 1.1, 11), noise((h, w), 4, 12); sc = np.zeros((h, w), 'uint8')
for _ in range(900): x, y = rs.integers(0, w), rs.integers(0, 720); t, l = rs.normal(1.2, .6), rs.exponential(30); cv2.line(sc, (x, y), (int(x + np.cos(t) * l), int(y + np.sin(t) * l)), int(rs.integers(60, 255)), 1, cv2.LINE_AA)
sc = G(sc / 255., .5) * bm; bh = 12 * (G(bl, 1.1) - G(bl, 14)) - .6 * sc + .2 * n2 * bm + .5 * n1 * wood; bc = b * (1 + .15 * sc + .03 * n2 * bm + .10 * n1 * wood)[..., None]
edge = np.exp(-((np.hypot(ax - 200, ay - 72) - 196) / 2.2) ** 2) * (ax < 70)
save('axe', bc.clip(0, 255), fa, bh, inflate(fa, 9), np.clip(pur + edge * .9 + .5 * np.clip((G(bl, 5) - G(bl, 1)) * 14, 0, 1) * bm, 0, 1), (G(bm.astype(float), 1), G(wood.astype(float), 1)), 4, 0, 0)
json.dump(meta, open(out + '/parts.json', 'w')); print(json.dumps(meta))
