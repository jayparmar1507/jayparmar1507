import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import sys,math,numpy as np,cv2; from PIL import Image,ImageDraw,ImageFont
import moon as MO
cv2.setNumThreads(1); S=860;C=430.;U=430/8.70;TAU=2*math.pi;PH=.718
def ex(n):
    import OpenEXR
    with OpenEXR.File(f'out/{n}.exr') as q:
        c=q.channels(); k=next(k for k in c if k.endswith('RGBA') or k.endswith('RGB')); a=np.asarray(c[k].pixels).astype(np.float32)
    return np.nan_to_num(a if a.shape[-1]==4 else np.dstack([a,np.ones(a.shape[:2],np.float32)]))
F_=lambda w,s: ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts',f'f{w}.ttf'),s)
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
STRAP=np.array([.470,.700,1.],np.float32)                                     # hue of the owner's watch, measured from the photo (about #7B8BA4)
DEEP=np.array([.165,.430,1.],np.float32)                                      # the same hue in shadow, as under lacquer
def tone(x):
    """film curve on the brightest channel; every blue is moved onto the watch's own slate-sapphire hue"""
    x=np.maximum(x,0)*1.12; m=x.max(-1,keepdims=True); R,B=x[...,:1],x[...,2:]; isb=ss(0,.10,(B-np.maximum(R,x[...,1:2]*.9))/np.maximum(m,1e-5)); s=np.clip((B-R)/np.maximum(B,1e-5)/.94,0,1)
    t=1-np.exp(-1.55*np.maximum(m*(1-.30*s*isb)-.0025,0)); t=t**1.10; c=x/np.maximum(m,1e-5); T=DEEP+(STRAP-DEEP)*ss(.03,.42,t); cb=1-s*(1-T); c=c*(1-isb)+cb*isb
    w=ss(.72,1.0,t)*.45*ss(.05,.45,c[...,2:]); c=c*(1-w)+w; o=np.clip(c*t,0,1)
    return np.where(o<.0031308,12.92*o,1.055*o**(1/2.4)-.055).astype(np.float32)
