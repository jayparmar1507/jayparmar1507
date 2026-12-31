"""make_chandra_disc.py get FOLDER   fetches the near side of the Moon from the open archive of the USGS: heights (LOLA), brightness (Clementine) and photographs (LROC WAC). About 2 GB on disk.
make_chandra_disc.py bake FOLDER SIZE   turns them into FOLDER/disc.npy, the Moon as seen from the Earth on 31 December 2026: slope to the right, slope upwards, height in km, brightness. SIZE is 8192 for the real one.

Only every few rows of the big files are read, each by itself, so that a tenth of them has to come over the line.
"""
import sys, os, math, struct, ssl, time, queue, threading, http.client, urllib.request, urllib.parse
import numpy as np, cv2

HOST = 'asc-pds-services.s3.us-west-2.amazonaws.com'
FILES = {'dem': ('mosaic/Lunar_LRO_LOLA_Global_LDEM_118m_Mar2014.tif', 4), 'clem': ('mosaic/Lunar_Clementine_UVVIS_750nm_Global_Mosaic_118m_v2.1.tif', 2), 'wac': ('mosaic/Lunar_LRO_LROC-WAC_Mosaic_global_100m_June2013.tif', 4)}


def head(name):
    """width, height, start of the first row and bytes for one point of a plain TIFF"""
    b = urllib.request.urlopen(urllib.request.Request('https://%s/%s' % (HOST, name), headers={'Range': 'bytes=0-700000'}), timeout=60).read(); big = b[2] == 43
    o = struct.unpack('<Q', b[8:16])[0] if big else struct.unpack('<I', b[4:8])[0]; n, p = (struct.unpack('<Q', b[o:o + 8])[0], o + 8) if big else (struct.unpack('<H', b[o:o + 2])[0], o + 2); T = {}
    for _ in range(n): t, ty, k, v = struct.unpack('<HHQQ' if big else '<HHII', b[p:p + (20 if big else 12)]); T[t] = (ty, k, v); p += 20 if big else 12
    ty, k, v = T[273]; first = v if k == 1 else struct.unpack('<Q' if ty == 16 else '<I', b[v:v + (8 if ty == 16 else 4)])[0]; return T[256][2], T[257][2], first, (T[258][2] & 65535) // 8


def connect():
    px = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy'); ctx = ssl.create_default_context()
    if not px: return http.client.HTTPSConnection(HOST, timeout=30, context=ctx)
    u = urllib.parse.urlparse(px); c = http.client.HTTPSConnection(u.hostname, u.port, timeout=30, context=ctx); c.set_tunnel(HOST, 443); return c


