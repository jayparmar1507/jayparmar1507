import cv2,numpy as np,math,os,sys
from PIL import Image,ImageDraw,ImageFont
S=860;C=430.0;U=43.0
cv2.setNumThreads(1)
def load(n,pre=True):
    a=np.asarray(Image.open(f'out/{n}.png').convert('RGBA')).astype(np.float32)/255
    if pre: a=a.copy(); a[...,:3]*=a[...,3:]
    return a
def over(dst,src,op=1.0,x=0,y=0):
    h,w=src.shape[:2]; d=dst[y:y+h,x:x+w]; s=src*op if op!=1 else src
    d*=1-s[...,3:4]; d+=s[...,:d.shape[2]]
def shift(a,dx,dy):
    if abs(dx)<1e-3 and abs(dy)<1e-3: return a
    return cv2.warpAffine(a,np.float32([[1,0,dx],[0,1,dy]]),(a.shape[1],a.shape[0]),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def rot2(a2,deg,dx=0,dy=0):
    """rotate a 2x sprite clockwise about its centre, return 1x"""
    n=a2.shape[0]; M=cv2.getRotationMatrix2D((n/2-.5,n/2-.5),-deg,1); M[0,2]+=2*dx; M[1,2]+=2*dy
    r=cv2.warpAffine(a2,M,(n,n),flags=cv2.INTER_CUBIC); return np.clip(cv2.resize(r,(n//2,n//2),interpolation=cv2.INTER_AREA),0,1)
F=lambda w,s: ImageFont.truetype(f'fonts/f{w}.ttf',s)
def hot(a):
    """deepen the combustion orange (only where the light itself is warm) and let it glow"""
    w=np.clip((a[...,0]-a[...,2]-.05)*3.2,0,1)[...,None]; l=a.max(-1,keepdims=True)
    t=np.concatenate([l*1.08,l*(.36+.34*l**2),l*(.05+.22*l**3)],-1); b=a*(1-w*.8)+t*w*.8
    g=cv2.GaussianBlur((t*w).astype(np.float32),(0,0),11)*.75; return np.clip(b+g*(1-np.clip(b,0,1)),0,1).astype(np.float32)
class Face:
    def __init__(s,idle='out/idle',rev='out/rev'):
        s.idle=[cv2.imread(f'{idle}/f{i:03d}.png')[...,::-1].astype(np.float32)/255 if os.path.exists(f'{idle}/f{i:03d}.png') else None for i in range(60)]
        s.rev=[cv2.imread(f'{rev}/f{i:03d}.png')[...,::-1].astype(np.float32)/255 if os.path.exists(f'{rev}/f{i:03d}.png') else None for i in range(54)]
        s.bez=load('L_bezel');s.h=load('L_hour');s.m=load('L_min');s.cap=cv2.resize(load('L_cap'),(86,86),interpolation=cv2.INTER_AREA);s.nd=load('L_needle');s.date=load('L_date')
        s.aod=load('L_aod')[...,:3]
        yy,xx=np.mgrid[0:S,0:S].astype(np.float32); xx+=.5-C; yy+=.5-C; r=np.hypot(xx,yy)
        s.disc=np.clip(C-r,0,1)[...,None]
        # seconds comet pointing at 12
        th=np.degrees(np.arctan2(xx,-yy)); tail=np.where(th<=0,np.exp(th/9.5),np.exp(-(th/.5)**2)); R=9.33*U
        a=np.clip(np.exp(-((r-R)/2.0)**2)*tail+.30*np.exp(-((r-R)/6.5)**2)*tail,0,1)
        hd=np.hypot(xx,yy+R); core=np.exp(-(hd/3.6)**2); a=np.clip(a+core+.45*np.exp(-(hd/11)**2),0,1)
        col=np.stack([.20+.75*core,.52+.45*core,np.ones_like(a)],-1); s.sec=np.dstack([col*a[...,None],a])
        # rev overlay mask
        mx,my=np.meshgrid(np.arange(370)+245+.5-C,np.arange(284)+503+.5-C); m=((abs(mx)<3.66*U)&(my>2.26*U)&(my<7.92*U)).astype(np.float32)
        for sg in(-1,1): m[np.hypot(mx-sg*5.7*U,my-3.1*U)<2.62*U]=0
        s.rm=cv2.GaussianBlur(m,(0,0),2.2)[...,None]
        g=xx*.80+yy*.60; s.glare=(g,r)
        # contact shadow under the bezel
        s.vig=(1-.55*np.clip((r-8.2*U)/(.85*U),0,1)**2)[...,None]
    def sub(s,f,side,val,label,ox,oy):
        cx,cy=C+side*6.28*U+ox,C-1.18*U+oy; k=4; n=150; im=Image.new('RGBA',(n*k,n*k),(0,0,0,0)); d=ImageDraw.Draw(im); c=n*k/2; R=1.445*U*k
        fx,fy=cx-n/2,cy-n/2; ix,iy=int(math.floor(fx)),int(math.floor(fy)); c0=(c+(fx-ix)*k,c+(fy-iy)*k)
        d.arc([c0[0]-R,c0[1]-R,c0[0]+R,c0[1]+R],135,135+270*val,fill=(52,140,255,255),width=int(3.6*k))
        d.text((c0[0],c0[1]+43*k),label,font=F(600,25*k if len(label)<4 else 23*k),fill=(236,241,248,255),anchor='mm')
        q=lambda pts,col:d.polygon([(c0[0]+x*k,c0[1]+(y-26)*k) for x,y in pts],fill=col)
        if side>0: q([(2,-10),(-6,2),(-1,2),(-2,10),(6,-2),(1,-2)],(150,190,255,255))
        else:
            for sx,sy in((-4.5,2.5),(4.5,-2.5)):
                for (ax,ay,rx,ry) in((0,-3,3.1,4.6),(0,5,2.3,2.5)): d.ellipse([c0[0]+(sx+ax-rx)*k,c0[1]+(sy+ay-ry-26)*k,c0[0]+(sx+ax+rx)*k,c0[1]+(sy+ay+ry-26)*k],fill=(150,190,255,255))
        a=np.asarray(im.resize((n,n),Image.LANCZOS)).astype(np.float32)/255; a=a.copy(); a[...,:3]*=a[...,3:]; over(f,a,1,ix,iy)
        nn=s.nd.shape[0]; M=cv2.getRotationMatrix2D((nn/2-.5,nn/2-.5),-(-135+270*val),1/3); M[0,2]+=cx-(nn/2); M[1,2]+=cy-(nn/2)
        # shadow + needle, supersampled
        M2=M.copy()*2; M2[:,2]+=.5; r=np.clip(cv2.resize(cv2.warpAffine(s.nd,M2,(S*2,S*2),flags=cv2.INTER_AREA),(S,S),interpolation=cv2.INTER_AREA),0,1)
        sh=np.zeros_like(r); sh[...,3]=cv2.GaussianBlur(shift(r[...,3],3,4),(0,0),2.2)*.6; over(f,sh); over(f,r)
    def active(s,i,hms,steps=(.65,'6,482'),bat=(.82,'82'),tilt=(0,0),rev=None,revmix=1,date='WED 30'):
        tx,ty=tilt; f=s.idle[int(i)%60].copy()
        if rev is not None and revmix>0:
            m=s.rm*revmix; q=f[503-22:503-22+284,245-22:245-22+370]; q*=1-m; q+=hot(s.rev[rev])*m
        full=np.zeros((S,S,3),np.float32); full[22:22+816,22:22+816]=f
        ox,oy=tx*5,ty*5; f=shift(full,ox,oy)
        d=s.date if ox==oy==0 else shift(s.date,ox*.8,oy*.8)
        over(f,d)
        im=Image.new('RGBA',(260,120),(0,0,0,0)); dr=ImageDraw.Draw(im); dr.text((130+ox*3.2,60+oy*3.2),date,font=F(600,88),fill=(236,241,248,255),anchor='mm'); a=np.asarray(im.resize((65*1,30),Image.LANCZOS)).astype(np.float32)/255
        im=Image.new('RGBA',(400,120),(0,0,0,0)); dr=ImageDraw.Draw(im); w1,w2=date.split(); F1=F(600,96)
        tw=dr.textlength(w1,font=F1)+26+dr.textlength(w2,font=F1); x0=200-tw/2+ox*3.2
        dr.text((x0,60+oy*3.2),w1,font=F1,fill=(236,241,248,255),anchor='lm'); dr.text((x0+tw,60+oy*3.2),w2,font=F1,fill=(92,164,255,255),anchor='rm')
        a=np.asarray(im.resize((100,30),Image.LANCZOS)).astype(np.float32)/255; a=a.copy(); a[...,:3]*=a[...,3:]; over(f,a,1,380,int(430+8.36*U)-15)
        f*=s.vig
        s.sub(f,-1,*steps,ox*.8,oy*.8); s.sub(f,1,*bat,ox*.8,oy*.8)
        over(f,s.bez)
        h,m,sec=hms; am=(m+sec/60)*6; ah=((h%12)+(m+sec/60)/60)*30; hx,hy=-tx*2.2,-ty*2.2
        M=cv2.getRotationMatrix2D((C-.5,C-.5),-sec*6,1); over(f,np.clip(cv2.warpAffine(s.sec,M,(S,S),flags=cv2.INTER_LINEAR),0,1))
        for sp,a_,dx,dy,sg,op in((s.h,ah,5,8,4.5,.62),(s.m,am,8,12,7,.52)):
            r=rot2(sp,a_,hx,hy); sh=np.zeros_like(r); sh[...,3]=cv2.GaussianBlur(shift(r[...,3],dx+tx*6,dy+ty*6),(0,0),sg)*op; over(f,sh); over(f,r)
        over(f,shift(s.cap,hx,hy),1,387,387)
        g,r=s.glare; gl=np.exp(-((g+190-tx*260-ty*120)/95)**2)*.050+np.exp(-((g+345-tx*260-ty*120)/26)**2)*.030; f+= (1-f)*gl[...,None]
        return np.clip(f,0,1)*s.disc
    def ambient(s,hms):
        h,m,sec=hms; f=s.aod.copy()
        for sp,a_ in((s.h,((h%12)+m/60)*30),(s.m,m*6)):
            r=rot2(sp,a_); k=r.copy(); k[...,:3]*=.60; over(f,k)
        k=s.cap.copy(); k[...,:3]*=.3; over(f,k,1,387,387)
        return np.clip(f,0,1)*s.disc
def finish(a):
    """light print grade: a little contrast, bloom on the brightest metal"""
    l=a.mean(-1,keepdims=True); k=np.clip(l,0,1); g=.5*(1-np.cos(np.pi*k)); g=g**1.06; t=.55*g+.45*k**1.12      # S-curve on luminance, hue kept
    a=a*(t/np.maximum(l,1e-4)); m=a.mean(-1,keepdims=True); a=np.clip(m+(a-m)*1.12,0,1.2)
    b=cv2.GaussianBlur(np.clip(a-.80,0,1),(0,0),8)*.7; return np.clip(a+b*(1-np.clip(a,0,1)),0,1)
if __name__=='__main__':
    fc=Face(); i=next(k for k in range(60) if fc.idle[k] is not None)
    case=np.asarray(Image.open('out/L_case.png').convert('RGB')).astype(np.float32)/255
    out=[]
    for f in(fc.active(i,(10,9,36)),fc.ambient((10,9,36))):
        c=case.copy(); q=c[245:245+S,110:110+S]; q*=1-fc.disc; q+=finish(f)*fc.disc; out.append(c)
    print('AOD mean luminance',float(out[1][245:1105,110:970].mean()), 'lit>10%',float((fc.ambient((10,9,36)).max(-1)>.1).mean()))
    Image.fromarray((np.clip(np.hstack(out),0,1)*255).astype(np.uint8)).save('out/c.png')
