#!/usr/bin/env python3
"""Turn a face's recorded clips into a signed Watch Face Format APK.  usage: tools/build.py <face> <recordings dir> [light]
light = half the frames at 270 px, so that every frame of every clip together stays under 100 MB of memory."""
import json, math, os, shutil, subprocess as sp, sys, glob
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import quoteattr as q
import numpy as np
from PIL import Image
from fontTools.ttLib import TTFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LIGHT = 'light' in sys.argv[3:]
face, rec = sys.argv[1], os.path.join(os.path.abspath(sys.argv[2]), sys.argv[1])
cfg = json.load(open(f'{ROOT}/faces/{face}/face.json'))
work = os.path.join(os.path.dirname(rec), 'build_' + face + ('_light' if LIGHT else '')); res = work + '/res'
shutil.rmtree(work, ignore_errors=True)
for d in ('drawable-nodpi', 'raw', 'xml', 'values', 'font'): os.makedirs(f'{res}/{d}')
draw = lambda n: f'{res}/drawable-nodpi/{n}'
ENV = {k: v for k, v in os.environ.items() if not k.startswith(('JAVA_TOOL', '_JAVA'))}
FPS, C, WHITE = 25, 225, 239 / 255          # WHITE: what pure white becomes after the scene's tone curve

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
    if glow: a = a * np.clip((449 - np.arange(a.shape[1])) / 45, 0, 1)      # may be shifted left: no hard edge
    out = np.dstack([np.where(a[..., None] > 0, rgb / np.maximum(a, 1e-3)[..., None], 0).clip(0, 1), a])
    return Image.fromarray((out * 255).round().astype('uint8'), 'RGBA')