def fetch(name, step, k=4, span=95, only=None):
    """every step-th row from 95 west to 95 east, k columns averaged"""
    w, h, first, by = head(name); ppd = w / 360; c0 = int((180 - span) * ppd) // k * k; n = int(2 * span * ppd) // k * k; rows = np.arange(step // 2, h, step)
    if only is not None: rows = rows[only]
    A = np.zeros((len(rows), n // k), np.float32); q = queue.Queue(); [q.put(i) for i in range(len(rows))]; lost = []
    def work():
        c = None
        while True:
            try: i = q.get_nowait()
            except queue.Empty: return
            for z in range(6):
                try:
                    c = c or connect(); a = first + (int(rows[i]) * w + c0) * by; c.request('GET', '/' + name, headers={'Range': 'bytes=%d-%d' % (a, a + n * by - 1)}); r = c.getresponse(); b = r.read()
                    if r.status != 206 or len(b) != n * by: raise OSError(r.status)
                    A[i] = np.frombuffer(b, '<i2' if by == 2 else 'u1').astype(np.float32).reshape(-1, k).mean(1); break
                except Exception: c = None; time.sleep(.5 * (z + 1))
            else: lost.append(i)
    T = [threading.Thread(target=work) for _ in range(40)]; [t.start() for t in T]; [t.join() for t in T]
    if lost: raise SystemExit('%s: %d rows could not be read' % (name, len(lost)))
    return A


def low(a, s): z = 8; q = cv2.resize(a, (a.shape[1] // z, a.shape[0] // z), interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(q, (0, 0), s / z), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)


def bake(to, N):
    ppd, r0, la0, lo0 = 64., 1737.4, math.radians(5.806), math.radians(7.303); radius = N * .4883      # points for a degree, km, and the place in the middle of the disc
    dem = np.load(to + '/dem.npy').astype(np.float32) * .0005; clem = np.load(to + '/clem.npy').astype(np.float32); wac = np.load(to + '/wac.npy').astype(np.float32); size = (dem.shape[1], dem.shape[0]); wac = cv2.resize(wac, size, interpolation=cv2.INTER_AREA)
    c = cv2.medianBlur(clem.astype(np.uint8), 3).astype(np.float32); bad = c < 8; m = low((~bad).astype(np.float32), 24); c = np.where(bad, low(np.where(bad, 0, c), 24) / np.maximum(m, .05), c)      # gaps in the older photographs
    fine = np.clip(wac / np.maximum(low(wac, 40), 6), .45, 1.9); al = low(c, 3) * .5 + c * .5; al = al / np.percentile(al, 98) * fine ** .55      # fine structure of the sharper ones, without their own light and shade over large areas
    k = math.radians(1 / ppd) * r0; lat = np.radians(90 - (np.arange(dem.shape[0]) + .5) / ppd).astype(np.float32); north = np.clip(-(np.roll(dem, -1, 0) - np.roll(dem, 1, 0)) / (2 * k), -1.5, 1.5); east = np.clip((np.roll(dem, -1, 1) - np.roll(dem, 1, 1)) / (2 * k * np.maximum(np.cos(lat), .03)[:, None]), -1.5, 1.5)
    q = ((np.arange(N) + .5) - N / 2) / radius; ex = np.array([math.cos(lo0), 0, -math.sin(lo0)]); ez = np.array([math.cos(la0) * math.sin(lo0), math.sin(la0), math.cos(la0) * math.cos(lo0)]); ey = np.cross(ez, ex); O = np.zeros((N, N, 4), np.float16)
    for a in range(0, N, 1024):
        y = q[a:a + 1024][:, None].astype(np.float32); x = q[None, :].astype(np.float32); r2 = x * x + y * y; ok = r2 < 1.02; f = np.where(r2 > .99995, np.sqrt(np.minimum(r2, .99995)) / np.sqrt(np.maximum(r2, 1e-9)), 1); X, Y = x * f, y * f; Z = np.sqrt(np.maximum(1 - X * X - Y * Y, 0))
        P = [X * ex[i] + Y * ey[i] + Z * ez[i] for i in range(3)]; la = np.arcsin(np.clip(P[1], -1, 1)); lo = np.arctan2(P[0], P[2]); u = ((np.degrees(lo) + 95) * ppd - .5).astype(np.float32); v = ((90 - np.degrees(la)) * ppd - .5).astype(np.float32); S = lambda t: cv2.remap(t, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        E = np.stack([np.cos(lo), np.zeros_like(lo), -np.sin(lo)], -1); U = np.stack([-np.sin(la) * np.sin(lo), np.cos(la), -np.sin(la) * np.cos(lo)], -1); d = -(E * S(east)[..., None] + U * S(north)[..., None])      # what the ground adds to the round ball, as the eye sees it
        O[a:a + 1024, :, 0] = (d @ ex) * ok; O[a:a + 1024, :, 1] = (d @ ey) * ok; O[a:a + 1024, :, 2] = np.where(ok, S(dem), -3.); O[a:a + 1024, :, 3] = np.clip(S(al), .02, 3) * ok
    np.save(to + '/disc.npy', O)


if __name__ == '__main__':
    what, to = sys.argv[1:3]
    if what == 'bake': bake(to, int(sys.argv[3]))
    else:
        for n, (f, step) in FILES.items():
            a = fetch(f, step); a = (a[0::2] + a[1::2]) / 2 if n == 'clem' else a; np.save('%s/%s.npy' % (to, n), a); print(n, a.shape, flush=True)
