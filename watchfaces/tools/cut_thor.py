"""Cut the Thor photo into layers with surface normals.  usage: tools/cut_thor.py <photo> <art dir>
Every layer is the same 930 x 1320 canvas: photo area x 150-460, y 0-440, three times as large."""
import sys, cv2, numpy as np
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as D, label
K, X0, Y0, W, H = 3, 150, 0, 310, 440
src = cv2.imread(sys.argv[1])[:, :, ::-1]; out = sys.argv[2]
im = cv2.resize(cv2.bilateralFilter(src, 5, 10, 3)[Y0:Y0+H, X0:X0+W], None, fx=K, fy=K, interpolation=cv2.INTER_LANCZOS4).astype(float)
blur = np.dstack([G(im[..., c], 1.2) for c in range(3)]); im = np.clip(im + .7 * (im - blur), 0, 255)
# outline: everything that is not the white paper connected to the border
pale = (im.min(2) > 234) & (im.max(2) - im.min(2) < 14); lab, n = label(pale); keep = np.zeros(n + 1, bool)
for e in (lab[0], lab[:, 0], lab[:, -1]): keep[np.unique(e)] = True
keep[0] = False; big = np.bincount(lab.ravel()) > 1500; paper = keep[lab] | (big[lab] & pale)
fig = np.clip((G(cv2.erode((~paper).astype('uint8'), np.ones((5, 5), 'uint8')).astype(float), 1.5) - .5) / .35, 0, 1)
def poly(pts, soft=1.3, frame=0):                       # points as seen in the two enlargements: 0 = top (x4), 1 = bottom (x3)
    p = [((x / 4, y / 4) if frame == 0 else (x / 3, 300 + y / 3)) if len(q) == 2 else (x / 3, 300 + y / 3) for q in pts for x, y in [q[:2]]]
    m = np.zeros(im.shape[:2], 'uint8'); cv2.fillPoly(m, [np.int32(np.round(np.array(p) * K * 16))], 255, cv2.LINE_AA, 4); return G(m / 255., soft)
hand = poly([(212,80),(296,74),(338,118),(344,152),(318,152),(298,166),(307,214),(283,224),(238,202),(212,160),(203,112)], frame=1)
ham = poly([(40,30),(118,32),(212,82),(300,145),(380,160),(383,118),(415,102),(600,176),(606,212),(548,356),(520,374),(452,372),(316,304),(298,255),(306,222),(296,196),(205,164),(100,125),(44,92)], frame=1)
arm = poly([(372,530),(450,486),(522,492),(566,540),(582,612),(562,692),(520,766),(492,850),(446,932),(418,985),(424,1045),(418,1130),(408,1250),(404,1330),(260,1330),(262,1285),(222,1120),(208,1000),(240,955),(252,910),(290,750),(318,680),(340,590)])
arm = np.maximum(arm, poly([(195,0),(305,0),(303,82),(205,92),(190,40)], frame=1) * (np.arange(H*K)[:, None] > 318*K))
head = poly([(590,0),(880,0),(880,420),(820,418),(770,400),(715,352),(690,322),(660,292),(628,304),(590,250)])
red = ((im[..., 0] > 1.7 * im[..., 1] + 14) & (im[..., 0] > 1.55 * im[..., 2])).astype(float)
skin = (im[..., 1] > 95); red = G(cv2.morphologyEx((red * ~skin).astype('uint8'), cv2.MORPH_OPEN, np.ones((5, 5), 'uint8')).astype(float), 1.2)
yy, xx = np.mgrid[0:H*K, 0:W*K]
red[:, :][(yy < 100*K)] *= (xx[yy < 100*K] > 0)
A = dict(head=fig * head, hand=fig * hand, hammer=np.where(red > .5, 0, fig) * ham, arm=np.where(red > .5, 0, fig) * arm)
gone = np.clip(np.maximum.reduce([head, ham, arm, hand]), 0, 1)
body = np.clip(fig - red, 0, 1)
def bleed(rgb, a, t=.97):                               # push clean colour outwards so no white paper shows at edges
    i = D(a < t, return_distances=False, return_indices=True); f = rgb[i[0], i[1]]; return np.where((a < t)[..., None], f, rgb)
