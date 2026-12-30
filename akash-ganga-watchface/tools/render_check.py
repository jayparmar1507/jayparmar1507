"""Draws res/raw/watchface.xml from scratch (own small interpreter of the format) so the package can be checked without a watch.
usage: render_check.py out.png [ambient] [key=value ...]   keys: date=YYYY-MM-DD time=HH:MM:SS.s wake=N ax=deg ay=deg moon=0-28 ss=1-3"""
import sys,os,re,math,functools,datetime as DT,xml.etree.ElementTree as ET
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CACHE={}
FN=dict(clamp=lambda v,a,b:max(a,min(b,v)),floor=math.floor,ceil=math.ceil,abs=abs,sin=math.sin,cos=math.cos,rad=math.radians,fract=lambda v:v-math.floor(v))
def load(n):
    if n not in CACHE:
        a=np.asarray(Image.open(f'{R}/res/drawable-nodpi/{n}.webp').convert('RGBA')).astype(np.float32)/255; a=a.copy(); a[...,:3]*=a[...,3:]; CACHE[n]=a
    return CACHE[n]
def render(ambient=False,date='2026-12-30',time='10:09:36',wake=-1,ax=0,ay=0,moon=21,ss=1,root=None):
    h,m,s=[float(x) for x in time.split(':')]; y_,mo,dy=[int(v) for v in date.split('-')]; SRC=dict(ACCELEROMETER_ANGLE_X=ax,ACCELEROMETER_ANGLE_Y=ay,YEAR=y_,DAY=dy,DAY_OF_YEAR=DT.date(y_,mo,dy).timetuple().tm_yday,HOUR_0_23=int(h),HOUR_0_11=int(h)%12,MINUTE=int(m),SECOND_MILLISECOND=s,SECONDS_IN_DAY=int(h*3600+m*60+s),MOON_PHASE_POSITION=int(moon)); ss=int(ss); W=450*ss; k=2
    ev=functools.lru_cache(None)(lambda e:eval(re.sub(r'\[([A-Z_0-9]+)\]',lambda q:repr(SRC[q[1]]),e),{'__builtins__':{}},FN))
    root=root if root is not None else ET.parse(f'{R}/res/raw/watchface.xml').getroot(); I=np.eye(3)
    tr=lambda x,y:np.array([[1,0,x],[0,1,y],[0,0,1.]])
    def rot(a,X,Y): c,s_=math.cos(math.radians(a)),math.sin(math.radians(a)); return np.array([[c,-s_,X-c*X+s_*Y],[s_,c,Y-s_*X-c*Y],[0,0,1]])
    def blit(cv,a,mat,al,mode='over'):
        P=np.diag([k*ss,k*ss,1.])@mat; P=P[:2].copy(); P[:,2]+=(P[:,:2]@[.5,.5])-.5
        sc=math.hypot(P[0,0],P[1,0]); o=cv2.warpAffine(a,P,(W*k,W*k),flags=cv2.INTER_NEAREST if abs(sc-round(sc))<1e-6 and abs(P[1,0])<1e-9 and sc>=1 and all(abs(P[i,2]-round(P[i,2]))<1e-6 or sc==2 for i in(0,1)) else cv2.INTER_LINEAR); o=cv2.resize(o,(W,W),interpolation=cv2.INTER_AREA)*al
        cv[:]=cv*(1-o[...,3:])+o
    def attrs(e):
        A={n:float(e.get(n,v)) for n,v in dict(x=0,y=0,width=0,height=0,angle=0,alpha=255,pivotX=.5,pivotY=.5).items()}
        for q in e.findall('Transform'): A[q.get('target')]=float(ev(q.get('value')))
        g=e.find('Gyro')
        if g is not None: A['x']+=ev(g.get('x','0')); A['y']+=ev(g.get('y','0'))
        for q in e.findall('Variant'):
            if ambient: A[q.get('target')]=float(ev(q.get('value')))
        return A
    def children(cv,e,mat,al):
        kids=[c for c in e if c.tag not in('Variant','Gyro','Transform','Metadata','Launch')]; masks=[c for c in kids if c.get('renderMode')=='MASK']
        if not masks: [draw(cv,c,mat,al) for c in kids]; return
        off=np.zeros_like(cv); msk=np.zeros_like(cv); [draw(off,c,mat,1.) for c in kids if c not in masks]; [draw(msk,c,mat,1.) for c in masks]; off*=msk[...,3:]*al; cv[:]=cv*(1-off[...,3:])+off
    def draw(cv,e,mat,al):
        t=e.tag
        if t=='Condition':
            X={q.get('name'):ev(q.text) for q in e.find('Expressions')}
            for q in e.findall('Compare'):
                if X[q.get('expression')]: return draw(cv,q[0],mat,al)
            return draw(cv,e.find('Default')[0],mat,al) if e.find('Default') is not None else None
        A=attrs(e); al=al*max(0,min(255,A['alpha']))/255
        if al<=0: return
        w,hh=A['width'],A['height']; mat=mat@tr(A['x'],A['y'])@rot(A['angle'],w*A['pivotX'],hh*A['pivotY']); fit=lambda a:np.diag([w/a.shape[1],hh/a.shape[0],1.])
        if t=='Group': children(cv,e,mat,al)
        elif t=='AnalogClock':
            for c in e:
                if c.tag=='Variant': continue
                B=attrs(c); a=load(c.get('resource')); ang={'HourHand':(h%12+m/60+s/3600)*30,'MinuteHand':(m+(0 if ambient else s)/60)*6,'SecondHand':s*6}[c.tag]
                blit(cv,a,mat@tr(B['x'],B['y'])@rot(ang,B['width']*B['pivotX'],B['height']*B['pivotY'])@np.diag([B['width']/a.shape[1],B['height']/a.shape[0],1.]),al)
        elif t=='PartImage': a=load(e.find('Image').get('resource')); blit(cv,a,mat@fit(a),al)
        elif t=='PartAnimatedImage':
            im=e.find('SequenceImages').findall('Image'); rep=e.find('AnimationController').get('repeat')=='TRUE'; i=int(((h*60+m)*60+s)*float(e.find('SequenceImages').get('frameRate')))%len(im) if rep else int(wake)
            if 0<=i<len(im): a=load(im[i].get('resource')); blit(cv,a,mat@fit(a),al)
        elif t=='PartDraw' and e.find('Launch') is not None: pass
        elif t=='PartDraw':
            for a_ in e.findall('Arc'):
                B=dict(startAngle=float(a_.get('startAngle')),endAngle=float(a_.get('endAngle'))); [B.__setitem__(q.get('target'),ev(q.get('value'))) for q in a_.findall('Transform')]; st=a_.find('Stroke'); th=float(st.get('thickness')); z=4
                y,x=(np.mgrid[0:int(hh*z),0:int(w*z)]+.5)/z; x=x-float(a_.get('centerX')); y=y-float(a_.get('centerY')); r=float(a_.get('width'))/2; d=np.abs(np.hypot(x,y)-r); ang=np.degrees(np.arctan2(x,-y))%360; a0,a1=B['startAngle'],B['endAngle']; ins=((ang-a0)%360)<=(a1-a0)
                for q in(a0,a1): d=np.where(ins,d,np.minimum(np.where(ins,d,1e9),np.hypot(x-r*math.sin(math.radians(q)),y+r*math.cos(math.radians(q)))))  if st.get('cap')=='ROUND' and a1>a0 else np.where(ins,d,1e9)
                if a1<=a0: continue
                # round caps: distance to the nearer end
                if st.get('cap')=='ROUND': e0=[np.hypot(x-r*math.sin(math.radians(q)),y+r*math.cos(math.radians(q))) for q in(a0,a1)]; d=np.where(ins,np.abs(np.hypot(x,y)-r),np.minimum(*e0))
                cvr=np.clip((th/2-d)*z+.5,0,1).astype(np.float32); c=st.get('color'); ca=int(c[1:3],16)/255; rgb=[int(c[i:i+2],16)/255 for i in(3,5,7)]; o=np.dstack([cvr*ca*v for v in rgb]+[cvr*ca]).astype(np.float32); blit(cv,o,mat@np.diag([1/z,1/z,1.]),al)
        elif t=='PartText':
            Tx=e.find('Text'); F=Tx.find('Font'); z=8; tp=next(F.iter('Template')); s_=tp.text.replace('%s',str(ev(tp.find('Parameter').get('expression')))); ft=ImageFont.truetype(f"{R}/res/font/{F.get('family')}.ttf",float(F.get('size'))*z); im=Image.new('L',(int(w*z),int(hh*z))); dr=ImageDraw.Draw(im)
            if dr.textlength(s_,font=ft)>w*z: print('TEXT OVERFLOW',e.get('name'),s_)
            dr.text((w*z/2,hh*z/2),s_,font=ft,fill=255,anchor='mm'); g=np.asarray(im.resize((int(w*4),int(hh*4)),Image.BOX)).astype(np.float32)/255; c=F.get('color'); rgb=[int(c[i:i+2],16)/255 for i in(3,5,7)]; blit(cv,np.dstack([g*v for v in rgb]+[g]).astype(np.float32),mat@np.diag([.25,.25,1.]),al)
        else: raise SystemExit('unhandled element '+t)
    cv=np.zeros((W,W,4),np.float32); cv[...,3]=1; [draw(cv,e,I,1.) for e in root.find('Scene')]
    yy,xx=np.mgrid[0:W,0:W]+.5-W/2; return np.clip(cv[...,:3]*np.clip(W/2-np.hypot(xx,yy)+.5,0,1)[...,None],0,1)
if __name__=='__main__':
    kw={}; [kw.__setitem__(*a.split('=')) for a in sys.argv[2:] if '=' in a]; kw={k:(v if k in('time','date') else float(v)) for k,v in kw.items()}
    Image.fromarray((render('ambient' in sys.argv[2:],**kw)*255+.5).astype(np.uint8)).save(sys.argv[1])
