"""Moon disc with the real maria and ray craters at their true places, lit for any phase."""
import numpy as np,cv2,os,math
import functools
@functools.lru_cache(None)
def build(n=1100,seed=3):
    if os.path.exists('out/moon_maps3.npz'): d=np.load('out/moon_maps3.npz'); return d['alb'],d['nrm'],d['mask']
    rng=np.random.default_rng(seed); g=(np.arange(n)+.5)/n*2-1; X,Y=np.meshgrid(g,-g); r2=X*X+Y*Y; Z=np.sqrt(np.clip(1-r2,0,1)); mask=np.clip((1-np.sqrt(r2))*n/2+.5,0,1)
    def fb(oct0,octs,s):
        o=np.zeros((n,n),np.float32); a=1;t=0
        for k in range(octs): m=oct0*2**k; q=cv2.resize(np.random.default_rng(s+k).standard_normal((m+3,m+3)).astype(np.float32),(n,n),interpolation=cv2.INTER_CUBIC); o+=a*q; t+=a*a; a*=.62
        return o/math.sqrt(t)
    P=lambda la,lo:(math.cos(math.radians(la))*math.sin(math.radians(lo)),math.sin(math.radians(la)),math.cos(math.radians(la))*math.cos(math.radians(lo)))
    wx,wy=fb(7,5,10)*.035,fb(7,5,40)*.035
    def ang(la,lo,w=1): c=P(la,lo); x_,y_=X+w*wx,Y+w*wy; q=np.sqrt(x_*x_+y_*y_+Z*Z)+1e-6; return np.degrees(np.arccos(np.clip((x_*c[0]+y_*c[1]+Z*c[2])/q,-1,1)))
    maria=[(33,-16,18,1),(28,17,10.5,.95),(9,30,12.5,1.05),(17,59,7.5,1),(-6,51,9.5,.85),(-15,35,5.5,.8),(-21,-16,10,.8),(-24,-39,6.3,.95),(18,-56,17,.95),(2,-46,13,.9),(38,-58,11,.85),(13,4,4,.7),(-10,-23,7,.8),(7,-30,8,.75),(2,1,3.5,.6),(54,-52,6,.6),(45,-32,6,.8),(0,40,8,.8),(57,-20,4.5,.5),(57,-6,4.5,.5),(56,8,4.5,.5),(55,22,4.5,.45),(47,30,3,.4)]
    d=np.zeros((n,n),np.float32)
    for la,lo,R,k in maria: a=ang(la,lo); d=np.maximum(d,k/(1+np.exp((a-R)/2.0)))
    d=np.clip(d,0,1.05); alb=.80+.050*fb(14,6,70)-(.43+.05*fb(9,5,90))*d
    H=.0016*fb(20,6,120)*(1-.8*d)
    def crater(c,R,dep,ray=0,bright=0):
        nonlocal H,alb
        cx,cy=(c[0]+1)/2*n,(1-c[1])/2*n; e=int(R*(2.2)*n/2)+3; x0,x1,y0,y1=max(0,int(cx)-e),min(n,int(cx)+e),max(0,int(cy)-e),min(n,int(cy)+e)
        if x1<=x0 or y1<=y0: return
        q=X[y0:y1,x0:x1]*c[0]+Y[y0:y1,x0:x1]*c[1]+Z[y0:y1,x0:x1]*c[2]; t=np.arccos(np.clip(q,-1,1))/R
        h=np.where(t<1,-1+1.35*t**3,.35*np.exp(-((t-1)/.28)**1.0*1.2)); H[y0:y1,x0:x1]+=dep*R*h*(t<2.1)
        if bright: alb[y0:y1,x0:x1]+=bright*np.exp(-(t/1.1)**2)
    m=5200; u=rng.random(m); R=.0055*(1-u*.9985)**(-1/2.15); R=np.minimum(R,.07); z=rng.random(m)**.5; ph=rng.random(m)*TAU; s=np.sqrt(1-z*z)
    for i in np.argsort(-R):
        c=(s[i]*math.cos(ph[i]),s[i]*math.sin(ph[i]),z[i]); px,py=int((c[0]+1)/2*n),int((1-c[1])/2*n); k=d[min(py,n-1),min(px,n-1)]
        if k>.4 and rng.random()<.86: continue
        crater(c,R[i],.17*(1-.35*R[i]/.07),bright=.05*rng.random())
    for la,lo,R0,rl,br,nr in((-43.3,-11.2,1.6,55,.30,17),(9.6,-20.1,1.7,14,.26,13),(8.1,-38,.75,10,.28,11),(23.7,-47.4,.8,8,.42,9),(16.1,46.8,.6,9,.26,8),(-9,61,2.2,7,.13,8),(-56,-14,3,0,0,0),(51.6,-9.3,1.6,0,-.14,0),(-9.3,-1.9,2.4,0,0,0),(-5,-68,3.4,0,-.20,0),(-18,-39.9,1.7,0,0,0),(-13,-3,1.8,0,0,0),(-11.4,26.4,1.7,0,0,0),(-43,-54,3,0,0,0),(50,17,1.4,0,0,0),(32,-1,1.2,0,0,0)):
        c=np.array(P(la,lo)); crater(c,math.radians(R0),.16,bright=br*.8)
        if nr:
            a=ang(la,lo,.25); e=np.cross(c,(0,1,0)); e/=np.linalg.norm(e); f=np.cross(e,c); th=np.arctan2(X*f[0]+Y*f[1]+Z*f[2],X*e[0]+Y*e[1]+Z*e[2]); ry=np.zeros((n,n))
            for k in range(nr): t0=TAU*(k+rng.uniform(-.35,.35))/nr; w=rng.uniform(.025,.06); L=rl*rng.uniform(.5,1.15); ry=np.maximum(ry,np.exp(-((np.angle(np.exp(1j*(th-t0))))/w)**2)*np.exp(-a/L*2.4))
            alb+=br*(ry*(.65+.35*fb(40,3,int(200+R0*10)))+.55*np.exp(-(a/(R0*2.6))**2))
    H=cv2.GaussianBlur(H.astype(np.float32),(0,0),.7); gx=cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8*n/2; gy=-cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8*n/2; k=1.5
    N=np.stack([X-gx*k*Z,Y-gy*k*Z,Z],-1); N/=np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-6); alb=np.clip(alb,.12,1.15)
    np.savez('out/moon_maps3.npz',alb=alb.astype(np.float32),nrm=N.astype(np.float32),mask=mask.astype(np.float32)); return alb,N,mask