def webp(name, frames, res_name, keep_alpha):
    if LIGHT: frames = [f.resize((270, 270), Image.LANCZOS) for f in frames[::2]]
    kw = dict(quality=82, method=4, alpha_quality=80) if keep_alpha else dict(quality=80, method=4)
    frames[0].save(draw(res_name + '.webp'), 'WEBP', save_all=True, append_images=frames[1:], duration=1000 // FPS * (2 if LIGHT else 1), loop=1, minimize_size=False, kmax=25, **kw)
    return res_name, len(frames), os.path.getsize(draw(res_name + '.webp'))

def clip(job):
    kind, name = job; d = f'{rec}/{name}/'
    if kind == 'burst':
        f = [cutout(p.replace('_add', '_k'), p.replace('_add', '_w'), p) for p in sorted(glob.glob(d + '*_add.jpg'))]
        return webp(name, f + [Image.new('RGBA', (450, 450))], 'clip_' + name, True)
    return webp(name, [small(p) for p in sorted(glob.glob(d + '*_f.jpg'))], 'clip_' + name, False)

# ---- pictures
cl = cfg['clips']; jobs = [(k, cl[k]) for k in ('idle', 'wake', 'minute', 'burst') if cl.get(k) and not (LIGHT and k == 'idle')] + [('tap', n) for n in cl['taps']]
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(clip, jobs): print('  %-14s %3d frames  %.1f MB' % (r[0], r[1], r[2] / 1e6))
small(sorted(glob.glob(f'{rec}/{cl["idle"]}/*_f.jpg'))[0]).save(draw('rest.webp'), quality=92, method=6)
small(f'{rec}/stills/aodfig.png').save(draw('aod.png'))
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
for i in range(60):
    w, h = size(i); svg.append(f'<rect x="{-w/2}" y="{-S["radius"]-h/2}" width="{w}" height="{h}" fill="{S["off"]}" transform="rotate({S["first"]+i*S["step"]})"/>')
for b in cfg['bars']:
    a, z = sorted((b['from'], b['to'])); svg.append(f'<path d="M{pt(a,210.5)}A210.5 210.5 0 0 1 {pt(z,210.5)}" stroke="{b["track"]}" stroke-width="13" fill="none"/>')
html = f'''<style>@font-face{{font-family:S;src:url(file://{ROOT}/engine/saira-semi-condensed-latin-500-normal.woff2)}}body{{margin:0}}text{{font-family:S}}</style><svg width="450" height="450" viewBox="-225 -225 450 450">{"".join(svg)}</svg>'''
open(work + '/print.html', 'w').write(html)
sp.run(['node', '-e', '''const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:450,height:450}});await p.goto('file://'+process.argv[1]);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:process.argv[2],omitBackground:true});await b.close()})()''', work + '/print.html', draw('small_print.png')], check=True)

# ---- watchface.xml
FULL = 'x="0" y="0" width="450" height="450"'
def anim(name, play, inner, extra=''):
    return f'''<PartAnimatedImage name="{name}" {FULL}>{extra}
        <AnimationController {play} beforePlaying="HIDE" afterPlaying="HIDE"/>
        {inner}
      </PartAnimatedImage>'''
one = lambda n: f'<AnimatedImage resource="clip_{n}" format="WEBP"/>'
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
def ticks(every, w, h):
    """Lit seconds: a dashed arc that always begins exactly on a tick."""
    r = S['radius']; half = math.degrees(w / 2 / r); step = abs(S['step']) * every; gap = math.radians(step) * r - w
    n = '[SECOND]' if every == 1 else f'floor([SECOND] / {every})'
    if S['step'] > 0: a, z, t = S['first'] - half, S['first'] + half, ('endAngle', f'{S["first"]+half:.3f} + {n} * {step:.4f}')
    else: a, z, t = S['first'] - half, S['first'] + half, ('startAngle', f'{S["first"]-half:.3f} - {n} * {step:.4f}')
    return f'''<PartDraw {FULL}><Arc centerX="225" centerY="225" width="{2*r}" height="{2*r}" startAngle="{a:.3f}" endAngle="{z:.3f}">
        <Transform target="{t[0]}" value="{t[1]}"/><Stroke color="{S['on']}" thickness="{h:.2f}" dashIntervals="{w:.3f} {gap:.3f}"/></Arc></PartDraw>'''
draws = [ticks(1, S['width'], S['height'])] + ([ticks(major, S['width'] * 1.25, S['height'] * 1.35)] if major else [])
for b in cfg['bars']:
    k = abs(b['to'] - b['from']) / 100; up = b['to'] > b['from']
    t = ('endAngle', f'{b["from"]} + [{b["source"]}] * {k}') if up else ('startAngle', f'{b["from"]} - [{b["source"]}] * {k}')
    draws.append(f'''<PartDraw {FULL}><Arc centerX="225" centerY="225" width="421" height="421" startAngle="{b['from']}" endAngle="{b['from']}">
        <Transform target="{t[0]}" value="{t[1]}"/><Stroke color="{b['color']}" thickness="9"/></Arc></PartDraw>''')
def font(name, pre):
    ch = ''.join(f'<Character name="{":" if c == "c" else c}" resource="{pre}_{c}" width="{CW if c == "c" else DW}" height="{H}"/>' for c in '0123456789c')
    return f'<BitmapFont name="{name}">{ch}</BitmapFont>'
clock = lambda fam: f'''<DigitalClock x="0" y="{TOP}" width="450" height="{H}"><TimeText format="h:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="0" width="450" height="{H}"><BitmapFont family="{fam}" size="{H}"/></TimeText></DigitalClock>'''
taps = f'<AnimatedImages change="TAP">{"".join(one(n) for n in cl["taps"])}</AnimatedImages>'
burst = anim('burst', 'play="ON_NEXT_MINUTE"', one(cl['burst']), f'<Transform target="x" value={q("[HOUR_1_12] < 10 ? -%d : 0" % (DW // 2))}/>') if cl.get('burst') else ''
xml = f'''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <BitmapFonts>{font('solid', 'digit')}{font('line', 'line')}</BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <Group name="active" {FULL} alpha="255">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage {FULL}><Image resource="rest"/></PartImage>
      {'' if LIGHT else anim('idle', 'play="ON_VISIBLE" delayPlay="13" repeat="TRUE" delayRepeat="7"', one(cl['idle']))}
      {anim('wake', 'play="ON_VISIBLE"', one(cl['wake']))}
      {anim('minute', 'play="ON_NEXT_MINUTE"', one(cl['minute']))}
      {anim('taps', 'play="TAP"', taps)}
      <PartImage {FULL}><Image resource="small_print"/></PartImage>
      {"".join(draws)}
      {"".join(hud)}
      {clock('solid')}
      {burst}
    </Group>
    <Group name="always_on" {FULL} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage {FULL}><Image resource="aod"/></PartImage>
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
apk = f'{ROOT}/out/{face}-watchface{"-light" if LIGHT else ""}.apk'; os.makedirs(ROOT + '/out', exist_ok=True)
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
