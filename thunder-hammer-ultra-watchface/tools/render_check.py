"""Draws res/raw/watchface.xml from scratch (own small interpreter of the format), so the face can be checked without a watch.
usage: render_check.py out.png [ambient] [key=value ...]   keys: date=YYYY-MM-DD time=HH:MM:SS.s film=seconds since the tap, ss=1-3"""
import sys,os,re,math,functools,datetime as DT,xml.etree.ElementTree as ET
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CACHE={}; N=480
FN=dict(clamp=lambda v,a,b:max(a,min(b,v)),floor=math.floor,ceil=math.ceil,abs=abs,sin=math.sin,cos=math.cos,rad=math.radians,fract=lambda v:v-math.floor(v))
def light(im): a=np.asarray(im.convert('RGBA')).astype(np.float32)/255; a=a.copy(); a[...,:3]*=a[...,3:]; return a
def load(n):
    if n not in CACHE: CACHE[n]=light(Image.open(f'{R}/res/drawable-nodpi/{n}.webp'))
    return CACHE[n]
def film(n,t):
    """the picture of a moving picture that is seen t seconds after the tap; before and after the film it is the first one"""
    im=Image.open(f'{R}/res/drawable-nodpi/{n}.webp'); i=0
    if t is not None and t>=0:
        if ('long',n) not in CACHE: L=[]; [(im.seek(k),im.load(),L.append(im.info['duration'])) for k in range(im.n_frames)]; CACHE['long',n]=np.cumsum(L)/1000
        e=CACHE['long',n]; i=int(np.searchsorted(e,t,'right')); i=0 if i>=im.n_frames else i
    im.seek(i); return light(im)
