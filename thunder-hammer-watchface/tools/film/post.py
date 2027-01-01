"""post.py indir outdir frames : lightning, dust, glow, colours, and the watch on top"""
import sys,os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; import cv2,numpy as np; cv2.setNumThreads(1); import path,act,pose,sand,hammer; from path import *; from noise import fbm; from scipy.ndimage import gaussian_filter as GF
G= __import__('os').environ['FILM']+'/'; OUT_=864; DIAL=800; BLUE=np.array([.36,.60,1.])
D=np.load(G+'cache_dust.npy')
def sprites(n=10,s=160):
    y,x=np.mgrid[-1:1:s*1j,-1:1:s*1j]; r=np.hypot(x,y); return [np.clip(np.exp(-(r/.52)**2)*(1+1.5*fbm(x*2.2+i*9,y*2.2,i*3.3,5,100+i))-.06,0,1)*np.clip((1-r)/.25,0,1) for i in range(n)]
SP=sprites()
class View:
    def __init__(s,t,w): s.p,s.M,s.ln=view(t); s.w=w; s.f=s.ln/36*w
    def __call__(s,P): q=(np.atleast_2d(P)-s.p)@s.M; d=-q[:,2]; e=np.maximum(d,1e-3); return np.stack([s.w/2+q[:,0]/e*s.f,s.w/2-q[:,1]/e*s.f],1),d
def crack(a,b,rs,rough=.18,lv=6):
    """a jagged way from a to b"""
    P=np.array([a,b],float); L=np.linalg.norm(P[1]-P[0])
    for i in range(lv): m=(P[1:]+P[:-1])/2+rs.normal(size=(len(P)-1,3))*L*rough*.5**i*.55; Q=np.empty((2*len(P)-1,3)); Q[::2]=P; Q[1::2]=m; P=Q
    return P
