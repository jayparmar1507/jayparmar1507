#!/usr/bin/env python3
"""Turn a face's recordings into a signed Watch Face Format APK.  usage: tools/build.py <face> <recordings dir>
Nothing plays as a clip by itself: the characters are still cut-outs that the watch slides and tilts. Clips are small and only run on a tap."""
import json, math, os, shutil, subprocess as sp, sys, glob
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import quoteattr as q
import numpy as np
from PIL import Image
from fontTools.ttLib import TTFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
face, rec = sys.argv[1], os.path.join(os.path.abspath(sys.argv[2]), sys.argv[1])
cfg = json.load(open(f'{ROOT}/faces/{face}/face.json'))
work = os.path.join(os.path.dirname(rec), 'build_' + face); res = work + '/res'
shutil.rmtree(work, ignore_errors=True)
for d in ('drawable-nodpi', 'raw', 'xml', 'values', 'font'): os.makedirs(f'{res}/{d}')
draw = lambda n: f'{res}/drawable-nodpi/{n}'
ENV = {k: v for k, v in os.environ.items() if not k.startswith(('JAVA_TOOL', '_JAVA'))}
C, WHITE = 225, 239 / 255          # WHITE: what pure white becomes after the scene's tone curve

def small(p, box=None):
    im = Image.open(p).convert('RGB').resize((450, 450), Image.LANCZOS)
    return im.crop(box) if box else im

def cutout(black, white, glow=None, box=None):
    """Same picture over black and over white gives exact transparency."""
    k, w = (np.asarray(small(p, box), float) / 255 for p in (black, white))
    a = np.clip(1 - (w - k).max(2) / WHITE, 0, 1); a[a < .03] = 0; rgb = k
    if glow:
        g = np.asarray(small(glow, box), float) / 255; g[g < .02] = 0
        rgb = 1 - (1 - rgb) * (1 - g); a = np.maximum(a, rgb.max(2))
    out = np.dstack([np.where(a[..., None] > 0, rgb / np.maximum(a, 1e-3)[..., None], 0).clip(0, 1), a])
    return Image.fromarray((out * 255).round().astype('uint8'), 'RGBA')

def trim(im):
    x0, y0, x1, y1 = im.getchannel('A').point(lambda v: 255 if v > 5 else 0).getbbox(); return im.crop((x0, y0, x1, y1)), x0, y0

# ---- pictures: every one is cut to its own size, so the watch holds and draws as little as possible
SPR = {}
def sprite(n):
    if n not in SPR:
        k, w = (f'{rec}/sprites/{n}_{c}.png' for c in 'kw'); im = cutout(k, w, k if n[:2] in ('fx', 'w_') else None)
        if n[:2] == 'fx':       # effects may slide or be shifted: no hard edge at the rim of the screen
            a = np.asarray(im).copy(); a[..., 3] = a[..., 3] * np.clip((449 - np.arange(450)) / 45, 0, 1); im = Image.fromarray(a)
        im, x, y = trim(im); im.save(draw(n + '.webp'), quality=90, method=6); SPR[n] = (x, y, *im.size)
    return SPR[n]
