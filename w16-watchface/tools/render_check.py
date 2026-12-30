"""Draws res/raw/watchface.xml from scratch (own small interpreter of the format) so the package can be checked without a watch.
usage: render_check.py out.png [ambient] [key=value ...]   keys: time=HH:MM:SS frame=N tap=N steps=N goal=N battery=N ax=deg ay=deg day=30 dow=Wed"""
import sys,os,re,math,xml.etree.ElementTree as ET
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def render(ambient=False,time='10:09:36',frame=0,tap=None,steps=6482,goal=10000,battery=82,ax=0,ay=0,day=30,dow='Wed',ss=1,root=None):
    h,m,s=[float(x) for x in time.split(':')]; SRC=dict(STEP_COUNT=steps,STEP_GOAL=goal,BATTERY_PERCENT=battery,ACCELEROMETER_ANGLE_X=ax,ACCELEROMETER_ANGLE_Y=ay,DAY=day,DAY_OF_WEEK_S=dow)
    def ev(e):
        e=re.sub(r'\[([A-Z_0-9]+)\]',lambda q:repr(SRC[q[1]]),e); return eval(e,{'__builtins__':{}},dict(clamp=lambda v,a,b:max(a,min(b,v)),numberFormat=lambda f,v:{'#,##0':f'{int(v):,}'}[f]))
    root=root or ET.parse(f'{R}/res/raw/watchface.xml').getroot(); W=450*ss; cv=np.zeros((W,W,3),np.float32); cache={}
    def load(n):
        if n not in cache:
            p=next(p for p in(f'{R}/res/drawable-nodpi/{n}.webp',f'{R}/res/drawable-nodpi/{n}.png') if os.path.exists(p)); a=np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)/255; a=a.copy(); a[...,:3]*=a[...,3:]; cache[n]=a
        return cache[n]
    def blit(a,M,al):
        """draw premultiplied a with 2x3 matrix M (source px -> 450 canvas)"""
        k=3; D=np.diag([k*ss,k*ss,1.]) ; P=(D@np.vstack([M,[0,0,1]]))[:2]; P=P.copy(); P[:,2]+=(P[:,:2]@[.5,.5])-.5
        o=cv2.warpAffine(a,P,(W*k,W*k),flags=cv2.INTER_LINEAR); o=cv2.resize(o,(W,W),interpolation=cv2.INTER_AREA)*al; nonlocal cv; cv=cv*(1-o[...,3:])+o[...,:3]
    def place(a,x,y,w,h,ang,px,py): 
        c,s_=math.cos(math.radians(ang)),math.sin(math.radians(ang)); sx,sy=w/a.shape[1],h/a.shape[0]; X,Y=w*px,h*py
        return np.array([[c*sx,-s_*sy,x+X-c*X+s_*Y],[s_*sx,c*sy,y+Y-s_*X-c*Y]])
    def alpha(e):
        v=float(e.get('alpha',255))
        for q in e.findall('Variant'):
            if ambient and q.get('target')=='alpha': v=ev(q.get('value'))
        return v/255
    def draw(e,ox,oy,al):
        t=e.tag
        if t in('Metadata','Variant','Gyro','Transform'): return
        al=al*alpha(e); g=e.find('Gyro'); G=lambda k:float(e.get(k,0)); 
        if al<=0: return
        dx=ev(g.get('x','0')) if g is not None else 0; dy=ev(g.get('y','0')) if g is not None else 0; x,y,w,hh=ox+G('x')+dx,oy+G('y')+dy,G('width'),G('height')
        if t=='Group' or t=='AnalogClock':
            for c in e:
                if t=='Group': draw(c,x,y,al)
                elif c.tag!='Variant':
                    ang={'HourHand':(h%12+m/60+s/3600)*30,'MinuteHand':(m+s/60)*6,'SecondHand':s*6}[c.tag]; a=load(c.get('resource')); q=lambda k,d=0:float(c.get(k,d))
                    blit(a,place(a,x+q('x'),y+q('y'),q('width'),q('height'),ang,q('pivotX',.5),q('pivotY',.5)),al)
        elif t=='PartImage':
            a=load(e.find('Image').get('resource')); ang=G('angle')
            for q in e.findall('Transform'): ang=ev(q.get('value')) if q.get('target')=='angle' else ang
            blit(a,place(a,x,y,w,hh,ang,float(e.get('pivotX',.5)),float(e.get('pivotY',.5))),al)
        elif t=='PartAnimatedImage':
            im=e.find('SequenceImages').findall('Image'); ctl=e.find('AnimationController'); i=(int(frame)%len(im)) if ctl.get('play')=='ON_VISIBLE' else (min(int(tap),len(im)-1) if tap is not None else 0)
            a=load(im[i].get('resource')); blit(a,place(a,x,y,w,hh,0,.5,.5),al)
        elif t=='PartDraw':
            A=e.find('Arc'); st=A.find('Stroke'); k=8; en=float(A.get('endAngle'))
            for q in A.findall('Transform'): en=ev(q.get('value'))
            im=Image.new('L',(int(w*k),int(hh*k))); r=(float(A.get('width'))+float(st.get('thickness')))/2*k; cx,cy=float(A.get('centerX'))*k,float(A.get('centerY'))*k
            if en>float(A.get('startAngle')): ImageDraw.Draw(im).arc([cx-r,cy-r,cx+r,cy+r],float(A.get('startAngle'))-90,en-90,fill=255,width=round(float(st.get('thickness'))*k))
            al_=np.asarray(im.resize((int(w*2),int(hh*2)),Image.LANCZOS)).astype(np.float32)/255; c=[int(st.get('color')[i:i+2],16)/255 for i in(3,5,7)]; a=np.dstack([al_*c[0],al_*c[1],al_*c[2],al_]); blit(a,place(a,x,y,w,hh,0,.5,.5),al)
        elif t=='PartText':
            T=e.find('Text'); F=T.find('Font'); k=4; tp=next(F.iter('Template')); s_=tp.text.replace('%s',str(ev(tp.find('Parameter').get('expression')))); s_=s_.upper() if F.find('Upper') is not None else s_
            ft=ImageFont.truetype(f"{R}/res/font/{F.get('family')}.ttf",float(F.get('size'))*k); im=Image.new('L',(int(w*k),int(hh*k))); d=ImageDraw.Draw(im); an=T.get('align')
            if d.textlength(s_,font=ft)>w*k: print('TEXT OVERFLOW',e.get('name'),s_)
            d.text(({'START':0,'CENTER':w*k/2,'END':w*k}[an],hh*k/2),s_,font=ft,fill=255,anchor={'START':'lm','CENTER':'mm','END':'rm'}[an]); al_=np.asarray(im).astype(np.float32)/255
            c=[int(F.get('color')[i:i+2],16)/255 for i in(3,5,7)]; a=np.dstack([al_*c[0],al_*c[1],al_*c[2],al_]); a=cv2.resize(a,(int(w*2),int(hh*2)),interpolation=cv2.INTER_AREA); blit(a,place(a,x,y,w,hh,0,.5,.5),al)
        else: raise SystemExit('unhandled element '+t)
    for e in root.find('Scene'): draw(e,0,0,1)
    yy,xx=np.mgrid[0:W,0:W]+.5-W/2; cv*=np.clip(W/2-np.hypot(xx,yy)+.5,0,1)[...,None]; return np.clip(cv,0,1)
if __name__=='__main__':
    kw={}; [kw.__setitem__(*a.split('=')) for a in sys.argv[2:] if '=' in a]; kw={k:(v if k in('time','dow') else float(v)) for k,v in kw.items()}
    Image.fromarray((render('ambient' in sys.argv[2:],**kw)*255+.5).astype(np.uint8)).save(sys.argv[1])
