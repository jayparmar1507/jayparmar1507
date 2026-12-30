"""Writes res/raw/watchface.xml (Watch Face Format 2) from the measured asset boxes."""
import json,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M=json.load(open(f'{R}/tools/assets.json')); U=22.5; C=225
f=lambda v:(f'{v:.4f}'.rstrip('0').rstrip('.') or '0')
OFF='<Variant mode="AMBIENT" target="alpha" value="0"/>'; ON='<Variant mode="AMBIENT" target="alpha" value="255"/>'
AX='clamp([ACCELEROMETER_ANGLE_X], -45, 45)'; AY='clamp([ACCELEROMETER_ANGLE_Y], -60, 60)'
gyro=lambda kx,ky:f'<Gyro x="({kx}) * {AX}" y="({ky}) * {AY}"/>'
FRONT=gyro(-0.026,-0.019); BACK=gyro(0.058,0.044)     # px per degree: movement sinks, hands float
def img(name,x=None,y=None,extra='',**kw):
    m=M[name]; s=m.get('scale',1); w,h=m['w']/s,m['h']/s; x=m['x']/s if x is None else x; y=m['y']/s if y is None else y
    at=''.join(f' {k}="{v}"' for k,v in kw.items())
    return f'<PartImage name="{name}" x="{round(x)}" y="{round(y)}" width="{f(w)}" height="{f(h)}"{at}>{extra}<Image resource="{name}"/></PartImage>'
def hand(tag,name):
    m=M[name]; s=m.get('scale',1); x,y,w,h=(m[k]/s for k in('x','y','w','h'))
    return f'<{tag} resource="{name}" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" pivotX="0.5" pivotY="{(C-y)/h:.6f}"/>'
clock=lambda inner,x=0,y=0:f'<AnalogClock x="{x}" y="{y}" width="450" height="450">{inner}</AnalogClock>'
group=lambda name,inner,pre='',**kw:f'<Group name="{name}" x="0" y="0" width="450" height="450"'+''.join(f' {k}="{v}"' for k,v in kw.items())+f'>{pre}{inner}</Group>'
def dial(side,val,text,icon):
    cx,cy=C+side*6.28*U,C-1.18*U; px,py=round(cx)-36,round(cy)-36; size=12 if side<0 else 13
    o=f'<PartDraw name="{icon}_arc" x="{px}" y="{py}" width="72" height="72"><Arc centerX="{f(cx-px)}" centerY="{f(cy-py)}" width="{f(2*1.445*U)}" height="{f(2*1.445*U)}" startAngle="-135" endAngle="-135"><Stroke color="#FF348CFF" thickness="1.9"/><Transform target="endAngle" value="-135 + 270 * {val}"/></Arc></PartDraw>'
    o+=f'<PartText name="{icon}_value" x="{round(cx)-24}" y="{round(cy+22.5)-8}" width="48" height="16"><Text align="CENTER"><Font family="barlow_semibold" size="{size}" color="#FFECF1F8"><Template>%s<Parameter expression="{text}"/></Template></Font></Text></PartText>'
    o+=img('ic_'+icon,cx-6,cy-13.6-6)
    T=f'<Transform target="angle" value="-135 + 270 * {val}"/>'
    return o+img('needle_sh',cx-31.5+1.5,cy-31.5+2,T,pivotX=.5,pivotY=.5)+img('needle',cx-31.5,cy-31.5,T,pivotX=.5,pivotY=.5)
seq=lambda pre,a,b,fr:f'<SequenceImages loopCount="1" frameRate="{fr}" thumbnail="{pre}_{a:02d}">'+''.join(f'<Image resource="{pre}_{i:02d}"/>' for i in range(a,b))+'</SequenceImages>'
def anim(name,pre,a,b,ctl):
    m=M[f'{pre}_{a:02d}']; return f'<PartAnimatedImage name="{name}" x="{m["x"]}" y="{m["y"]}" width="{m["w"]}" height="{m["h"]}"><AnimationController {ctl}/>{seq(pre,a,b,30)}</PartAnimatedImage>'
dy=round(C+8.36*U)-9; split=C+6
date=img('date')+f'<PartText name="weekday" x="{split-40}" y="{dy}" width="38" height="18"><Text align="END"><Font family="barlow_semibold" size="14" color="#FFECF1F8"><Upper><Template>%s<Parameter expression="[DAY_OF_WEEK_S]"/></Template></Upper></Font></Text></PartText><PartText name="day" x="{split+2}" y="{dy}" width="30" height="18"><Text align="START"><Font family="barlow_semibold" size="14" color="#FF5CA4FF"><Template>%s<Parameter expression="[DAY]"/></Template></Font></Text></PartText>'
steps=dial(-1,'clamp([STEP_COUNT] / [STEP_GOAL], 0, 1)','numberFormat(&quot;#,##0&quot;, [STEP_COUNT])','steps'); bat=dial(1,'clamp([BATTERY_PERCENT] / 100, 0, 1)','[BATTERY_PERCENT]','battery')
parts=[
 group('movement',anim('movement_loop','mv',0,60,'play="ON_VISIBLE" repeat="TRUE"')+anim('engine_rev','rev',0,56,'play="TAP" repeat="FALSE" loopCount="1"')+date+steps+bat,BACK+OFF),
 img('bezel',extra=OFF),
 group('seconds',clock(f'<SecondHand resource="seconds" x="0" y="0" width="450" height="225" pivotX="0.5" pivotY="1"><Sweep frequency="15"/></SecondHand>'),OFF),
 group('hour_shadow',clock(hand('HourHand','hour_sh'),3,4),BACK+OFF), group('hour',clock(hand('HourHand','hour')),FRONT+OFF),
 group('minute_shadow',clock(hand('MinuteHand','minute_sh'),4,6),BACK+OFF), group('minute',clock(hand('MinuteHand','minute'))+img('cap'),FRONT+OFF),
 img('glare',-140,0,f'{OFF}<Gyro x="(2.2) * {AX} + (0.6) * {AY}"/>'),
 group('always_on',img('aod')+clock(hand('HourHand','hour_aod'))+clock(hand('MinuteHand','minute_aod'))+img('cap_aod'),ON,alpha=0)]
xml='<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="450" height="450" clipShape="CIRCLE">\n<Metadata key="CLOCK_TYPE" value="ANALOG"/>\n<Metadata key="PREVIEW_TIME" value="10:09:36"/>\n<Scene backgroundColor="#FF000000">\n'+'\n'.join(parts)+'\n</Scene>\n</WatchFace>\n'
import re
# line breaks only between elements, never inside <Template>: whitespace there could be drawn as text
t=re.sub(r'><(?=(?:/?(?:Part|Group|AnalogClock|Image |SequenceImages|Hour|Minute|Second|Gyro|Variant|AnimationController)))','>\n<',xml); assert not re.search(r'<Template>\s',t)
open(f'{R}/res/raw/watchface.xml','w').write(t); print('watchface.xml',len(t),'bytes')
