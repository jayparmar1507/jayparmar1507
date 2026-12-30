#!/usr/bin/env python3
"""Draw a built face from its own watchface.xml and resources (a stand-in for the watch, not the real renderer).
Used as a module, or by build.py to make the picker preview and icon:  simulate.py <face> <recordings> <res dir>"""
import re, sys, math, glob, xml.etree.ElementTree as ET
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence

DATA = dict(SECOND=32, MINUTE=8, HOUR_1_12=10, HOUR_0_23=10, BATTERY_PERCENT=82, STEP_COUNT=6240, STEP_PERCENT=62, HEART_RATE=72.0,
            DAY=30, MONTH_S='Dec', DAY_OF_WEEK_F='Wednesday', DAY_OF_WEEK_S='Wed', IS_24_HOUR_MODE=False)

class Face:
    def __init__(s, res):
        s.res = res; s.root = ET.parse(res + '/raw/watchface.xml').getroot()
        s.fonts = {f.get('name'): {c.get('name'): c for c in f} for f in s.root.find('BitmapFonts')}
    @lru_cache(256)
    def img(s, n): return Image.open(glob.glob(f'{s.res}/drawable-nodpi/{n}.*')[0]).convert('RGBA')
    @lru_cache(16)
    def clip(s, n): return [f.convert('RGBA') for f in ImageSequence.Iterator(Image.open(f'{s.res}/drawable-nodpi/{n}.webp'))]
    def ev(s, e):
        depth = 0                                                              # a ? b : c, with nesting
        for i, c in enumerate(e):
            depth += (c == '(') - (c == ')')
            if c == '?' and not depth:
                for j in range(i, len(e)):
                    depth += (e[j] == '(') - (e[j] == ')')
                    if e[j] == ':' and not depth: return s.ev(e[i+1:j]) if s.ev(e[:i]) else s.ev(e[j+1:])
        e = e.strip()
        if e[0] == '(' and '?' in e: assert e[-1] == ')'; return s.ev(e[1:-1])
        def src(k):
            if k[1] not in s.d: raise KeyError('unknown source ' + k[1])
            return repr(s.d[k[1]])
        return eval(re.sub(r'\[(\w+)\]', src, e).replace('||', ' or ').strip(), {'floor': math.floor, 'round': lambda v: int(math.floor(v + .5))})
    def attrs(s, el, ambient):
        a = dict(el.attrib)
        for t in el.findall('Transform'):
            v = s.ev(t.get('value')); an = t.find('Animation')
            if an is not None and s.frac < float(an.get('duration')):          # ease from last second's value
                now = s.d; s.d = {**now, 'SECOND': (now['SECOND'] - 1) % 60}; old = s.ev(t.get('value')); s.d = now
                k = s.frac / float(an.get('duration')); k = {'EASE_OUT': 1 - (1 - k) ** 2, 'EASE_IN_OUT': k * k * (3 - 2 * k)}.get(an.get('interpolation'), k); v = old + (v - old) * k
            a[t.get('target')] = v
        for v in el.findall('Variant'):
            if ambient: a[v.get('target')] = s.ev(v.get('value'))
        return a
    def render(s, playing={}, ambient=False, frac=1, **data):
        """playing: {part name: (clip resource, frame number)}"""
        s.frac = frac; s.d = {**DATA, **data}; s.cv = Image.new('RGBA', (450, 450), '#000'); s.play = playing; s.amb = ambient; s.walk(s.root.find('Scene'))
        m = Image.new('L', (1800, 1800)); ImageDraw.Draw(m).ellipse((0, 0, 1799, 1799), fill=255); o = Image.new('RGB', (450, 450)); o.paste(s.cv.convert('RGB'), (0, 0), m.resize((450, 450), 1)); return o
    def put(s, im, x, y):
        l = Image.new('RGBA', (450, 450)); l.paste(im, (int(x), int(y))); s.cv = Image.alpha_composite(s.cv, l)
    def walk(s, el):
        for c in el:
            a = s.attrs(c, s.amb)
            if float(a.get('alpha', 255)) == 0: continue
            x, y = float(a.get('x', 0)), float(a.get('y', 0))
            if c.tag == 'Group': s.walk(c)
            elif c.tag == 'PartImage':
                im = s.img(c.find('Image').get('resource')); assert im.size == (int(a['width']), int(a['height'])); l = Image.new('RGBA', (450, 450)); l.paste(im, (round(x), round(y)))
                if float(a.get('angle', 0)): l = l.rotate(-float(a['angle']), 3, center=(x + float(a['pivotX']) * im.width, y + float(a['pivotY']) * im.height))
                if float(a.get('alpha', 255)) < 255: l.putalpha(l.getchannel('A').point(lambda v, k=float(a['alpha']) / 255: int(v * k)))
                s.cv = Image.alpha_composite(s.cv, l)
            elif c.tag == 'PartAnimatedImage':
                if a['name'] in s.play: n, i = s.play[a['name']]; assert any(k.get('resource') == n for k in c.iter('AnimatedImage')); s.put(s.clip(n)[i].resize((int(a['width']), int(a['height'])), 1), x, y)
            elif c.tag == 'PartDraw': s.arc(c.find('Arc'))
            elif c.tag == 'PartText': s.text(c, x, y, float(a['width']), float(a['height']))
            elif c.tag == 'Condition':
                ex = {e.get('name'): e.text for e in c.find('Expressions')}
                hit = next((k for k in c.findall('Compare') if s.ev(ex[k.get('expression')])), c.find('Default')); s.walk(hit)
            elif c.tag == 'DigitalClock':
                f = s.fonts[c.find('.//BitmapFont').get('family')]; h = s.d['HOUR_0_23'] if s.d['IS_24_HOUR_MODE'] else s.d['HOUR_1_12']
                ch = [f[k] for k in f'{h}:{s.d["MINUTE"]:02d}']; X = 225 - sum(int(k.get('width')) for k in ch) / 2
                for k in ch: s.put(s.img(k.get('resource')), round(X), y); X += int(k.get('width'))
    def arc(s, el):
        a = s.attrs(el, 0); st = el.find('Stroke'); r = float(a['width']) / 2; t = float(st.get('thickness')); b, e = float(a['startAngle']), float(a['endAngle'])
        if e <= b: return
        l = Image.new('RGBA', (1800, 1800)); d = ImageDraw.Draw(l); on, gap = map(float, (st.get('dashIntervals') or '0 0').split()); deg = 180 / math.pi / r
        segs = [(b + i * (on + gap) * deg, min(e, b + (i * (on + gap) + on) * deg)) for i in range(int((e - b) / ((on + gap) * deg)) + 1)] if on else [(b, e)]
        for p, z in segs:
            if z <= p: continue
            n = max(2, int(z - p) + 2); A = [math.radians(p + (z - p) * i / (n - 1)) for i in range(n)]
            pts = [(900 + 4 * q * math.sin(w), 900 - 4 * q * math.cos(w)) for q, W in ((r + t / 2, A), (r - t / 2, A[::-1])) for w in W]; d.polygon(pts, fill=st.get('color'))
        s.cv = Image.alpha_composite(s.cv, l.resize((450, 450), Image.LANCZOS))
    def text(s, el, x, y, w, h):
        f = el.find('.//Font'); T = f.find('Template'); body = f.text if T is None else T.text % tuple(s.ev(p.get('expression')) for p in T)
        F = ImageFont.truetype(f'{s.res}/font/{f.get("family")}.ttf', float(f.get('size'))); asc, desc = F.getmetrics(); d = ImageDraw.Draw(s.cv); W = d.textlength(body, F)
        assert W <= w, f'"{body}" is too wide'; d.text((x + (w - W) / 2, y + (h - asc - desc) / 2), body, f.get('color'), F)

if __name__ == '__main__':
    face, rec, res = sys.argv[1:]; p = Face(res).render(); p.save(res + '/drawable-nodpi/preview.png')
    a = p.convert('RGBA'); m = Image.new('L', (900, 900)); ImageDraw.Draw(m).ellipse((0, 0, 899, 899), fill=255); a.putalpha(m.resize((450, 450), 1)); a.resize((192, 192), 1).save(res + '/drawable-nodpi/icon.png')
