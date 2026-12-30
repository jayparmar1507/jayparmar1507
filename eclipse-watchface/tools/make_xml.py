"""Writes res/raw/watchface.xml (Watch Face Format 2) from the measured asset boxes."""
import json,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M=json.load(open(f'{R}/tools/assets.json')); N=450; C=225; u=N/17.4
f=lambda v:(f'{v:.4f}'.rstrip('0').rstrip('.') or '0')
OFF='<Variant mode="AMBIENT" target="alpha" value="0"/>'; ON='<Variant mode="AMBIENT" target="alpha" value="255"/>'
AX='clamp([ACCELEROMETER_ANGLE_X], -45, 45)'; AY='clamp([ACCELEROMETER_ANGLE_Y], -60, 60)'
T=lambda target,value:f'<Transform target="{target}" value="{value}"/>'
gyro=lambda kx,ky:f'<Gyro x="({kx}) * {AX}" y="({ky}) * {AY}"/>'
def box(n): m=M[n]; s=m['scale']; return m['x']/s,m['y']/s,m['w']/s,m['h']/s
def part(n,extra='',tag='',**kw):
    x,y,w,h=box(n); at=''.join(f' {k}="{v}"' for k,v in kw.items())
    return f'<PartImage name="{tag or n}" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{at}>{extra}<Image resource="{n}"/></PartImage>'
def group(name,inner,pre='',**kw): return f'<Group name="{name}" x="0" y="0" width="450" height="450"'+''.join(f' {k}="{v}"' for k,v in kw.items())+f'>{pre}{inner}</Group>'
def turning(name,angle,inner): return group(name,inner,T('angle',angle),pivotX='0.5',pivotY='0.5')
def hand(tag,n,extra=''):
    x,y,w,h=box(n); return f'<{tag} resource="{n}" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" pivotX="0.5" pivotY="{(C-y)/h:.6f}"'+(f'>{extra}</{tag}>' if extra else '/>')
clock=lambda inner,x=0,y=0:f'<AnalogClock x="{f(x)}" y="{f(y)}" width="450" height="450">{inner}</AnalogClock>'
def seq(name,pre,n,fps,ctl):
    x,y,w,h=box(f'{pre}_00'); return f'<PartAnimatedImage name="{name}" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"><AnimationController {ctl}/><SequenceImages loopCount="1" frameRate="{fps}" thumbnail="{pre}_00">'+''.join(f'<Image resource="{pre}_{i:02d}"/>' for i in range(n))+'</SequenceImages></PartAnimatedImage>'
# the facets repeat every 3 degrees, so the reflections turn in exact 3 degree steps with a cross-fade between two steps
V=f'(12 + 7 * {AX} / 45 + 3 * {AY} / 60)'; A0=f'3 * floor({V}) - 36'
dial=part('dial',T('angle',A0),'dial_a',pivotX='0.5',pivotY='0.5')+part('dial',T('angle',A0+' + 3')+T('alpha',f'255 * ({V} - floor({V}))'),'dial_b',pivotX='0.5',pivotY='0.5')
S='[SECOND_MILLISECOND]'
rays=turning('rays_a_turn',f'{S} * 7.7142857143',part('rays_a'))+turning('rays_b_turn',f'0 - {S} * 5.5384615385',part('rays_b'))      # whole numbers of repeats per minute, so no jump
sub=f'floor(15 * ({S} * 2 - floor({S} * 2)))'
sparks=turning('seconds_light',f'3 * floor({S} * 2)',''.join(part(f'spark_{k:02d}',T('alpha',f'255 * clamp(1 - abs({sub} - {k}), 0, 1)'),alpha=0) for k in range(15)))
wave=seq('wake_wave','wave',16,30,'play="ON_VISIBLE" repeat="FALSE" loopCount="1"')
wx,wy,ww,wh=box('wedge')
lit=group('parts_light',part('parts_lit')+part('wedge',T('angle',f'{S} * 6'),renderMode='MASK',pivotX='0.5',pivotY='0.5'))
# steps climb the left side of the moon, battery the right
my=C+4.72*u*.991; px,py=C-70,round(my)-70; Rg=2.235*u; ST='clamp([STEP_COUNT] / [STEP_GOAL], 0, 1)'; BT='clamp([BATTERY_PERCENT] / 100, 0, 1)'
def arc(kind,val):
    o=''
    for col,th in(('#26A9CBFF',7.5),('#48B4D2FF',4.6),('#FFD3E4FF',2.3)):
        a=('startAngle="202" endAngle="202"',T('endAngle',f'202 + 136 * {val}')) if kind=='steps' else ('startAngle="158" endAngle="158"',T('startAngle',f'158 - 136 * {val}'))
        o+=f'<Arc centerX="70" centerY="{f(my-py)}" width="{f(2*Rg)}" height="{f(2*Rg)}" {a[0]}><Stroke color="{col}" thickness="{th}" cap="ROUND"/>{a[1]}</Arc>'
    return f'<PartDraw name="{kind}_arc" x="{px}" y="{py}" width="140" height="140">{o}</PartDraw>'
