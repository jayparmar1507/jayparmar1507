"""The outer circle, the galaxy, the comet and the Sun, as the first Akash Ganga watch had them: drawn by the recipe in akash-ganga-watchface/tools/make_assets.py, only finer.

Run from the galaxy render folder that the recipe needs (gsky.py, gmap.npy, ../sky2):
  python make_frame.py path/to/akash-ganga-watchface/tools/make_assets.py [frame] [galaxy] [lights]"""
import sys, os, tempfile, numpy as np, cv2
from PIL import Image
RECIPE = os.path.abspath(sys.argv[1]); WANT = sys.argv[2:] or ['frame', 'galaxy', 'lights']; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'dial')
SIZE = dict(galaxy=880, stars_0=880, stars_1=880, stars_2=880, frame=900, frame_lit=900, frame_aod=450, wedge=225, comet_0=736, comet_1=736, corona_0=384, corona_1=384, sun=112)
TRAIL = (-72, 60, 212, 248)     # the part of the comet's picture that is not empty: the same numbers stand in Dial.java
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def exact(X, Y, marks):
    """how deep every point lies in the metal and in the glow of the hour marks, from their shape and not from pixels, so that no step shows"""
    inside = lambda x, y, w0, w1, r0, r1: np.minimum(np.minimum(y - r0, r1 - y), w0 + (w1 - w0) * (y - r0) / (r1 - r0) - np.abs(x)); M = np.zeros_like(X); L = np.zeros_like(X)
    for t, x0, e, c in marks:
        x = X * np.cos(t) - Y * np.sin(t) - x0; y = X * np.sin(t) + Y * np.cos(t); i = inside(x, y, .95 + e, 1.6 + e, 182.5 - c, 206)
        M = np.maximum(M, np.minimum(inside(x, y, 2.15 + e, 2.9 + e, 180 - c, 208.5), -i)); L = np.maximum(L, i)
    return [np.maximum(M, 0).astype(np.float32), np.maximum(L, 0).astype(np.float32)]

def recipe():
    s = open(RECIPE).read()
    def sub(a, b):
        nonlocal s; assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
    # everything is kept larger than the recipe keeps it, and made smaller only once, in save()
    for a, b in (('q=6; n=N*q; X,Y=grid(n,q); r=np.hypot(X,Y); a=np.degrees', 'q=8; n=N*q; X,Y=grid(n,q); r=np.hypot(X,Y); a=np.degrees'), ('down(a_,q)', 'down(a_,2)'), ('light(down(c,q))', 'light(down(c,2))'), ('light(down(y.astype(np.float32),q))', 'light(down(y.astype(np.float32),2))'),
                 ("a=down(a,2); a[a.max(-1)<1.2/255]=0; save('galaxy'", "a[a.max(-1)<1.2/255]=0; save('galaxy'"), ("save(f'stars_{j}',light(down(f,2)),2)", "save(f'stars_{j}',light(f),2)"), ('[...,None],2)),2)\n    m=64', '[...,None],1)),2)\n    m=64'), ('np.float32),3)),2)\n    n=28*16', 'np.float32),1)),2)\n    n=28*16'), ('np.float32),8),2)\n    w,hh', 'np.float32),2),2)\n    w,hh')): sub(a, b)
    sub('    # raise the wrist', '    return\n    # raise the wrist'); sub('    m=np.zeros((n,n),np.float32); lm=np.zeros_like(m)\n    for h in range(12):', '    orb=orb*0\n    m=np.zeros((n,n),np.float32); lm=np.zeros_like(m)\n    for h in range(12):')      # the app draws the orbits itself
    sub('d=cv2.distanceTransform((mask>.5).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)/px;', 'd=EDGE[0] if EDGE else cv2.distanceTransform((mask>.5).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)/px;')
    sub('put(m,x0,2.15+e*.5,2.9+e*.5,180-(6 if h%3==0 else 2),208.5);', 'put(m,x0,2.15+e*.5,2.9+e*.5,180-(6 if h%3==0 else 2),208.5); MARKS.append((t,x0,e*.5,6 if h%3==0 else 2));'); sub('    met=np.clip(m-lm,0,1);', '    EDGE[:]=exact(X,Y,MARKS); met=np.clip(m-lm,0,1);')
    sub('cv2.distanceTransform((lm>.5).astype(np.uint8),cv2.DIST_L2,5)/q))[...,None]\n    def comp', 'EDGE[1]))[...,None]\n    def comp'); return s

def save(name, a, *_, **__):
    """a: colours already weighed by cover, display space"""
    if name not in SIZE: return
    n = SIZE[name]; a = np.clip(a, 0, 1).astype(np.float32); k = a.shape[0] / n; a = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
    if name.startswith('comet'): u = n / 368; x, y, w, h = TRAIL; x0, y0 = round((184 + x - w / 2) * u), round((184 - y - h / 2) * u); b = a[y0:y0 + round(h * u), x0:x0 + round(w * u)].copy(); a[y0:y0 + round(h * u), x0:x0 + round(w * u)] = 0; assert a.max() < 2 / 255, 'the comet is cut off'; a = b
    if a.shape[-1] == 4: a[..., :3] = np.minimum(a[..., :3] / np.maximum(a[..., 3:], 1e-4), 1)
    im = Image.fromarray((a * 255 + .5).astype(np.uint8)); im.save(f'{OUT}/{name}.jpg', quality=95, subsampling=0) if name == 'galaxy' else im.save(f'{OUT}/{name}.png', optimize=True); print(name, im.size, 'made %.3g times smaller' % k, flush=True)
    if name == 'galaxy': quiet(im)

def quiet(im, m=440):
    """the galaxy of the always-on display: its brightest clouds only, dim, the rest true black"""
    a = np.asarray(im.resize((m, m), Image.LANCZOS)).astype(np.float32) / 255; y, x = np.mgrid[0:m, 0:m] + .5; r = np.hypot(x - m / 2, y - m / 2) / 225; w = ss(.50, .74, cv2.GaussianBlur(a @ np.float32([.3, .6, .1]), (0, 0), 1.6)) * (1 - ss(.48, .74, r))
    c = (a ** 2.2 * .055) ** (1 / 2.2) * (w ** .6)[..., None]; c = c * ss(.03, .07, c.max(-1))[..., None]; Image.fromarray(np.dstack([np.clip(c * 255 + .5, 0, 255), np.full((m, m), 255.)]).astype(np.uint8)).save(OUT + '/galaxy_aod.png', optimize=True)

if __name__ == '__main__':
    code = recipe()
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(t + '/tools'); sys.argv = [RECIPE, t, 'nothing']; g = dict(__name__='recipe', __file__=RECIPE, EDGE=[], MARKS=[], exact=exact); exec(code, g); g['save'] = save
        for part in WANT: g[part]()
