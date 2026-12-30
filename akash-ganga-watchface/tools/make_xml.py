"""Writes res/raw/watchface.xml (Watch Face Format 2) from the measured picture boxes."""
import json,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M=json.load(open(f'{R}/tools/assets.json')); C=225
f=lambda v:(f'{v:.5f}'.rstrip('0').rstrip('.') or '0')
OFF='<Variant mode="AMBIENT" target="alpha" value="0"/>'; ON='<Variant mode="AMBIENT" target="alpha" value="255"/>'
AX='clamp([ACCELEROMETER_ANGLE_X], -45, 45)'; AY='clamp([ACCELEROMETER_ANGLE_Y], -60, 60)'; S='[SECOND_MILLISECOND]'
T=lambda target,value:f'<Transform target="{target}" value="{value}"/>'
gyro=lambda px:f'<Gyro x="({f(px/45)}) * {AX}" y="({f(px/60)}) * {AY}"/>'      # how many pixels a layer glides at full tilt; deeper layers glide further
def at(kw): return ''.join(f' {k}="{v}"' for k,v in kw.items())
def part(n,extra='',tag='',x=None,y=None,**kw):
    m=M[n]; x=m['x'] if x is None else x; y=m['y'] if y is None else y
    return f'<PartImage name="{tag or n}" x="{f(x)}" y="{f(y)}" width="{f(m["w"])}" height="{f(m["h"])}"{at(kw)}>{extra}<Image resource="{n}"/></PartImage>'
def group(name,inner,pre='',x=0,y=0,w=450,h=450,**kw): return f'<Group name="{name}" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{at(kw)}>{pre}{inner}</Group>'
def turning(name,angle,inner,**kw): return group(name,inner,T('angle',angle),pivotX='0.5',pivotY='0.5',**kw)
def loop(name,pre,n,fps,ctl,x=None,y=None):
    m=M[f'{pre}_00']; x=m['x'] if x is None else x; y=m['y'] if y is None else y
    return f'<PartAnimatedImage name="{name}" x="{f(x)}" y="{f(y)}" width="{f(m["w"])}" height="{f(m["h"])}"><AnimationController {ctl}/><SequenceImages loopCount="1" frameRate="{fps}" thumbnail="{pre}_00">'+''.join(f'<Image resource="{pre}_{i:02d}"/>' for i in range(n))+'</SequenceImages></PartAnimatedImage>'
# ---- where the planets are today: mean longitude, perihelion and eccentricity, with the equation of the centre
DAYS='(365 * ([YEAR] - 2000) + floor(([YEAR] - 1997) / 4) + [DAY_OF_YEAR] - 1.5 + [HOUR_0_23] / 24)'
EL=dict(mercury=(252.25032,4.092338796,77.45780,.20563593),venus=(181.97910,1.602130349,131.60247,.00677672),earth=(100.46457,.985609119,102.93768,.01671123),mars=(355.44657,.524032930,336.05637,.09339410),jupiter=(34.39644,.083086819,14.72848,.04838624),saturn=(49.95424,.033470051,92.59888,.05386179))
NODE=24.22      # degrees between the sign of Aries and the real stars of Aries in the 2020s, so each planet stands by its real constellation
def longitude(k):
    L,n,p,e=EL[k]; r=57.29577951; m=f'rad({f(L-p)} + {n:.9f} * {DAYS})'
    return f'({f(L)} + {n:.9f} * {DAYS} + {f((2*e-e**3/4)*r)} * sin({m}) + {f(1.25*e*e*r)} * sin(2 * {m})'+(f' + {f(13/12*e**3*r)} * sin(3 * {m})' if e>.03 else '')+')'
turn=lambda k:f'{f(90+NODE)} - {longitude(k)}'; back=lambda k:f'{longitude(k)} - {f(90+NODE)}'
ORB=dict(mercury=34,venus=54,earth=78,mars=102,jupiter=133,saturn=157); FR=dict(mercury=1,venus=48,earth=96,mars=60,jupiter=96,saturn=48); FPS=dict(venus=8,earth=15,mars=10,jupiter=15,saturn=10)
def globe(k,still=False):
    m=M[f'{k}_00']; h=m['w']/2; b=part(f'{k}_00',tag=k,x=0,y=0) if FR[k]==1 or still else loop(k,k,FR[k],FPS[k],'play="ON_VISIBLE" repeat="TRUE"',0,0)
    n=M[f'{k}_night']['w']/2; g=turning(f'{k}_upright',back(k),b,w=2*h,h=2*h)+part(f'{k}_night',x=h-n,y=h-n); o=group(f'{k}_globe',g,x=C-h,y=C-ORB[k]-h,w=2*h,h=2*h)
    if k=='earth':
        r=17.; q=M['moon']['w']/2; w=2*(r+q); a='[MOON_PHASE_POSITION] * 12.19'; o+=turning('moon_orbit',f'180 - {a}',group('moon_upright',part('moon',x=0,y=0),T('angle',f'{a} - 180'),x=w/2-q,y=0,w=2*q,h=2*q,pivotX='0.5',pivotY='0.5'),x=C-w/2,y=C-ORB[k]-w/2,w=w,h=w)
    return o