im, AX, AY = trim(Image.merge('RGBA', (*(o := small(f'{rec}/stills/aodfig.png')).split(), o.convert('L').point(lambda v: 255 if v > 8 else 0)))); im.save(draw('aod.png')); AW, AH = im.size
TOP, H, DW, CW = 294, 90, 80, 32
for c in '0123456789c':
    w = CW if c == 'c' else DW; box = (C - w // 2, TOP, C + w // 2, TOP + H)
    cutout(f'{rec}/stills/g{c}.png', f'{rec}/stills/w{c}.png', box=box).save(draw(f'digit_{c}.png'))
    o = np.asarray(small(f'{rec}/stills/a{c}.png', box), float).max(2) / 216
    Image.fromarray(np.dstack([np.full((H, w), v, 'uint8') for v in (216, 210, 204)] + [(o.clip(0, 1) * 255).astype('uint8')]), 'RGBA').save(draw(f'line_{c}.png'))
for src, dst in (('saira-semi-condensed-latin-700-normal', 'saira_bold'), ('saira-semi-condensed-latin-500-normal', 'saira_medium')):
    f = TTFont(f'{ROOT}/engine/{src}.woff2'); f.flavor = None; f.save(f'{res}/font/{dst}.ttf')
bold = TTFont(f'{res}/font/saira_bold.ttf'); EM = bold['head'].unitsPerEm; ASC, DESC = bold['hhea'].ascent / EM, -bold['hhea'].descent / EM

# static small print: icons, labels, unlit ticks, bar tracks
ICON = dict(bolt='M2-11L-7 2H-1L-3 11L7-3H1Z', heart='M0 9C-14-1-9-10-4-9C-1-9 0-6 0-5C0-6 1-9 4-9C9-10 14-1 0 9Z',
            step='M-5-10C-1-10 0-6-1-2L-7-1C-9-6-8-10-5-10ZM-7 2L-2 1C-1 5-6 6-7 2ZM5-6C9-6 9-2 8 3L2 2C1-2 2-6 5-6ZM2 5L7 6C6 10 1 9 2 5Z')
S = cfg['seconds']; major = S.get('major')
pt = lambda deg, r: '%.3f %.3f' % (r * math.sin(math.radians(deg)), -r * math.cos(math.radians(deg)))
size = lambda i: (S['width'] * 1.25, S['height'] * 1.35) if major and i % major == 0 else (S['width'], S['height'])
svg = [f'<path transform="translate({x} {y}) scale({s})" fill="{c}" d="{ICON[n]}"/>' for n, x, y, c, s in cfg['icons']]
svg += [f'<text x="{x}" y="{y}" font-size="{s}" fill="{c}" text-anchor="middle">{t}</text>' for t, x, y, s, c in cfg['labels']]
holes = [f'<rect x="{-w/2}" y="{-S["radius"]-h/2}" width="{w}" height="{h}" transform="rotate({S["first"]+i*S["step"]})"/>' for i in range(60) for w, h in [size(i)]]
page = lambda body: f'''<style>@font-face{{font-family:S;src:url(file://{ROOT}/engine/saira-semi-condensed-latin-500-normal.woff2)}}body{{margin:0}}text{{font-family:S}}</style><svg width="450" height="450" viewBox="-225 -225 450 450">{"".join(body)}</svg>'''
for n, body in (('print', svg), ('holes', holes)): open(f'{work}/{n}.html', 'w').write(page(body))
sp.run(['node', '-e', '''const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:450,height:450}});for(const f of['print','holes']){await p.goto('file://'+process.argv[1]+'/'+f+'.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:process.argv[1]+'/'+f+'.png',omitBackground:true})}await b.close()})()''', work], check=True)
prints = []
for k, (n, x, y, *_) in enumerate([(i[0], i[1], i[2]) for i in cfg['icons']] + [(l[0], l[1], l[2] - 5) for l in cfg['labels']]):
    bx, by = C + x - 40, C + y - 15; im, dx, dy = trim(Image.open(work + '/print.png').crop((bx, by, bx + 80, by + 30))); im.save(draw(f'print_{k}.png')); prints.append((k, bx + dx, by + dy, *im.size))
# The seconds are slits in the background: a plain arc moves behind them, which is far cheaper than drawing 60 ticks.
slit = 1 - np.asarray(Image.open(work + '/holes.png').getchannel('A'), float) / 255
def slitted(im, box=(0, 0, 450, 450)): return Image.fromarray(np.dstack([np.asarray(im), (slit[box[1]:box[3], box[0]:box[2]] * 255).astype('uint8')]), 'RGBA')
slitted(small(f'{rec}/sprites/bg_k.png')).save(draw('back.webp'), quality=88, method=6)
box, K = tuple(cfg['tapArea']), cfg['tapScale']; TW, TH = box[2] - box[0], box[3] - box[1]
soft = [np.clip((np.minimum(np.arange(n) + 1 if b else n, n - np.arange(n) if b + n < 450 else n)) / 14, 0, 1) for b, n in ((box[0], TW), (box[1], TH))]      # clips melt into the picture at their edges
def clip(n_idx):
    n, idx = n_idx
    def one(i): im = slitted(small(f'{rec}/{n}/{i:04d}_f.jpg', box), box); a = np.asarray(im).copy(); a[..., 3] = a[..., 3] * soft[0] * soft[1][:, None]; return Image.fromarray(a)
    fr = [one(i).resize((round(TW * K), round(TH * K)), Image.LANCZOS) for i in idx]
    fr[0].save(draw(f'clip_{n}.webp'), 'WEBP', save_all=True, append_images=fr[1:], duration=95, loop=1, quality=82, method=6)
with ThreadPoolExecutor(3) as ex: list(ex.map(clip, cfg['taps'].items()))

# ---- watchface.xml
FULL = 'x="0" y="0" width="450" height="450"'
LOOP, SEC = cfg['loop'], '[SECOND]'
# a moment: second of the loop, "minute" (second 0), or "m1" "m2" ... for the seconds after it
when = lambda ph: f'({SEC} == {0 if ph == "minute" else ph[1:]})' if ph[0] == 'm' else f'(({SEC} % {LOOP}) == {ph})'
calm = lambda e, still: f'[BATTERY_PERCENT] > 15 ? ({e}) : {still}'            # nothing moves on a nearly empty battery
def move(target, e, still, dur=.3, how='EASE_OUT'):
    return f'<Transform target="{target}" value={q(calm(e, still))}>' + (f'<Animation duration="{dur}" fps="15" interpolation="{how}"/>' if dur else '') + '</Transform>'
def pick(cases, other):
    e = str(other)
    for c, v in cases: e = f'{c} ? {v} : ({e})'
    return e
def part(n, extra, alpha=255, piv=None):
    x, y, w, h = sprite(n); pv = f' pivotX="{(piv[0]-x)/w:.4f}" pivotY="{(piv[1]-y)/h:.4f}"' if piv else ''
    return f'<PartImage name="{n}" x="{x}" y="{y}" width="{w}" height="{h}"{pv} alpha="{alpha}">{extra}<Image resource="{n}"/></PartImage>'
def actor(a):
    out, rest = [], a['rest']; x, y, *_ = sprite(rest); ph = [*a['poses'], *a.get('hide', [])]; mv = a['moves']
    sway = move('angle', f'(({SEC} % 4) < 2) ? {-a["sway"]} : {a["sway"]}', 0, .6, 'EASE_IN_OUT') if a.get('sway') else ''
    ex = ''.join(move(t, pick([(when(k), o + v[i]) for k, v in mv.items() if v[i]], o), o) for i, (t, o) in enumerate((('x', x), ('y', y))) if any(v[i] for v in mv.values()))
    ex += sway + (move('alpha', f'({" || ".join(map(when, ph))}) ? 0 : 255', 255, 0) if ph else '')
    out.append(part(rest, ex, 255, a.get('pivot')))
    groups = {}
    for k, p in a['poses'].items(): groups.setdefault(p['sprite'], []).append((k, p))
    for n, ks in groups.items():
        p = ks[0][1]; c = '(' + ' || '.join(when(k) for k, _ in ks) + ')'; X, Y, *_ = sprite(n); f, t = p.get('from', [0, 0]), p.get('to', [0, 0])
        ex = ''.join(move(g, f'{c} ? {o + t[i]} : {o + f[i]}', o) for i, (g, o) in enumerate((('x', X), ('y', Y))) if f[i] != t[i])
        out.append(part(n, ex + sway + move('alpha', f'{c} ? 255 : 0', 0, 0), 0, a.get('pivot')))
    return ''.join(out)
def effect(n, e):
    """at: a moment. if: any condition, shown steadily (with hide: moments when it is off). spin: turns once a minute with the seconds"""
    if e.get('spin'): return part(n, f'<Transform target="angle" value="{SEC} * 6"/>', 255, (C, C))
    if e.get('if'):
        off = ' || '.join(map(when, e.get('hide', []))); return part(n, f'<Transform target="alpha" value={q(f"({e["if"]})" + (f" ? ([BATTERY_PERCENT] > 15 ? (({off}) ? 0 : 255) : 255) : 0" if off else " ? 255 : 0"))}/>', 0)
    c = when(e['at']); X, Y, *_ = sprite(n); f = e.get('from', [0, 0])
    ex = ''.join(move(g, f'{c} ? {o} : {o + f[i]}', o) for i, (g, o) in enumerate((('x', X), ('y', Y))) if f[i])
    if e.get('digit'): ex += f'<Transform target="x" value={q(f"[HOUR_1_12] < 10 ? {X - DW // 2} : {X}")}/>'
    return part(n, ex + move('alpha', f'{c} ? 255 : 0', 0, .25), 0)
def text(x, y, s, col, body, w=110):
    h = round(s * 1.7); top = round(C + y - s * (ASC - DESC) / 2 - h / 2)
    return f'''<PartText x="{round(C+x-w/2)}" y="{top}" width="{w}" height="{h}"><Text align="CENTER"><Font family="saira_bold" size="{s}" color="{col}">{body}</Font></Text></PartText>'''
par = lambda *e: ''.join(f'<Parameter expression={q(x)}/>' for x in e)
VAL = dict(battery='<Template>%d%%' + par('[BATTERY_PERCENT]') + '</Template>', steps='<Template>%d' + par('[STEP_COUNT]') + '</Template>',
           weekday='<Template>%s' + par('[DAY_OF_WEEK_F]') + '</Template>', daymonth='<Template>%d %s' + par('[DAY]', '[MONTH_S]') + '</Template>',
           fulldate='<Template>%s %d %s' + par('[DAY_OF_WEEK_S]', '[DAY]', '[MONTH_S]') + '</Template>', heart='<Template>%d' + par('round([HEART_RATE])') + '</Template>')
hud = []
for n, x, y, s, c in cfg['values']:
    if n == 'heart':
        hud.append(f'''<Condition><Expressions><Expression name="pulse"><![CDATA[[HEART_RATE] > 0]]></Expression></Expressions>
        <Compare expression="pulse">{text(x, y, s, c, VAL[n])}</Compare><Default>{text(x, y, s, c, '--')}</Default></Condition>''')
    else: hud.append(text(x, y, s, c, VAL[n], 170 if n == 'fulldate' else 110))
def arc(r, thick, col, a, z, tr=''):
    return f'<PartDraw {FULL}><Arc centerX="225" centerY="225" width="{2*r}" height="{2*r}" startAngle="{a}" endAngle="{z}">{tr}<Stroke color="{col}" thickness="{thick}"/></Arc></PartDraw>'
st, hf = S['step'], abs(S['step']) / 2; lo, hi = (S['first'] - hf, S['first'] + hf); far = S['first'] + 59 * st
TH_ = round(S['height'] * (1.35 if major else 1) + 4)
grow = ('endAngle', f'{hi:.3f} + {SEC} * {st}') if st > 0 else ('startAngle', f'{lo:.3f} - {SEC} * {-st}')
ring = arc(S['radius'], TH_, S['off'], f'{min(lo, far - hf):.3f}', f'{max(hi, far + hf) - .05:.3f}') + arc(S['radius'], TH_, S['on'], f'{lo:.3f}', f'{hi:.3f}', f'<Transform target="{grow[0]}" value="{grow[1]}"/>')
draws = []
for b in cfg['bars']:
    k = abs(b['to'] - b['from']) / 100; up = b['to'] > b['from']
    t = ('endAngle', f'{b["from"]} + [{b["source"]}] * {k}') if up else ('startAngle', f'{b["from"]} - [{b["source"]}] * {k}')
    a, z = sorted((b['from'], b['to'])); draws.append(arc(210.5, 13, b['track'], a, z))
    draws.append(f'''<PartDraw {FULL}><Arc centerX="225" centerY="225" width="421" height="421" startAngle="{b['from']}" endAngle="{b['from']}">
        <Transform target="{t[0]}" value="{t[1]}"/><Stroke color="{b['color']}" thickness="9"/></Arc></PartDraw>''')
def font(name, pre):
    ch = ''.join(f'<Character name="{":" if c == "c" else c}" resource="{pre}_{c}" width="{CW if c == "c" else DW}" height="{H}"/>' for c in '0123456789c')
    return f'<BitmapFont name="{name}">{ch}</BitmapFont>'
clock = lambda fam: f'''<DigitalClock x="0" y="{TOP}" width="450" height="{H}"><TimeText format="h:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="0" width="450" height="{H}"><BitmapFont family="{fam}" size="{H}"/></TimeText></DigitalClock>'''
tap = f'''<PartAnimatedImage name="taps" x="{box[0]}" y="{box[1]}" width="{TW}" height="{TH}"><AnimationController play="TAP" beforePlaying="HIDE" afterPlaying="HIDE"/>
        <AnimatedImages change="TAP">{"".join(f'<AnimatedImage resource="clip_{n}" format="WEBP"/>' for n in cfg["taps"])}</AnimatedImages></PartAnimatedImage>'''
fx = lambda top: ''.join(effect(n, e) for n, e in cfg['effects'].items() if bool(e.get('top')) == top)
xml = f'''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <BitmapFonts>{font('solid', 'digit')}{font('line', 'line')}</BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <Group name="active" {FULL} alpha="255">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      {ring}
      <PartImage {FULL}><Image resource="back"/></PartImage>
      {"".join(map(actor, cfg['actors'].values()))}
      {fx(False)}
      {tap}
      {"".join(draws)}
      {"".join(f'<PartImage x="{x}" y="{y}" width="{w}" height="{h}"><Image resource="print_{k}"/></PartImage>' for k, x, y, w, h in prints)}
      {"".join(hud)}
      {clock('solid')}
      {fx(True)}
    </Group>
    <Group name="always_on" {FULL} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="{AX}" y="{AY}" width="{AW}" height="{AH}"><Image resource="aod"/></PartImage>
      {clock('line')}
    </Group>
  </Scene>
</WatchFace>
'''
open(f'{res}/raw/watchface.xml', 'w').write(xml)
open(f'{res}/xml/watch_face_info.xml', 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview"/>\n  <Category value="CATEGORY_EMPTY"/>\n  <AvailableInRetail value="true"/>\n  <MultipleInstancesAllowed value="false"/>\n  <Editable value="false"/>\n</WatchFaceInfo>\n')
open(f'{res}/values/strings.xml', 'w').write(f'<resources><string name="app_name">{cfg["label"]}</string></resources>\n')
sp.run([sys.executable, f'{ROOT}/tools/simulate.py', face, rec, res], check=True)

# ---- check, package, sign
T = os.environ.get('WFF_TOOLS', ROOT + '/tools/bin')
v = sp.run(['java', '-cp', f'{T}/val/classes:{T}/val/lib/*', 'com.samsung.watchface.DWFValidationApplication', '1', f'{res}/raw/watchface.xml'], capture_output=True, text=True, env=ENV)
log = v.stdout + v.stderr; print(log.strip()[-1500:]); assert 'PASSED' in log and 'FAIL' not in log
open(work + '/AndroidManifest.xml', 'w').write(f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{cfg['package']}" android:versionCode="{cfg['versionCode']}" android:versionName="{cfg['versionName']}">
  <uses-sdk android:minSdkVersion="33" android:targetSdkVersion="33"/>
  <uses-feature android:name="android.hardware.type.watch"/>
  <uses-permission android:name="android.permission.BODY_SENSORS"/>
  <uses-permission android:name="android.permission.ACTIVITY_RECOGNITION"/>
  <application android:label="@string/app_name" android:icon="@drawable/icon" android:hasCode="false">
    <meta-data android:name="com.google.android.wearable.standalone" android:value="true"/>
    <property android:name="com.google.wear.watchface.format.version" android:value="1"/>
  </application>
</manifest>''')
apk = f'{ROOT}/out/{face}-watchface.apk'; os.makedirs(ROOT + '/out', exist_ok=True)
run = lambda *a: sp.run(a, check=True, env=ENV)
run('aapt2', 'compile', '--dir', res, '-o', work + '/res.zip')
run('aapt2', 'link', '-I', T + '/android-33.jar', '--manifest', work + '/AndroidManifest.xml', '-0', 'webp', '-o', work + '/raw.apk', work + '/res.zip')
run('zipalign', '-f', '4', work + '/raw.apk', work + '/aligned.apk')
key = ROOT + '/signing/watchfaces.keystore'
if not os.path.exists(key):
    os.makedirs(os.path.dirname(key), exist_ok=True)
    run('keytool', '-genkeypair', '-keystore', key, '-storepass', 'watchfaces', '-alias', 'faces', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000', '-dname', 'CN=Watch Faces')
run('apksigner', 'sign', '--v4-signing-enabled', 'false', '--ks', key, '--ks-pass', 'pass:watchfaces', '--out', apk, work + '/aligned.apk')
run('apksigner', 'verify', '--min-sdk-version', '33', apk)
print('built', apk, '%.1f MB' % (os.path.getsize(apk) / 1e6))
mem = sum(im.width * im.height * 4 * getattr(im, 'n_frames', 1) for im in map(Image.open, glob.glob(res + '/drawable-nodpi/*')))
print('all frames of all pictures in memory at once: %.0f MB' % (mem / 1e6))
assert mem < 20e6, 'too heavy for the watch: use fewer or smaller tap frames'