# the body behind the arm and hammer: dark side of the chest, hips and legs
solid = poly([(700,350),(590,345),(575,430),(520,470),(535,560),(528,700),(520,880),(535,960),(520,1120),(500,1180),(470,1330),(440,1420),(420,1770),(1000,1770),(1000,1100),(960,940),(1000,600),(980,500),(880,440),(820,420),(770,400)])
hole = (gone > .02); good = (body > .97) & ~cv2.dilate(hole.astype('uint8'), np.ones((9, 9), 'uint8')).astype(bool)
i = D(~good, return_distances=False, return_indices=True); fill = im[i[0], i[1]]; fill = np.dstack([G(fill[..., c], 7) for c in range(3)]) * .8
neck = (head > .02) & (yy < 105*K)
B = np.where(hole[..., None], fill, im); a_body = np.where(hole, np.maximum(solid * (1 - 0), body * (1 - gone)), body); a_body[neck & (yy < 78*K)] = 0
for k in ('body_', *A):                                 # one piece each: drops specks and slivers of the cape's edge
    a = a_body if k == 'body_' else A[k]; l2, _ = label(a > .35); c = np.bincount(l2.ravel()); c[0] = 0; a *= cv2.dilate((l2 == c.argmax()).astype('uint8'), np.ones((3, 3), 'uint8'))
rgb = dict(body=bleed(B, np.where(hole, 1, body)), **{k: bleed(im, A[k]) for k in A}); A['body'] = np.clip(a_body, 0, 1)
# hammer: grey metal only, without the dark trousers round it; the handle goes on inside the fist (its wrap repeated along its axis)
h = rgb['hammer']; g = h.mean(2); ham_a = np.where((hand > .02) | (red > .3), ham, A['hammer']); out_ = D(ham_a > .5)
ham_a[(G(g, 1.5) < 88) & (out_ < 20) & (hand < .02) & (xx > 300)] = 0
fx, fy = xx / K + 0., (yy / K - 300.); X3, Y3 = xx / K * 3, (yy / K - 300) * 3; k = np.ceil(np.clip(X3 - 196, 0, None) / 34)
inside = (X3 > 196) & (X3 < 306) & (hand > .02) | ((X3 > 190) & (X3 < 300) & (im.max(2) - im.min(2) > 26))
sx, sy = np.clip(((X3 - k * 34) / 3 * K).astype(int), 0, W*K-1), np.clip(((Y3 - k * 16) / 3 + 300) * K, 0, H*K-1).astype(int)
g = np.where(inside, g[sy, sx], g); ham_a = np.where(inside, ham_a[sy, sx] * (ham > .2), ham_a)
m = cv2.morphologyEx((ham_a > .5).astype('uint8'), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (9, 9))); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(2, (27, 27)))
l2, _ = label(m); c = np.bincount(l2.ravel()); c[0] = 0; m = (l2 == c.argmax()).astype('uint8'); a = np.clip((G(cv2.erode(m, np.ones((3, 3), 'uint8')).astype(float), 1.8) - .3) / .5, 0, 1)
A['hammer'] = a; rgb['hammer'] = bleed(np.dstack([g * .985, g, g * 1.02]), a)
# no thin slivers of the cape's edge on the body
m = cv2.morphologyEx((A['body'] > .5).astype('uint8'), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (17, 17))); A['body'] *= np.clip(G(cv2.dilate(m, np.ones((5, 5), 'uint8')).astype(float), 1.2) * 1.2, 0, 1)
for n in rgb:
    a = A[n]; L = rgb[n].mean(2) / 255; d = D(a > .5); R = dict(head=95, body=130, arm=60, hand=36, hammer=46)[n]
    z = np.sqrt(np.clip(1 - (1 - np.minimum(d / R, 1)) ** 2, 0, 1)) * R * .8; z = G(z, 5) + 9 * (G(L, 1.2) - G(L, 14)) * (1.6 if n == 'hammer' else 1)
    gy, gx = np.gradient(z); nr = np.dstack([-gx, gy, np.ones_like(z)]); nr /= np.linalg.norm(nr, axis=2, keepdims=True)
    cv2.imwrite(f'{out}/{n}.webp', np.dstack([rgb[n], a * 255]).clip(0, 255).round().astype('uint8')[:, :, [2, 1, 0, 3]], [cv2.IMWRITE_WEBP_QUALITY, 94])
    cv2.imwrite(f'{out}/{n}_n.webp', ((nr * .5 + .5) * 255).round().astype('uint8')[:, :, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 90])