def bloom(x,k=.10):
    h=np.clip(x-1.0,0,6); s=cv2.resize(h,(S//2,S//2),interpolation=cv2.INTER_AREA); b=.6*cv2.GaussianBlur(s,(0,0),3)+.4*cv2.GaussianBlur(s,(0,0),12); return x+k*cv2.resize(b,(x.shape[1],x.shape[0]),interpolation=cv2.INTER_LINEAR)
def rotc(a,deg,interp=cv2.INTER_CUBIC):
    if abs(deg)<1e-6: return a
    n=a.shape[0]; return cv2.warpAffine(a,cv2.getRotationMatrix2D((n/2-.5,n/2-.5),-deg,1),(n,n),flags=interp)
def sprite(a2,deg,dx=0,dy=0):
    n=a2.shape[0]; M=cv2.getRotationMatrix2D((n/2-.5,n/2-.5),-deg,1); M[0,2]+=2*dx; M[1,2]+=2*dy; r=cv2.warpAffine(a2,M,(n,n),flags=cv2.INTER_LINEAR); return np.maximum(cv2.resize(r,(n//2,n//2),interpolation=cv2.INTER_AREA),0)
class Dial:
    def __init__(s):
        s.Ad,s.Cd=ex('A_dial')[...,:3],ex('C_dial')[...,:3]; s.B=[ex(f'B_{k:02d}')[...,:3] for k in range(15)]
        s.Af,s.Cf,s.Lf=[ex(n)[...,:3] for n in('A_full','C_full','L_full')]; s.M=np.clip(ex('M_furn')[...,3:],0,1); s.F=[ex(f'F_{k:02d}')[...,:3] for k in range(60)]
        s.H={k:ex('H_'+k) for k in('hour','min','sec')}; s.H['sec'][...,:3]=s.H['sec'][...,:3]*1.5+s.H['sec'][...,3:]*np.array([.22,.27,.34],np.float32)
        lum=lambda a:cv2.GaussianBlur(a.mean(-1),(0,0),2.0); s.sh=np.clip(lum(s.Af)/np.maximum(lum(s.Ad),1e-3),0,1)[...,None]; s.shc=np.clip(lum(s.Cf)/np.maximum(lum(s.Cd),1e-3),0,1)[...,None]
        yy,xx=np.mgrid[0:S,0:S].astype(np.float32); s.x=xx+.5-C; s.y=yy+.5-C; s.r=np.hypot(s.x,s.y); s.th=np.degrees(np.arctan2(s.x,-s.y))%360; s.disc=np.clip(C-s.r,0,1)[...,None]
        s.fade=(1-ss(6.5*U,7.72*U,s.r))[...,None]; s.rim=1-ss(6.9*U,8.1*U,s.r); s.out=(1-ss(8.46*U,8.64*U,s.r))[...,None]; hold=(.46+.54*ss(1.5*U,5.2*U,s.r))[...,None]*s.fade; s.Ad=s.Ad*hold; lA=s.Ad.mean(-1); s.tex=np.clip(lA/np.maximum(cv2.GaussianBlur(lA,(0,0),7),1e-4),0,2.4)
        tk=ss(.02,.09,np.maximum(s.Af,s.Lf).max(-1)); s.keep=(1-ss(7.55*U,7.80*U,s.r)*(1-tk))[...,None]
        s.stone=(ss(7.86*U,7.94*U,s.r)*(1-ss(8.52*U,8.58*U,s.r)))[...,None]; s.mc=(C,C+4.72*U*.991); s.mr=1.30*U*.985
        s.moon={}; rr=np.hypot(s.x,s.y-4.72*U*.991)/U; s.aper=(1-ss(1.60,1.64,rr))[...,None]; s.track=rr; s.ta=(np.degrees(np.arctan2(s.x,-(s.y-4.72*U*.991)))-180)%360
    def getmoon(s,p):
        k=round(p*240)%240
        if k not in s.moon: s.moon[k]=MO.shade(k/240,240)
        return s.moon[k]
    def putmoon(s,f,p,ox=0,oy=0,gain=1.):
        m=s.getmoon(p); R=s.mr; q=2*R/240; M=np.float32([[q,0,s.mc[0]+ox-R],[0,q,s.mc[1]+oy-R]]); x0,y0,w=int(s.mc[0]-75),int(s.mc[1]-75),150; k=3
        M2=M.copy(); M2[0,2]-=x0; M2[1,2]-=y0; M2=M2*k; a=cv2.resize(cv2.warpAffine(m,M2,(w*k,w*k),flags=cv2.INTER_AREA),(w,w),interpolation=cv2.INTER_AREA)*s.aper[y0:y0+w,x0:x0+w]; d=f[y0:y0+w,x0:x0+w]; d*=1-a[...,3:]; d+=a[...,:3]*gain
    def gauges(s,f,st,bt,k=1.):
        """two light arcs round the moon: steps climb the left side, battery the right"""
        a=s.ta; rad=np.exp(-((s.track-2.235)/.036)**2); gl=np.exp(-((s.track-2.235)/.13)**2)
        for v,ang in((st,a),(bt,360-a)):
            on=ss(21,22,ang)*(1-ss(22+136*v-.8,22+136*v+.8,ang)); rail=ss(21,22,ang)*(1-ss(158,159,ang)); f+=((rad*rail*.030)[...,None]*np.array([.4,.6,1.]) + ((rad*1.7+gl*.16)*on)[...,None]*np.array([.12,.42,1.]))*k
    def text(s,f,t,cx,cy,size,col,w=600):
        k=6; im=Image.new('L',(120*k,60*k)); ImageDraw.Draw(im).text(((60+cx-int(cx))*k,(30+cy-int(cy))*k),t,font=F_(w,size*k),fill=255,anchor='mm'); a=np.asarray(im.resize((120,60),Image.LANCZOS)).astype(np.float32)[...,None]/255; d=f[int(cy)-30:int(cy)+30,int(cx)-60:int(cx)+60]; d*=1-a; d+=a*np.array(col,np.float32)
    def active(s,t,hms,tilt=(0,0),phase=PH,st=.65,bt=.82,date='30',cor=1.,stud=1.,orb=1.,reveal=None,hands=1.):
        """t seconds of running time; hms seconds may be fractional"""
        h,m,sc=hms; tx,ty=tilt; deg=(sc*6)%360
        ph=(tx*21+ty*9)/3; n0=math.floor(ph); u=ph-n0; A=rotc(s.Ad,n0*3)*(1-u)+(rotc(s.Ad,(n0+1)*3)*u if u>1e-4 else 0)
        z=s.r/U; n=.86+.13*np.sin(np.radians(7*s.th)+t*.9+z*.8)+.11*np.sin(np.radians(13*s.th)-t*1.3+z*1.1)+.09*np.sin(np.radians(23*s.th)+t*1.9-z*.7)
        c_=cor*(1+.05*math.sin(t*TAU/4)); q3=deg/3; k3=math.floor(q3); sub=(q3-k3)*15; i0=int(sub)%15; w=sub-int(sub); b0=rotc(s.B[i0],k3*3); b1=rotc(s.B[(i0+1)%15],(k3+(1 if i0==14 else 0))*3); B=b0*(1-w)+b1*w
        d=(A*stud*s.sh+s.Cd*(c_*n)[...,None]*s.shc if np.ndim(n) else 0)+B*orb*s.sh*s.fade
        ray=np.clip(1+.55*(n-.86)/.33,.2,1.8); gl=np.where(z>1.60,np.exp(-np.clip(z-1.66,0,9)/.62)*.55*ray+np.exp(-np.clip(z-1.66,0,9)/1.7)*.10*ray,0)*(.35+.65*s.tex); d=d+(gl*c_)[...,None]*np.array([.05,.27,1.],np.float32)*s.sh
        j=deg/6; j0=int(j)%60; w=j-int(j); w=w*w*(3-2*w); Fo=s.F[j0]*(1-w)+s.F[(j0+1)%60]*w
        dd=np.abs((s.th-deg+180)%360-180); lit=np.exp(-(dd/3.2)**2)[...,None]*s.stone+.35*np.exp(-(np.where((deg-s.th)%360<180,(deg-s.th)%360,999)/14.))[...,None]*s.stone
        fu=s.Af*stud+s.Cf*c_+Fo*orb+s.Af*lit*2.6*orb; fu=fu*s.keep; f=(d*(1-s.M)+fu*s.M).astype(np.float32)
        s.putmoon(f,phase,tx*2.2,ty*2.2,1.05*stud); s.gauges(f,st,bt,stud); s.text(f,date,C+6.72*U,C+.5,34,(.80,.86,.95))
        if reveal is not None: f*=reveal
        am=(m+sc/60)*6; ah=((h%12)+(m+sc/60)/60)*30
        if hands>0:
            for k,a_,dx,dy,sg,op,p in(('hour',ah,4,7,4,.62,1.),('min',am,7,11,6,.55,1.5),('sec',deg,9,14,6,.40,2.0)):
                r=sprite(s.H[k],a_,-tx*p,-ty*p); shd=cv2.GaussianBlur(cv2.warpAffine(r[...,3],np.float32([[1,0,dx+tx*7],[0,1,dy+ty*7]]),(S,S)),(0,0),sg)*op*hands; f*=1-shd[...,None]; f=f*(1-r[...,3:]*hands)+r[...,:3]*hands*(.25+.75*stud)
            bx,by=C+6.93*U*1.026*math.sin(math.radians(deg))-tx*2,C-6.93*U*1.026*math.cos(math.radians(deg))-ty*2; e=np.hypot(s.x+C-.5-bx+.5,s.y+C-.5-by+.5); f+=((np.exp(-(e/5.0)**2)*3.2+np.exp(-(e/15)**2)*.55*s.rim+np.exp(-e/42)*.10*s.rim)*orb)[...,None]*np.array([.42,.68,1.])
        g=s.x*.80+s.y*.60-tx*260-ty*120; f+=(np.exp(-((g+210)/90)**2)*.0035+np.exp(-((g+350)/24)**2)*.0030)[...,None]*stud*s.fade
        return tone(bloom(f)*s.out)*s.disc
    def ambient(s,hms,phase=PH):
        h,m,sc=hms; five=np.exp(-((np.abs((s.th+15)%30-15))/2.2)**6)[...,None]; f=s.Lf*s.M*.42+s.Af*s.M*s.stone*five*.22; e=np.exp(-((s.r/U-1.665)/.030)**2)*.30+np.exp(-np.maximum(s.r/U-1.665,0)/.22)*(s.r/U>1.6)*.045; f=f+e[...,None]*np.array([.12,.42,1.])*(1-s.M*.6); f=f.astype(np.float32)
        s.putmoon(f,phase,gain=.30)
        for k,a_ in(('hour',((h%12)+m/60)*30),('min',m*6)): r=sprite(s.H[k],a_); f=f*(1-r[...,3:])+r[...,:3]*.26
        return tone(f)*s.disc