def planet(k,still=False): return turning(f'{k}_orbit',turn(k),('' if still else part(f'trail_{k}'))+globe(k,still))
LAPS=dict(mercury=747,venus=293,earth=180,mars=96,jupiter=15,saturn=6)      # laps an hour of the sparks, in the planets' real proportions
sparks=''.join(turning(f'{k}_spark',f'0 - ([MINUTE] * 60 + {S}) * {f(n/10)}',part(f'trail_{k}',tag=f'{k}_spark_light',alpha=120)) for k,n in LAPS.items())
belt=turning('belt_far',f'0 - ([MINUTE] * 60 + {S}) * 0.2',part('belt_0'))+turning('belt_near',f'0 - ([MINUTE] * 60 + {S}) * 0.3',part('belt_1'))
orrery=group('planets',sparks+belt+''.join(planet(k) for k in ORB),gyro(2.4))
# ---- the sky: one turn a day like the real one, a slow sway, stars that twinkle and float in front
DAY='[SECONDS_IN_DAY] / 240'
def sky(n,sway,glide,extra=''): return group(f'{n}_depth',turning(f'{n}_turn',f'{DAY} + {sway} * sin(rad({S} * 6))',part(n,extra)),gyro(glide))
stars=''.join(sky(f'stars_{j}',f(2.0+.45*j),8.5+1.6*j,T('alpha',f'172 + 83 * sin(rad({S} * {6*c} + {120*j}))')) for j,c in enumerate((13,17,22)))
def meteor(j,t0,dur,a0,y,x0,x1): t=f'clamp(({S} - {t0}) / {dur}, 0, 1)'; return turning(f'meteor_{j}',f'[MINUTE] * 137 + {a0}',part('meteor',T('x',f'{x0} + {x1-x0} * {t}')+T('alpha',f'255 * clamp(5 * {t}, 0, 1) * clamp(4 * (1 - {t}), 0, 1)'),x=x0,y=y,alpha=0))
sky_=sky('galaxy',f(1.6),5.5)+stars+meteor(0,9,.95,20,118,30,215)+meteor(1,38,.8,205,160,10,200)
# ---- ring, markers and a light that travels round them
ring=part('frame')+group('ring_light',part('frame_lit')+part('wedge',T('angle',f'{S} * 12 + 3 * {AX}'),renderMode='MASK',pivotX='0.5',pivotY='0.5'))
date='<PartText name="date" x="205" y="406" width="40" height="26"><Text align="CENTER"><Font family="jost_semibold" size="20" color="#FFDCE9FF"><Template>%s<Parameter expression="[DAY]"/></Template></Font></Text></PartText>'
comet=turning('comet',f'{S} * 6',part('comet_0')+part('comet_1',T('alpha',f'128 + 127 * sin(rad({S} * 126))')))
# ---- hands: polished metal drawn under twelve lights, mixed for the angle of the hand and the tilt of the wrist
HA='([HOUR_0_11] * 30 + [MINUTE] * 0.5)'; MA=f'([MINUTE] * 6 + {S} * 0.1)'
def lit(n,a):
    v=f'(12 * fract(20 + (322 + 2.6 * {AX} + 1.8 * {AY} - {a}) / 360))'
    return ''.join(part(f'{n}_{j%12:02d}',T('alpha',f'255 * clamp({v} - {j} + 1, 0, 1) * clamp(ceil({j} + 1 - {v}), 0, 1)'),tag=f'{n}_light_{j}',alpha=0) for j in range(13))
def hand(n,a,lift,dx,dy): return group(f'{n}_shadow_fall',turning(f'{n}_shadow_turn',a,part(f'{n}_shadow')),gyro(lift*2),x=dx,y=dy)+group(f'{n}_depth',turning(f'{n}_turn',a,lit(n,a)),gyro(-lift))
sun=turning('corona_a',f'{S} * 12',part('corona_0'))+turning('corona_b',f'0 - {S} * 18',part('corona_1'))+turning('sun_turn',f'{S} * 6',part('sun'))
hands=hand('hour',HA,.9,1,2)+hand('minute',MA,1.5,2,3)+sun
wake=loop('wake','wake',18,30,'play="ON_VISIBLE" repeat="FALSE" loopCount="1" afterPlaying="HIDE"')
tap='<PartDraw name="open_star_finder" x="0" y="0" width="450" height="450"><Launch target="com.akashganga.sky/com.akashganga.sky.MainActivity"/><Ellipse x="0" y="0" width="450" height="450"><Fill color="#01000000"/></Ellipse></PartDraw>'
def still(tag,n): m=M[n]; return f'<{tag} resource="{n}" x="{f(m["x"])}" y="{f(m["y"])}" width="{f(m["w"])}" height="{f(m["h"])}" pivotX="0.5" pivotY="{(C-m["y"])/m["h"]:.6f}"/>'
aod=turning('galaxy_aod_turn','[SECONDS_IN_DAY] / 240',part('galaxy_aod'))+part('frame_aod')+group('planets_aod',''.join(planet(k,True) for k in ORB),alpha=130)+f'<AnalogClock x="0" y="0" width="450" height="450">{still("HourHand","hour_aod")}{still("MinuteHand","minute_aod")}</AnalogClock>'+part('sun',tag='sun_aod',alpha=120)
parts=[group('active',sky_+ring+orrery+date+comet+hands+wake+tap,OFF),group('always_on',aod,ON,alpha=0)]
xml='<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="450" height="450" clipShape="CIRCLE">\n<Metadata key="CLOCK_TYPE" value="ANALOG"/>\n<Metadata key="PREVIEW_TIME" value="10:09:36"/>\n<Scene backgroundColor="#FF000000">\n'+'\n'.join(parts)+'\n</Scene>\n</WatchFace>\n'
if __name__!="__main__": pass
t=re.sub(r'><(?=(?:/?(?:Part|Group|AnalogClock|Image |SequenceImages|Hour|Minute|Gyro|Variant|Transform|Launch|Ellipse|AnimationController)))','>\n<',xml); assert not re.search(r'<Template>\s',t)
open(f'{R}/res/raw/watchface.xml','w').write(t); print('watchface.xml',len(t),'bytes')