def moon(name,alpha=255):
    P=lambda k:part(f'moon_{k:02d}',tag=f'{name}_{k:02d}',**({} if alpha==255 else dict(alpha=alpha)))
    return '<Condition><Expressions>'+''.join(f'<Expression name="day_{k}">[MOON_PHASE_POSITION] == {k}</Expression>' for k in range(28))+'</Expressions>'+''.join(f'<Compare expression="day_{k}">{P(k)}</Compare>' for k in range(28))+f'<Default>{P(28)}</Default></Condition>'
month=seq('month_on_tap','month',54,24,'play="TAP" repeat="FALSE" loopCount="1"')
dx=C+6.72*u
date=f'<PartText name="date" x="{round(dx)-18}" y="{C-13}" width="36" height="26"><Text align="CENTER"><Font family="barlow_semibold" size="18" color="#FFE6EEFB"><Template>%s<Parameter expression="[DAY]"/></Template></Font></Text></PartText>'
q=N/860
def shadow(tag,n,dx,dy,extra=''): return group(f'{n}_shadow',clock(hand(tag,n+'_sh',extra),round(dx*q),round(dy*q)),gyro(f(7*q/45),f(7*q/60)))
def front(tag,n,p,extra=''): return group(f'{n}_hand',clock(hand(tag,n,extra)),gyro(f(-p*q/45),f(-p*q/60)))
SW='<Sweep frequency="SYNC_TO_DEVICE"/>'
hands=shadow('HourHand','hour',4,7)+front('HourHand','hour',1)+shadow('MinuteHand','min',7,11)+front('MinuteHand','min',1.5)+shadow('SecondHand','sec',9,14,SW)+front('SecondHand','sec',2,SW)
parts=[group('active',dial+rays+wave+sparks+part('parts')+lit+arc('steps',ST)+arc('battery',BT)+moon('moon')+month+date+hands,OFF),
 group('always_on',part('aod')+moon('aod_moon',140)+clock(hand('HourHand','hour_aod')+hand('MinuteHand','min_aod')),ON,alpha=0)]
xml='<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="450" height="450" clipShape="CIRCLE">\n<Metadata key="CLOCK_TYPE" value="ANALOG"/>\n<Metadata key="PREVIEW_TIME" value="10:09:36"/>\n<Scene backgroundColor="#FF000000">\n'+'\n'.join(parts)+'\n</Scene>\n</WatchFace>\n'
# line breaks only between elements, never inside <Template>: whitespace there could be drawn as text
t=re.sub(r'><(?=(?:/?(?:Part|Group|AnalogClock|Image |SequenceImages|Hour|Minute|Second|Gyro|Variant|Transform|Arc|Condition|Compare|Default|Expressions|Expression |AnimationController)))','>\n<',xml); assert not re.search(r'<Template>\s',t)
open(f'{R}/res/raw/watchface.xml','w').write(t); print('watchface.xml',len(t),'bytes')