def draw(buf,V,P,z,w,br,bias=.10):
    """a glowing thread, hidden where something stands before it; w in metres"""
    q,d=V(P); ok=d>.05; h=buf.shape[0]; S=8
    for i in range(len(q)-1):
        if not (ok[i] and ok[i+1]): continue
        m=(q[i]+q[i+1])/2; x,y=int(m[0]),int(m[1])
        if 0<=x<h and 0<=y<h and z[y//SS,x//SS]<d[i]-bias: continue
        if max(abs(m[0]-h/2),abs(m[1]-h/2))>h: continue
        px=max(w*V.f/d[i],SS*.62 if br>.25 else 0.); k=min(px,1.); cv2.line(buf,tuple(int(v*S) for v in q[i]),tuple(int(v*S) for v in q[i+1]),float(br*k),max(int(round(px)),1),cv2.LINE_AA,3)
def tree(buf,V,P,z,w,br,rs,n,L):
    draw(buf,V,P,z,w,br)
    for _ in range(n): i=rs.randint(len(P)//8,int(len(P)*.85)); d=P[min(i+4,len(P)-1)]-P[i]; d=d/np.linalg.norm(d)+rs.normal(size=3)*.75; l=L*rs.uniform(.15,.5); Q=crack(P[i],P[i]+d*l,rs,.22,5); draw(buf,V,Q,z,w*.45,br*.45); j=rs.randint(6,len(Q)-3); draw(buf,V,crack(Q[j],Q[j]+(d+rs.normal(size=3)*.6)*l*.5,rs,.22,4),z,w*.25,br*.25)
SS=3
def comet(t,V,z):
    """a soft tail of light on the way the hammer came"""
    w=z.shape[0]; b=np.zeros((w,w),np.float32)
    if not GO+.05<t<CATCH+.20: return b
    go=float(soft(GO+.05,GO+.5,t))*(1 if t<CATCH else float(1-soft(CATCH,CATCH+.20,t))); q=np.linspace(.012,.24,40); c=[]
    for d in q: u=min(max(t-d,GO),CATCH); R,p=ham(u); c.append(p+R@HD)
    P,d=V(np.array(c)); yy_,xx_=np.mgrid[0:w,0:w].astype(np.float32); h,hd=V(np.array([(lambda r:r[1]+r[0]@HD)(ham(min(t,CATCH)))]))
    for i in range(len(q)):
        if d[i]<.35: continue
        x=q[i]/.24; r=(.13-.07*x)*V.f/d[i]; m=P[i]
        if max(abs(m[0]-w/2),abs(m[1]-w/2))>w*.9: continue
        b+=(.0085*go*(1-x)**1.7*min(1.,x/.22+.12)*min(1.,(170/max(r,1.))**1.)*np.exp(-((xx_-m[0])**2+(yy_-m[1])**2)/(r*r))).astype(np.float32)
    return b
def lightning(t,V,z):
    w=z.shape[0]; return cv2.resize(threads(t,View(t,w*SS),z),(w,w),interpolation=cv2.INTER_AREA)+comet(t,V,z)
def threads(t,V,z):
    """all threads of light at t, as one brightness picture"""
    w=z.shape[0]*SS; buf=np.zeros((w,w),np.float32); f=int(round(t*48)); rs=np.random.RandomState(f//3+977); R,p=ham(t); loc=lambda q:p+R@(np.asarray(q)+HD); pw=power(t)
    def box(): a=rs.uniform(-1,1,3)*[.235,.13,.13]; k=rs.randint(0,3); a[k]=np.sign(a[k])*[.24,.135,.135][k]; return a
    n=0 if t<TAP+.25 or t>=END else (1+int(3*soft(TAP+.2,OUT,t)) if t<OUT else 5)
    if t>CATCH and t<END: n=9
    if t>BOLT and t<END: n=16
    for _ in range(n):
        a=box(); b=box(); m=(a+b)/2; m=m*(1+.35*rs.uniform()); P=np.concatenate([crack(loc(a),loc(m*1.25),rs,.22,4),crack(loc(m*1.25),loc(b),rs,.22,4)[1:]]); draw(buf,V,P,z,.0035*rs.uniform(.6,1.5),(1.2 if t<BOLT else 2.6)*rs.uniform(.4,1.2),.02)
    if t>OUT and t<END and rs.uniform()<.75: 
        for _ in range(2 if t<BOLT else 5): a=box(); o=a/np.linalg.norm(a)+rs.normal(size=3)*.4; draw(buf,V,crack(loc(a),loc(a+o*rs.uniform(.12,.45)),rs,.25,5),z,.003,1.3*rs.uniform(.3,1),.02)
    if OUT-.5<t<OUT+.35 or CATCH<t<CATCH+.5 or BOLT<t<END:       # fingers of light over the sand
        c=np.array([0,0,0.]) if t<6 else HERO; q=.55 if t<6 else 2.4
        for _ in range(4 if t<BOLT else 6): a=rs.uniform(0,6.283); P=crack(c+[.18*np.cos(a),.18*np.sin(a),0],c+[q*np.cos(a),q*np.sin(a),0],rs,.25,5); P[:,2]=sand.ground(P[:,0],P[:,1])+(sand.mound(P[:,0],P[:,1],crater(t)) if t<6 else 0)+.02; draw(buf,V,P,z,.0022 if t<6 else .007,.8*rs.uniform(.3,1),.08 if t<6 else .35)
    if CATCH<t<END:       # down the arm, over the chest
        act.at(t); j=lambda n,e='head':HERO+B.R[I[n]]@getattr(B,e)[I[n]]+B.T[I[n]]; W,E,S,C=j('wrist.R'),j('lowerarm01.R'),j('upperarm01.R'),j('spine01')+np.array([0,-.22,.0]); way=[W,E,S,C,j('spine03')+np.array([0,-.24,0]),j('upperarm01.L')+np.array([0,-.1,.1]),j('lowerarm01.L'),j('wrist.L')]; far=1 if t<CATCH+.15 else (3 if t<BOLT else 7); cam_=V.p
        for _ in range(3 if t<BOLT else 8):
            k=rs.randint(0,far); a,b=way[k],way[k+1]; u,v=sorted(rs.uniform(0,1,2)); a,b=a+(b-a)*u,a+(b-a)*v; to=lambda q:q+U(cam_-q+rs.normal(size=3)*.7)*(.085 if k<2 or k>4 else .05); draw(buf,V,crack(to(a),to(b),rs,.30,5),z,.0032,(1.1 if t<BOLT else 2.2)*rs.uniform(.3,1),.06)
    top=loc([0,0,.14]); big=0.
    for t0,a,d in ((BOLT,1.,.22),(BOLT+.30,.8,.12),(BOLT+.52,.5,.10),(11.50,.7,.14),(12.20,.85,.14),(12.84,.7,.12),(13.15,1.,.16)): big=max(big,a*float(pulse(t+1e-6,t0,d)))
    if big>.05 and t<END:
        rb=np.random.RandomState(int(t*14)+50); P=crack(top+V.M[:,1]*6.+V.M[:,0]*(.3+rb.normal()*.9)-V.M[:,2]*3.,top,rb,.13,8); tree(buf,V,P,z,.060*big+.012,9*big+1,rb,16,4.5)
        for _ in range(2): tree(buf,V,crack(top+V.M[:,1]*5.+V.M[:,0]*rb.normal()*3.2-V.M[:,2]*3.,top,rb,.16,7),z,.014,2.6*big,rb,6,3)
    # far bolts inside the storm
    for k,t0 in enumerate((5.73,5.87,6.61,7.16,7.31,8.33,8.47,8.79,9.03,9.13,9.51,9.85,9.99,10.31,10.43,11.36,11.51,11.86,12.21,12.35,12.73,12.85,13.16,13.33)):
        e=float(pulse(t+1e-6,t0,.085))
        if e>.06:
            rb=np.random.RandomState(300+k); f_=V.M[:,2]*-1; az=np.arctan2(f_[0],f_[1]); x=150*np.tan(np.clip(az+rb.uniform(-.42,.42),-1.2,1.2)); hi=max(70.,150*np.tan(np.clip(np.arcsin(np.clip(f_[2],-1,1))+.30,0,1.25)))
            if k%3==2: y0=hi*rb.uniform(.35,.75); P=crack(np.array([x-rb.uniform(40,80),150,y0]),np.array([x+rb.uniform(40,80),150,y0+rb.normal()*18]),rb,.20,7)
            else: P=crack(np.array([x,150,hi]),np.array([x+rb.normal()*22,150,rb.uniform(2,10)]),rb,.17,7)
            tree(buf,V,P,z,.34*hi/70,4.8*e,rb,12,30*hi/70)
    # sparks thrown off by the spinning head: they fly on, slow down and fall
    if GO<t<CATCH+.7:
        rw=np.random.RandomState(8); n_=420; u_=GO+.10+(CATCH-GO-.10)*np.sort(rw.uniform(0,1,n_)); o_=rw.uniform(-1,1,(n_,3))*[.235,.128,.128]; k_=rw.randint(0,3,n_); v_=rw.normal(size=(n_,3)); life=rw.uniform(.18,.62,n_); br=rw.uniform(.2,1.,n_)**1.6; wd=rw.uniform(.0012,.0034,n_)
        for j in np.flatnonzero((u_<t)&(t-u_<life)):
            a_=t-u_[j]; e=.012; R2,p2=ham(u_[j]); R3,p3=ham(u_[j]-e); o=o_[j].copy(); o[k_[j]]=np.sign(o[k_[j]])*[.235,.128,.128][k_[j]]; h0=p2+R2@(o+HD); vel=(h0-(p3+R3@(o+HD)))/e; vel=vel/max(np.linalg.norm(vel)/3.2,1.)+v_[j]*.75; at_=lambda q:h0+vel*(1-np.exp(-3.2*q))/3.2+np.array([0,0,-2.2*q*q]); x=a_/life[j]; P=np.array([at_(max(a_-.013,0)),at_(a_)]); dj=V(P)[1].min()
            if dj>.5: draw(buf,V,P,z,min(wd[j]*(1-.5*x),1.5*SS*dj/V.f),1.5*br[j]*(1-x)**1.3*min(1.,(dj/1.6)**1.5),.10)
    # small sparks that crackle round his eyes
    e=act.eyes(t) if t<END else 0
    if e>.15:
        act.at(t); i_=I['head']; rw=np.random.RandomState(f//3+41); eye=lambda sd:HERO+B.R[i_]@(B.head[I['eye.'+sd]]+np.array([0,-.021,0]))+B.T[i_]
        for sd,s_ in (('L',1),('R',-1)):
            for _ in range(3):
                if rw.uniform()<.55: u=rw.uniform(0,6.283); d=B.R[i_]@np.array([np.cos(u)*1.2+s_*.5,-.10,np.sin(u)*.8]); c=eye(sd); q=c+d*.011; draw(buf,V,crack(q,q+d*rw.uniform(.012,.042),rw,.30,5),z,.00042,.95*min(e,1.3)*rw.uniform(.35,1),.03)
    return buf
def dust(img,z,t,V):
    w=img.shape[0]; a=t-D[:,0]; k=np.flatnonzero((a>0)&(a<D[:,1])&((t<END)|(D[:,0]>=END-4)&(D[:,1]<6)&(D[:,11]>0)&(np.hypot(D[:,2],D[:,3])<9))); 
    if t>=END: k=k[np.hypot(D[k,2],D[k,3])<9]
    d=D[k]; a=a[k]; q=a/d[:,1]; dr=(1-np.exp(-a*1.6))/1.6; P=d[:,2:5]+d[:,5:8]*dr[:,None]+np.array([*sand.WIND,0])*(.55*np.maximum(a-dr,0))[:,None]; r=d[:,8]+d[:,9]*np.sqrt(a)*.9; al=d[:,10]*np.clip(a/.12,0,1)*(1-q)**1.5; c,dz=V(P); R,p=ham(t); hc=p+R@HD; pw=power(t); fl=flash(t).sum(); o=np.argsort(-dz); cold=float(soft(CATCH+.5,BOLT,t)) if t<END else 0.; tint=np.array([.62,.50,.40])*(1-cold)+np.array([.40,.47,.50])*cold      # dust takes the colour of the storm
    for i in o:
        if dz[i]<.25: continue
        R_=r[i]*V.f/dz[i]
        if R_<1.5 or R_>w*1.3 or np.any(np.abs(c[i]-w/2)>w/2+R_): continue
        s=int(2*R_)+1; x0,y0=int(c[i,0]-R_),int(c[i,1]-R_); xa,ya,xb,yb=max(x0,0),max(y0,0),min(x0+s,w),min(y0+s,w)
        if xb<=xa or yb<=ya: continue
        sp=cv2.resize(SP[int(d[i,11])%len(SP)],(s,s),interpolation=cv2.INTER_LINEAR)[ya-y0:yb-y0,xa-x0:xb-x0]; A=sp*al[i]*np.clip((z[ya:yb,xa:xb]-dz[i])/(r[i]*.8)+.5,0,1)*np.clip((dz[i]-.25)/.6,0,1); h2=((P[i]-hc)**2).sum(); L=np.array([.020,.027,.040])*.85+np.array([.55,.74,1.])*(.0045*min(fl,30)+min(pw,45)*.0105/(h2+.10)); A=A[...,None]; img[ya:yb,xa:xb]=img[ya:yb,xa:xb]*(1-A)+A*tint*L*1.7
    return img
def eyeglow(img,z,t,V):
    e=act.eyes(t) if t<END else 0
    if e<=0: return img
    act.at(t); i=I['head']; w=img.shape[0]; y,x=np.mgrid[0:w,0:w]
    for s in (1,-1):
        q=HERO+B.R[i]@np.array([s*.0345,-.172,2.0185])+B.T[i]; c,d=V(q); c=c[0]; d=d[0]; n=B.R[i]@np.array([s*.15,-1,0]); f=np.clip((n@U(V.p-q))*1.6,0,1); px=V.f/d; r=np.hypot(x-c[0],(y-c[1])); ok=1.
        xi,yi=int(np.clip(c[0],0,w-1)),int(np.clip(c[1],0,w-1)); ok=float(np.clip((z[max(yi-2,0):yi+3,max(xi-2,0):xi+3].max()-(d-.07))/.03,0,1)); near_=np.clip((px-150)/500,0,1); g=(.85-.66*near_)*np.exp(-(r/(.015*px+.6))**2)+(.22-.06*near_)*np.exp(-r/(.030*px+1.5))+(.28-.10*near_)*np.exp(-np.abs(y-c[1])/(.0026*px+.5))*np.exp(-np.abs(x-c[0])/(.085*px+2)); img=img+(g*f*ok*min(e,2.5)*1.1)[...,None]*np.array([.30,.58,1.])
    return img
def rays(h,V,t):
    """light that streams away from the hammer"""
    k=(.9*float(pulse(t+1e-6,CATCH,.25))+1.5*float(pulse(t+1e-6,BOLT,.45))+.22*float(OUT-.4<t<END)) if t<END else 0.
    if k<.02: return 0
    R,p=ham(t); c,d=V(p+R@HD); c=c[0]; w=h.shape[0]
    if d[0]<.2 or np.any(np.abs(c-w/2)>w*.75): return 0
    a=cv2.GaussianBlur(cv2.resize(h.astype(np.float32),(w//2,w//2),interpolation=cv2.INTER_AREA),(0,0),1.6); c=c/2; out=a; z_=1.010
    for _ in range(7): m=np.float32([[z_,0,c[0]*(1-z_)],[0,z_,c[1]*(1-z_)]]); out=.52*out+.48*cv2.warpAffine(out,m,(w//2,w//2),flags=cv2.INTER_LINEAR); z_=z_**2
    return cv2.resize(out,(w,w),interpolation=cv2.INTER_LINEAR)*np.array([.45,.68,1.])*k*.55
def bend(i,V,t):
    """rings of pressure run through the air, and glass splits the colours for a moment"""
    w=i.shape[0]; y,x=np.mgrid[0:w,0:w].astype(np.float32); dx=np.zeros((w,w),np.float32); dy=dx.copy(); ca=.0009
    for t0,pt,sp,am,wd,lf in ((TAP,None,.95,.016,.055,.75),(OUT,np.array([0,0,.25]),1.2,.016,.07,.6),(CATCH,'h',1.5,.030,.10,.75),(BOLT,'h',1.9,.040,.13,.8)):
        q=t-t0
        if not 0<q<lf: continue
        if pt is None: c=np.array([w*.51,w*.525])
        else: c=V(pt if not isinstance(pt,str) else ham(t0+1e-4)[1]+ham(t0+1e-4)[0]@HD)[0][0]
        ux,uy=x-c[0],y-c[1]; r=np.hypot(ux,uy)+1e-3; u=(r/w-sp*q)/wd; a=am*w*(1-q/lf)**1.3*np.exp(-u*u)*u*1.6; dx+=(ux/r*a).astype(np.float32); dy+=(uy/r*a).astype(np.float32); ca+=am*.10*(1-q/lf)**2
    i=i.astype(np.float32); cx=w/2; o=[]
    for k,s_ in enumerate((1+ca,1.,1-ca)): o.append(cv2.remap(i[...,k],(x-cx)*s_+cx-dx,(y-cx)*s_+cx-dy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT))
    return np.maximum(np.stack(o,-1),0).astype(np.float64)
def finish(f,src):
    """linear light in, a finished square picture (0..1) out"""
    t=f/48; i=cv2.imread(src+f'/i{f:04d}.exr',-1)[...,2::-1].astype(np.float64); z=cv2.imread(src+f'/z{f:04d}.exr',-1); z=(z if z.ndim==2 else z[...,2]).astype(np.float64); w=i.shape[0]; V=View(t,w); i=np.nan_to_num(np.minimum(i,60)); mo=float(soft(SHOW,SHOW+.95,t)) if t<END else 0.; i=i*(np.array([.86,.97,1.17])*(1-mo)+np.array([.95,.99,1.06])*mo); sky=np.clip(GF((z>900).astype(float),3)*2-1,0,1); i=i*(1+sky[...,None]*(1-soft(.04,.45,i.max(-1,keepdims=True)))*(.9-.65*mo)); S_=sky[...,None]*mo; lum=i.max(-1,keepdims=True); i=i*(1-S_*(1-np.clip(.30+.95*lum/(lum+.30),0,1))); zc=cv2.morphologyEx(np.minimum(z,1e4).astype(np.float32),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))).astype(np.float64); i=dust(i,zc,t,V); i=eyeglow(i,z,t,V); L=lightning(t,V,z).astype(np.float64); i=i+(np.minimum(L,3)*1.6)[...,None]*np.array([.80,.90,1.]); gl=lambda s:GF(np.minimum(L,8),s*w/600); i+=(gl(2.2)*1.5+gl(7)*1.5+gl(24)*1.8+gl(70)*1.2)[...,None]*np.array([.30,.52,1.])
    # glow of everything bright
    hot=np.maximum(i-.85,0); hot=hot/(1+hot.max(-1,keepdims=True)*.12); bl=sum(a*np.stack([GF(hot[...,k],s*w/600) for k in range(3)],-1) for a,s in ((.16,2.5),(.11,8),(.08,26),(.05,75))); st=hot*np.array([.35,.6,1.]); st=np.stack([GF(st[...,k],(.8*w/600,38*w/600)) for k in range(3)],-1); i=i+bl+st*.55+rays(hot+np.minimum(L,4)[...,None]*np.array([.4,.6,1.])*.8,V,t)
    fl=.80*float(pulse(t+1e-6,BOLT,.10))+.22*float(pulse(t+1e-6,CATCH,.07))+(1.9*float(soft(END-.22,END-.02,t))**1.5 if t<END else 2.6*float(pulse(t+1e-6,END,.16))); i=i*(1+fl*1.6)+fl*np.array([.80,.90,1.])**(1+7*(1-min(fl/.8,1.)))*.95
    i=bend(i,V,t); y,x=np.mgrid[-1:1:w*1j,-1:1:w*1j]; r=np.hypot(x,y); ex=1.18-.16*mo; i=i*ex*(1-.42*np.clip(r,0,1)**2.4)[...,None]; i=i*(i*2.51+.03)/(i*(i*2.43+.59)+.14); i=np.clip(i,0,1); lu=i@np.array([.25,.65,.10]); i=i+(i-lu[...,None])*.10; i=np.clip(i,0,1)**(1/2.2); i=i+(i-.5)*.10*(1-np.abs(2*i-1))
    if SHOW<=t<END:      # blond stays gold under the cold light; pores, strands and steel stand out in the close-up
        mx=i.max(-1)+1e-6; ye=np.clip((np.minimum(i[...,0],i[...,1])-i[...,2])/mx*4.5,0,1)*np.clip(1-np.abs(i[...,0]-i[...,1])/mx*4.5,0,1)*(1-sky)*np.clip(mx*5-.6,0,1); ye=GF(ye,1.2); i=i*(1+mo*ye[...,None]*np.array([.075,-.030,-.16]))
        k=float(soft(8.35,8.8,t)*(1-soft(9.6,10.0,t)))*.75+.25*mo; l=i.mean(-1); i=i+(np.clip(l-GF(l,7),-.25,.25)*.26*k+np.clip(l-GF(l,1.5),-.2,.2)*.55*k)[...,None]
    return np.clip(i,0,1)
# ------- the watch
from PIL import Image,ImageDraw,ImageFont
FT=os.environ.get('FT',''); S=DIAL/2; yy,xx=np.mgrid[0:DIAL,0:DIAL]; XX=(xx+.5-S)/S; YY=(yy+.5-S)/S; RR=np.hypot(XX,YY); PX=1/S
aa=lambda d:soft(.85,-.85,d/PX)
def bar(ang,r0,r1,w0,w1):
    """signed distance to a tapered hand, and the place across and along it"""
    c,s=np.cos(ang),np.sin(ang); u=XX*s-YY*c; v=XX*c+YY*s; q=np.clip((u-r0)/(r1-r0),0,1); w=w0+(w1-w0)*q; return np.maximum(np.abs(v)-w,np.maximum(r0-u,u-r1)),v/np.maximum(w,1e-6),q
def over(a,c,m): return a*(1-m[...,None])+np.asarray(c)*m[...,None]
def hand(a,ang,r0,r1,w0,w1,op,core=None):
    d,v,q=bar(ang,r0,r1,w0,w1); sh=GF(aa(np.roll(np.roll(d,5,0),3,1)),3.5)*.50*op; a=a*(1-sh[...,None]); n=ang; lit=.5-.5*np.cos(n-2.4)*np.clip(v*(w0+(w1-w0)*q)/PX/1.2,-1,1); g=.34+.58*lit+.05*np.sin(v*9); col=g[...,None]*np.array([.90,.95,1.]); a=over(a,col,aa(d)*op)
    if core: e=bar(ang,core[0],core[1],core[2],core[2])[0]; a=over(a,(.62,.82,1.),aa(e)*op); a=a+(np.exp(-np.maximum(e,0)/.012)*.16*op)[...,None]*BLUE
    return a
def text(s_,size,spc=0.):
    f=ImageFont.truetype(FT,size*4); w=sum(f.getlength(c)+spc*4 for c in s_); m=Image.new('L',(int(w)+40,size*6)); g=ImageDraw.Draw(m); x=20
    for c in s_: g.text((x,size*.6),c,255,f); x+=f.getlength(c)+spc*4
    return np.asarray(m.resize((m.width//4,m.height//4),Image.LANCZOS),float)/255
def put(a,m,cx,cy,c,op): x0,y0=int(S+cx*S-m.shape[1]/2),int(S+cy*S-m.shape[0]/2); k=(slice(y0,y0+m.shape[0]),slice(x0,x0+m.shape[1])); a[k]=a[k]*(1-m[...,None]*op)+np.asarray(c)*m[...,None]*op; return a
def marks(a,op,draw_=1.):
    an=np.arctan2(XX,-YY)%(2*np.pi); hour=np.round(an/(np.pi/6)); dh=np.abs(an-hour*np.pi/6)*RR; mn=np.round(an/(np.pi/30)); dm=np.abs(an-mn*np.pi/30)*RR; on=(an/(2*np.pi)<draw_)
    big=np.maximum(dh-.0062*np.where(hour%3==0,1.25,1),np.maximum(.845-.035*(hour%3==0)-RR,RR-.935)); v=(an-hour*np.pi/6)*RR; a=a*(1-(GF(aa(big),3)*.45*op*on)[...,None]); a=over(a,(.58+.30*np.clip(-v*np.cos(hour*np.pi/6)/PX/1.1,-1,1))[...,None]*np.array([.90,.95,1.]),aa(big)*op*on); tick=np.maximum(dm-.0016,np.maximum(.915-RR,RR-.935)); return over(a,(.62,.70,.80),aa(tick)*op*.75*on*(np.abs(dh)>.02))
T0=10*3600+9*60+12.
def watch(a,t,op,sweep=1.,aod=False):
    s=T0+t; h,m,sec=s/3600%12,s/60%60,s%60; ah,am,as_=h*np.pi/6,m*np.pi/30,sec*np.pi/30
    if aod:
        for an,r0,r1,w0,w1 in ((ah,.06,.50,.022,.014),(am,.06,.80,.016,.009)): d=bar(an,r0,r1,w0,w1)[0]; a=over(a,(0,0,0),aa(d-.012)); a=over(a,(.60,.68,.78),aa(np.abs(d+.0035)-.0035))
        an=np.arctan2(XX,-YY)%(2*np.pi); hr=np.round(an/(np.pi/6)); dh=np.abs(an-hr*np.pi/6)*RR; a=over(a,(.42,.49,.57),aa(np.maximum(dh-.0030,np.maximum(.875-.03*(hr%3==0)-RR,RR-.935)))); d=np.abs(RR-.032)-.0035; return over(a,(.60,.68,.78),aa(d))
    a=marks(a,op,sweep); ah,am=ah-(1-sweep)*2.6,am-(1-sweep)*5.2
    a=hand(a,ah,-.10,.50,.021,.012,op,(.30,.47,.0028)); a=hand(a,am,-.12,.80,.0155,.007,op,(.50,.77,.0022)); d,_,_=bar(as_,-.17,.86,.0032,.0016); a=a*(1-(GF(aa(np.roll(d,4,0)),2.5)*.35*op)[...,None]); a=over(a,(.55,.78,1.),aa(d)*op); c=RR-.030; a=over(a,(.30+.45*np.clip(.5-XX*9-YY*9,0,1))[...,None]*np.array([.9,.95,1]),aa(c)*op); a=over(a,(.06,.08,.11),aa(RR-.011)*op); return a
NF=fbm(XX*7,YY*7,0.,5,77)*.5+.5; NF=(NF-NF.min())/(NF.max()-NF.min()); FR=np.clip(.62*np.hypot(XX-.02,YY-.05)+.45*NF,0,1.1)      # when each place lets go, from the tap outwards
def layer(t,op=1.):
    """hands and marks alone, with their coverage"""
    k=watch(np.zeros((DIAL,DIAL,3)),t,op); w=watch(np.ones((DIAL,DIAL,3)),t,op); al=1-np.clip((w-k).mean(-1),0,1); return k,al
_P={}
def grains(t0):
    if t0 not in _P:
        k,al=layer(t0); rs=np.random.RandomState(9); c=np.where((al>.55)&(k.max(-1)>.2),1,0); ys,xs=np.nonzero(c); i=rs.choice(len(ys),9000); _P[t0]=(xs[i]+rs.uniform(0,1,9000),ys[i]+rs.uniform(0,1,9000),FR[ys[i],xs[i]],rs.normal(size=(9000,2)),rs.uniform(0,1,(9000,4)))
    return _P[t0]
def fly(i,t0,age,sign,col):
    """the grains: age since each one let go (or until it lands)"""
    x,y,fr,n,u=grains(t0); a=age(fr); ok=(a>0)&(a<.35+.75*u[:,0]); L_=.35+.75*u[:,0]; a_=np.clip(a,0,2); d=np.stack([x-S,y-S],1); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-6; sw=np.stack([-d[:,1],d[:,0]],1); e=a_**1.5; p=np.stack([x,y],1)+S*((.34*d+.20*sw*sign+np.array([.42,-.16]))*e[:,None]*(.5+u[:,1:2])+n*.055*e[:,None]+.02*np.stack([np.sin(a_*9+u[:,2]*6),np.cos(a_*8+u[:,3]*6)],1)*a_[:,None]); b=(1-a/L_)**1.3*np.clip(a/.03,0,1)*(.35+.65*u[:,3]); b=np.where(ok,b,0); q=(p*1.0); g=np.zeros((DIAL,DIAL)); k=ok&(q[:,0]>1)&(q[:,0]<DIAL-3)&(q[:,1]>1)&(q[:,1]<DIAL-3); X0=q[k,0].astype(int); Y0=q[k,1].astype(int); fx=q[k,0]-X0; fy=q[k,1]-Y0
    for ox in (0,1):
        for oy in (0,1): np.add.at(g,(Y0+oy,X0+ox),b[k]*(fx if ox else 1-fx)*(fy if oy else 1-fy))
    g=GF(g,.55)*2.3; return i+(np.minimum(g,1.4)[...,None]*np.array(col)+(GF(g,5)*1.5)[...,None]*np.array([.30,.48,.9]))
def rim(i,live):
    i=np.clip(i,0,1); hi=soft(.55,.95,i.min(-1))*live; return i*((1-soft(.955,.998,RR))*(1-.60*soft(.68,.97,RR)*(1-.55*hi)))[...,None]**((1.60,1.16,.86) if live else (1.,1.,1.))
def frame(f,src):
    t=f/48
    if t<LEN: i=finish(f,src); i=cv2.resize(i,(DIAL,DIAL),interpolation=cv2.INTER_CUBIC) if i.shape[0]!=DIAL else i; b=cv2.GaussianBlur(i,(0,0),1.1); i=np.clip(i+(i-b)*.40,0,1)
    else: i=aod()
    if t<LEN:
        g=np.random.RandomState(f//2).normal(size=(DIAL,DIAL)); i=i+(GF(g,.7)*.014*(.4+.6*(1-i.mean(-1))))[...,None]; i=np.clip(i,0,1); GO_,BK=TAP+.02,END+.45
        if TAP-.1<t<TAP+.75: q=t-TAP; r=np.hypot(XX-.02,YY-.05); i=i+((np.exp(-((r-.05-q*1.9)/.014)**2)*.45+np.exp(-((r-.03-q*1.4)/.04)**2)*.16+np.exp(-(r/.07)**2)*.7*np.exp(-q*9))*np.clip(1-q/.65,0,1)*(q>0))[...,None]*np.array([.70,.86,1.])
        if t<GO_: i=watch(i,t,1.)
        elif t<GO_+2.1:
            q=(t-GO_)/.80*1.15; k,al=layer(min(t,GO_+.9)); m=np.clip((FR-q)/.012,0,1); i=i*(1-(al*m)[...,None])+k*m[...,None]; ed=np.exp(-((FR-q-.012)/.022)**2)*al; i=i+(ed*1.5)[...,None]*np.array([.72,.86,1.])+(GF(ed,4)*1.1)[...,None]*BLUE; i=fly(i,GO_,lambda fr:(q-fr)*.80/1.15,1,(.92,.90,.84))
        elif END+.1<t<BK+2.2:
            q=(t-BK)/1.05*1.15; i=fly(i,LEN-.4,lambda fr:(fr-q)*1.05/1.15,-1,(.70,.86,1.))
            if t>BK: k,al=layer(t); m=np.clip((q-FR)/.012,0,1); hot=np.exp(-np.clip(q-FR,0,9)/.24)*m; i=i*(1-(al*m)[...,None])+k*m[...,None]; i=i+(al*hot*.95)[...,None]*np.array([.75,.90,1.])+(GF(al*hot,6)*1.2)[...,None]*BLUE
        elif t>=BK+2.2: i=watch(i,t,1.)
        do=float(soft(TAP,TAP+.45,t)) if t<END else 1-float(soft(END+1.3,END+2.,t))
        if do<1: i=put(np.clip(i,0,1),DATE,0,.62,(.78,.85,.94),(1-do)*.9)
        dc=float(soft(OUT+.2,OUT+.9,t)*(1-soft(END-.45,END-.1,t)))
        if dc>.003: i=i*(1-(SHADE*dc*(.55-.35*np.clip(float(pulse(t,BOLT,.16))+float(soft(END-.3,END,t)),0,1)))[...,None]); i=put(i,CLOCK,0,.80,(.90,.95,1.),dc)
    else:
        k=float(soft(LEN,LEN+.7,t))
        if k<1: 
            if 'z' not in _P: _P['z']=cv2.resize(finish(int(LEN*48)-1,src),(DIAL,DIAL),interpolation=cv2.INTER_CUBIC)
            old=put(watch(_P['z'].copy(),LEN,1.),DATE,0,.62,(.78,.85,.94),.9); new=watch(i,t,1.,aod=True); i=rim(old,1)*(1-k)**1.4; i=np.maximum(i,rim(new,0)*k**.7); o=np.zeros((OUT_,OUT_,3)); m=(OUT_-DIAL)//2; o[m:m+DIAL,m:m+DIAL]=i; return o
        else: i=watch(i,t,1.,aod=True)
    i=rim(i,t<LEN); o=np.zeros((OUT_,OUT_,3)); m=(OUT_-DIAL)//2; o[m:m+DIAL,m:m+DIAL]=i; return o
_A=[None]
def aod():
    """the quiet picture: only thin outlines of the hammer and its rune"""
    if _A[0] is None:
        f=int(LEN*48)-1; z=cv2.imread(sys.argv[1]+f'/i{f:04d}.exr',-1)[...,2::-1].astype(np.float64); i=finish(f,sys.argv[1]); d=cv2.imread(sys.argv[1]+f'/z{f:04d}.exr',-1); d=(d if d.ndim==2 else d[...,2]).astype(np.float64); V=View(f/48,i.shape[0]); w=i.shape[0]; g=i@np.array([.3,.6,.1]); R,p=ham(LEN-.05); y,x=np.mgrid[0:w,0:w]; P=np.stack([(x+.5-w/2)/V.f*d,-(y+.5-w/2)/V.f*d,-d],-1)@V.M.T+V.p; q=(P-p)@R; q[...,2]-=hammer.HEAD; box=np.maximum(np.abs(q[...,0])/.235,np.maximum(np.abs(q[...,1]),np.abs(q[...,2]))/.128); sandy=(P[...,2]-sand.height(P[...,0],P[...,1],0.))<.006; on=((box<1.06)&~sandy)|((np.hypot(q[...,0],q[...,1])<.05)&(q[...,2]<-.1)&(q[...,2]>-.75)); on=GF(on.astype(float),.8); e=np.clip((g-GF(g,3.))*9-.06,0,1)*1.1+np.clip(np.abs(on-GF(on,1.3))*2.6,0,1)*.42; blue=np.clip(i[...,2]-i[...,0]-.12,0,1)*1.6; a=np.clip(e*on,0,1)[...,None]*np.array([.46,.55,.66])*.80+(np.clip(blue*on,0,1))[...,None]*np.array([.22,.48,.82])*.85; _A[0]=np.clip(cv2.resize(a,(DIAL,DIAL),interpolation=cv2.INTER_CUBIC),0,1)
    return _A[0].copy()
if FT: DATE=text('FRI  1  JAN',19,2.9); CLOCK=text('10:09',34,1.7); SHADE=np.exp(-((XX/.24)**2+((YY-.80)/.11)**2)**1.3)
if __name__=='__main__':
    src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
    for f in eval(sys.argv[3]): cv2.imwrite(out+f'/{f:04d}.png',(np.clip(frame(f,src),0,1)[...,::-1]*255+.5).astype(np.uint8))