TAU=2*math.pi
def shade(phase,n=None):
    """phase 0 new .25 first quarter .5 full .75 last quarter; linear rgb premultiplied + alpha"""
    alb,N,mask=build(); ps=TAU*phase; s=np.array([math.sin(ps),.06,-math.cos(ps)]); s/=np.linalg.norm(s); mu0=np.clip(N@s,0,1); g=(np.arange(alb.shape[0])+.5)/alb.shape[0]*2-1; X,Y=np.meshgrid(g,-g); Z=np.sqrt(np.clip(1-X*X-Y*Y,0,1)); geo=X*s[0]+Y*s[1]+Z*s[2]; mu0=mu0*np.clip((geo+.05)/.12,0,1)
    ls=mu0/(mu0+.55*np.clip(Z,.05,1)+.12)*1.55; L=(alb**1.7)*ls*(.74+.26*abs(math.sin(ps))); col=L[...,None]*np.array([.93,.96,1.0]); es=(alb*(.012+.03*(1-Z)**2))[...,None]*np.array([.25,.5,1.0]); a=(col*1.15+es)*mask[...,None]
    o=np.dstack([a,mask]).astype(np.float32); return o if n is None else cv2.resize(o,(n,n),interpolation=cv2.INTER_AREA)
def phase_of(jd):  return ((jd-2451550.09766)/29.530588861)%1
def sky(n=900,seed=5):
    """aventurine glass: deep blue with suspended metal flecks"""
    r=np.random.default_rng(seed); im=np.zeros((n,n,3),np.float32); g=(np.arange(n)+.5)/n*2-1; X,Y=np.meshgrid(g,g); im+=np.array([.0012,.0045,.020])*(1.4-(X*X+Y*Y))[...,None]
    fl=np.zeros((n,n),np.float32); k=5200; fl[r.integers(0,n,k),r.integers(0,n,k)]=r.random(k)**5*5; im+=cv2.GaussianBlur(fl,(0,0),n/900*.9)[...,None]*np.array([.35,.6,1.0])
    st=np.zeros((n,n),np.float32); k=46; st[r.integers(0,n,k),r.integers(0,n,k)]=(r.random(k)*.8+.3)*60; im+=(cv2.GaussianBlur(st,(0,0),n/900*2.2)+.12*cv2.GaussianBlur(st,(0,0),n/900*8))[...,None]*np.array([.8,.9,1.0]); return im
if __name__=='__main__':
    os.environ['X']='1'; T=lambda a:(np.clip(1-np.exp(-1.9*a),0,1)**(1/2.2)*255).astype(np.uint8)
    from PIL import Image; o=[]
    for p in(.12,.25,.5,.74): m=shade(p,460); s=cv2.resize(sky(),(560,560),interpolation=cv2.INTER_AREA); s[50:510,50:510]=s[50:510,50:510]*(1-m[...,3:])+m[...,:3]; o.append(T(s))
    Image.fromarray(np.hstack(o)).save('out/moon.png')
    import datetime as D; jd=D.datetime(2026,12,30,12).timestamp()/86400+2440587.5; print('phase 30 Dec 2026',round(phase_of(jd),3))