def render(ambient=False,date='2027-01-01',time='10:09:36',film_=None,ss=1,h24=False):
    h,m,s=[float(x) for x in time.split(':')]; d=DT.date(*[int(v) for v in date.split('-')]); SRC=dict(DAY=d.day,DAY_OF_WEEK_S=d.strftime('%a'),MONTH_S=d.strftime('%b'),HOUR_0_23=int(h),HOUR_0_11=int(h)%12,MINUTE=int(m),SECOND_MILLISECOND=s); ss=int(ss); W=N*ss; k=2
    ev=functools.lru_cache(None)(lambda e:eval(re.sub(r'\[([A-Z_0-9]+)\]',lambda q:repr(SRC[q[1]]),e),{'__builtins__':{}},FN)); root=ET.parse(f'{R}/res/raw/watchface.xml').getroot(); I=np.eye(3)
    tr=lambda x,y:np.array([[1,0,x],[0,1,y],[0,0,1.]])
    def rot(a,X,Y): c,s_=math.cos(math.radians(a)),math.sin(math.radians(a)); return np.array([[c,-s_,X-c*X+s_*Y],[s_,c,Y-s_*X-c*Y],[0,0,1]])
    def blit(cv,a,mat,al):
        """like the watch: straight to the glass, with the four nearest points mixed"""
        P=np.diag([ss,ss,1.])@mat; P=P[:2].copy(); P[:,2]+=(P[:,:2]@[.5,.5])-.5; z=math.hypot(P[0,0],P[1,0])
        if z<.6: a=cv2.resize(a,(a.shape[1]//2,a.shape[0]//2),interpolation=cv2.INTER_AREA); P=(np.diag([ss,ss,1.])@mat@np.diag([2,2,1.]))[:2].copy(); P[:,2]+=(P[:,:2]@[.5,.5])-.5
        o=cv2.warpAffine(a,P,(W,W),flags=cv2.INTER_LINEAR)*al; cv[:]=cv*(1-o[...,3:])+o
    def attrs(e):
        A={n:float(e.get(n,v)) for n,v in dict(x=0,y=0,width=0,height=0,angle=0,alpha=255,pivotX=.5,pivotY=.5).items()}
        for q in e.findall('Transform'): A[q.get('target')]=float(ev(q.get('value')))
        for q in e.findall('Variant'):
            if ambient: A[q.get('target')]=float(ev(q.get('value')))
        return A
    def words(cv,s_,F,w,hh,mat,al,name):
        z=8; ft=ImageFont.truetype(f"{R}/res/font/{F.get('family')}.ttf",float(F.get('size'))*z); sp=float(F.get('letterSpacing','0'))*float(F.get('size'))*z; im=Image.new('L',(int(w*z),int(hh*z))); dr=ImageDraw.Draw(im); wide=sum(ft.getlength(c)+sp for c in s_)
        if wide>w*z: print('TEXT OVERFLOW',name,s_)
        x=(w*z-wide)/2; up,down=ft.getmetrics()
        for c in s_: dr.text((x+sp/2,hh*z/2-(up+down)/2),c,font=ft,fill=255); x+=ft.getlength(c)+sp
        g=np.asarray(im.resize((int(w*2),int(hh*2)),Image.BOX)).astype(np.float32)/255; c=F.get('color'); g*=int(c[1:3],16)/255; rgb=[int(c[i:i+2],16)/255 for i in(3,5,7)]; blit(cv,np.dstack([g*v for v in rgb]+[g]).astype(np.float32),mat@np.diag([.5,.5,1.]),al)
    def draw(cv,e,mat,al):
        t=e.tag; A=attrs(e); al=al*max(0,min(255,A['alpha']))/255
        if al<=0 or t in('Variant','Transform'): return
        w,hh=A['width'],A['height']; mat=mat@tr(A['x'],A['y'])@rot(A['angle'],w*A['pivotX'],hh*A['pivotY']); fit=lambda a:np.diag([w/a.shape[1],hh/a.shape[0],1.])
        if t=='Group': [draw(cv,c,mat,al) for c in e]
        elif t=='AnalogClock':
            for c in e: B=attrs(c); a=load(c.get('resource')); ang={'HourHand':(h%12+m/60)*30,'MinuteHand':m*6}[c.tag]; blit(cv,a,mat@tr(B['x'],B['y'])@rot(ang,B['width']*B['pivotX'],B['height']*B['pivotY'])@np.diag([B['width']/a.shape[1],B['height']/a.shape[0],1.]),al)
        elif t=='DigitalClock': q=e.find('TimeText'); words(cv,f'{int(h) if h24 else (int(h)+11)%12+1:02d}:{int(m):02d}',q.find('Font'),w,hh,mat,al,'time')
        elif t=='PartImage': a=load(e.find('Image').get('resource')); blit(cv,a,mat@fit(a),al)
        elif t=='PartAnimatedImage': a=film(e.find('AnimatedImage').get('resource'),film_); blit(cv,a,mat@fit(a),al)
        elif t=='PartText': F=e.find('Text').find('Font'); u=F.find('Upper'); tp=next(F.iter('Template')); s_=tp.text%tuple(ev(p.get('expression')) for p in tp.findall('Parameter')); words(cv,s_.upper() if u is not None else s_,F,w,hh,mat,al,e.get('name'))
        else: raise SystemExit('unhandled element '+t)
    cv=np.zeros((W,W,4),np.float32); cv[...,3]=1; [draw(cv,e,I,1.) for e in root.find('Scene')]
    yy,xx=np.mgrid[0:W,0:W]+.5-W/2; return np.clip(cv[...,:3]*np.clip(W/2-np.hypot(xx,yy)+.5,0,1)[...,None],0,1)
def picture(**k): return Image.fromarray((render(**k)*255+.5).astype(np.uint8))
if __name__=='__main__':
    kw={}; [kw.__setitem__(*a.split('=')) for a in sys.argv[2:] if '=' in a]; kw={('film_' if k=='film' else k):(v if k in('time','date') else float(v)) for k,v in kw.items()}; picture(ambient='ambient' in sys.argv[2:],**kw).save(sys.argv[1])
