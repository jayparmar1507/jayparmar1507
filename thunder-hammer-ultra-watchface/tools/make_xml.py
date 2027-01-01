"""Writes res/raw/watchface.xml (Watch Face Format 2) from the measured picture boxes in tools/assets.json."""
import json,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M=json.load(open(f'{R}/tools/assets.json')); N=480
f=lambda v:(f'{v:.5f}'.rstrip('0').rstrip('.') or '0'); S='[SECOND_MILLISECOND]'
OFF='<Variant mode="AMBIENT" target="alpha" value="0"/>'; ON='<Variant mode="AMBIENT" target="alpha" value="255"/>'
T=lambda target,value:f'<Transform target="{target}" value="{value}"/>'
def part(n,extra='',tag='',**kw): m=M[n]; return f'<PartImage name="{tag or n}" x="{m["x"]}" y="{m["y"]}" width="{m["w"]}" height="{m["h"]}"'+''.join(f' {k}="{v}"' for k,v in kw.items())+f'>{extra}<Image resource="{n}"/></PartImage>'
def group(name,inner,pre='',x=0,y=0,**kw): return f'<Group name="{name}" x="{x}" y="{y}" width="{N}" height="{N}"'+''.join(f' {k}="{v}"' for k,v in kw.items())+f'>{pre}{inner}</Group>'
def turning(name,angle,inner,**kw): return group(name,inner,T('angle',angle),pivotX='0.5',pivotY='0.5',**kw)
# ---- lightning far away: two rounds of different length, so the pattern seldom repeats. Each flash flickers twice and then fades
CLOCK=f'([MINUTE] * 60 + {S})'
def round_(n,late): return f'({f(n)} * fract(({CLOCK} + {late}) / {f(n)}))'
def flash(u,at,high):      # up within a moment, half gone, up again, then slowly down
    return f'{high} * (clamp(({u} - {f(at)}) * 20, 0, 1) * clamp(1 - ({u} - {f(at)}) * 7, 0, 1) + 0.9 * clamp(({u} - {f(at+.17)}) * 20, 0, 1) * clamp(1 - ({u} - {f(at+.17)}) * 1.9, 0, 1))'
A,B=round_(20,0),round_(32,11)      # both fit whole numbers of times into an hour or nearly so; where they do not, nothing is lit
LEFT=f'clamp({flash(A,3.2,150)} + {flash(B,9.5,210)} + {flash(B,21.4,90)}, 0, 235)'; RIGHT=f'clamp({flash(A,12.6,130)} + {flash(B,16.2,190)} + {flash(B,28.3,120)}, 0, 235)'
RUNE=f'clamp(64 + 50 * sin(rad({S} * 66)), 0, 255)'
night=part('night')+part('left',T('alpha',LEFT),alpha=0)+part('right',T('alpha',RIGHT),alpha=0)+part('rune',T('alpha',RUNE),alpha=60)
# ---- hands: steel drawn twice, bright on one side or the other, and mixed for the way each one points
HA=f'([HOUR_0_11] * 30 + [MINUTE] * 0.5 + {S} / 120)'; MA=f'([MINUTE] * 6 + {S} * 0.1)'; SA=f'({S} * 6)'
def hand(n,a): return group(f'{n}_shadow_fall',turning(f'{n}_shadow_turn',a,part(f'{n}_shadow')),x=2,y=3)+turning(f'{n}_turn',a,part(f'{n}_b')+part(f'{n}_a',T('alpha',f'127.5 + 127.5 * cos(rad({a} - 137.5))'),alpha=127))
hands=hand('hour',HA)+hand('minute',MA)+group('second_shadow_fall',turning('second_shadow_turn',SA,part('second_shadow')),x=1,y=2)+turning('second_turn',SA,part('second'))+part('hub')
words=lambda name,y,h,size,colour,space,inner:f'<PartText name="{name}" x="120" y="{y}" width="240" height="{h}"><Text align="CENTER"><Font family="barlow_medium" size="{size}" color="{colour}" letterSpacing="{space}"><Upper>{inner}</Upper></Font></Text></PartText>'
date=words('date',377,24,17,'#E6C7D9F0','0.12','<Template>%s  %s  %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/><Parameter expression="[MONTH_S]"/></Template>')
PY=round(240+240*M['plate']['y']); digits=f'<DigitalClock x="180" y="{PY-17}" width="120" height="34"><TimeText x="0" y="0" width="120" height="34" format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER"><Font family="barlow_medium" size="27" color="#FFE6F2FF"/></TimeText></DigitalClock>'
# ---- the film lies over everything. While it rests it is clear, but for the place of the numbers, which it covers
film=f'<PartAnimatedImage name="film" x="0" y="0" width="{N}" height="{N}"><AnimationController play="TAP" repeat="FALSE" loopCount="1" beforePlaying="FIRST_FRAME" afterPlaying="FIRST_FRAME"/><AnimatedImage resource="film" format="WEBP" thumbnail="film_still"/><Thumbnail resource="film_still"/></PartAnimatedImage>'
def still(tag,n): m=M[n]; return f'<{tag} resource="{n}" x="{m["x"]}" y="{m["y"]}" width="{m["w"]}" height="{m["h"]}" pivotX="0.5" pivotY="{(240-m["y"])/m["h"]:.6f}"/>'
quiet=part('quiet')+f'<AnalogClock x="0" y="0" width="{N}" height="{N}">{still("HourHand","hour_quiet")}{still("MinuteHand","minute_quiet")}</AnalogClock>'+part('hub_quiet')
parts=[group('active',night+part('marks')+date+hands+part('shade')+digits+film,OFF),group('always_on',quiet,ON,alpha=0)]
xml=f'<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="{N}" height="{N}" clipShape="CIRCLE">\n<Metadata key="CLOCK_TYPE" value="ANALOG"/>\n<Metadata key="PREVIEW_TIME" value="10:09:36"/>\n<Scene backgroundColor="#FF000000">\n'+'\n'.join(parts)+'\n</Scene>\n</WatchFace>\n'
t=re.sub(r'><(?=(?:/?(?:Part|Group|AnalogClock|DigitalClock|Image |Hour|Minute|Variant|Transform|AnimationController|AnimatedImage|Thumbnail)))','>\n<',xml); assert not re.search(r'<Template>\s',t)
os.makedirs(f'{R}/res/raw',exist_ok=True); open(f'{R}/res/raw/watchface.xml','w').write(t); print('watchface.xml',len(t),'bytes')
