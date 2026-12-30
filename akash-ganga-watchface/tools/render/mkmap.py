"""the real Milky Way (Gaia EDR3, ESA/Gaia/DPAC) graded like a long-exposure photograph; galactic, plate carree, linear light"""
import numpy as np,cv2
cv2.setNumThreads(4); A='dl/A/mw_plot-0.13.1/src/mw_plot/MW_edgeon_edr3_unannotate.jpg'; K='dl/D/package/src/textures/milky-way.jpg'
rd=lambda f:cv2.imread(f)[...,::-1].astype(np.float32)/255; a=rd(A)**2.2; k=rd(K)**2.2; H,W=a.shape[:2]; k=cv2.resize(k,(W,H),interpolation=cv2.INTER_CUBIC).clip(0)
wr=lambda f,g:(lambda p:g(np.concatenate([f[:,-p:],f,f[:,:p]],1))[:,p:-p])(400); B=lambda f,s:wr(f,lambda q:cv2.GaussianBlur(q,(0,0),s))
ss=lambda x,y,v:(lambda t:t*t*(3-2*t))(np.clip((v-x)/(y-x),0,1))
b=(90-(np.arange(H)+.5)/H*180)[:,None]; l=(180-(np.arange(W)+.5)/W*360)[None]            # galactic latitude, longitude
wt=np.array([.25,.6,.15],np.float32); Y=a@wt; box=lambda f,r:cv2.blur(f,(2*r+1,2*r+1))
def guided(I,r,e): m_=box(I,r); v_=np.maximum(box(I*I,r)-m_*m_,0); q=v_/(v_+e*m_*m_+1e-9); return box(q,r)*I+box(m_*(1-q),r)
Ys=np.concatenate([Y[:,-60:],Y,Y[:,:60]],1); Yl=cv2.medianBlur(cv2.medianBlur(Ys,5),5); Yl=guided(guided(Yl,3,.012),5,.004); Yf=cv2.medianBlur(Ys,3); Yf=np.minimum(Yf,cv2.medianBlur(Ys,5)*1.22); Yf=guided(Yf,2,.0045); q=ss(.11,.30,box(Yl,14)); Ys=(Yl*(1-q)+Yf*q)[:,60:-60]      # fine dust where it is bright, no grain in the dark
haze=B(Ys,150); far=np.exp(-(np.abs(b)/17.)**1.6); sky=np.percentile(Ys[int(H*.03):int(H*.2)],50)
det=Ys/np.maximum(B(Ys,26),1e-4); det2=Ys/np.maximum(B(Ys,7),1e-4); v=np.clip(Ys-sky*1.3,0,None); v=v*np.clip(det,.05,2.4)**1.25*np.clip(det2,.3,1.8)**.9; v/=np.percentile(v,99.8); v=v**1.22*(.16+.84*far)
kY=k@np.array([.25,.6,.15],np.float32); ks=B(k,2.2); kc=ks/np.maximum(ks.max(-1,keepdims=True),1e-3)      # true colour differences
core=np.exp(-(l/34)**2-(b/13)**2); warm=np.array([1.,.77,.50],np.float32); cool=np.array([.56,.72,1.],np.float32); t=np.clip(core*1.15,0,1)[...,None]; base=cool*(1-t)+warm*t
dust=np.clip(1-det,0,1)[...,None]; base=base*(1-dust*.75)+np.array([1.,.56,.34],np.float32)*dust*.75; col=base*(.72+.28*kc); col/=np.maximum(col.max(-1,keepdims=True),1e-3)
m=v[...,None]*col
# glowing hydrogen clouds, at their true places and sizes (l, b, radius deg, strength, colour)
R=np.random.default_rng(4); n=lambda s:(lambda z:z/z.std())(cv2.resize(cv2.GaussianBlur(R.standard_normal((H//s,W//s)).astype(np.float32),(0,0),1.4),(W,H),interpolation=cv2.INTER_CUBIC)); tx=.55*n(6)+.45*n(15)+.3*n(3); pk=(1.,.30,.42); bl=(.42,.62,1.); ye=(1.,.72,.38)
for L,Bq,r,s,c in[(6.0,-1.2,.75,.95,pk),(7.0,-.25,.35,.7,pk),(17.0,.8,.6,.6,pk),(15.1,-.7,.45,.75,pk),(18.3,1.8,.7,.28,pk),(351.2,.6,.6,.6,pk),(353.2,.9,.6,.5,pk),(85.2,-.8,1.5,.42,pk),(78.4,2.2,2.6,.24,pk),(74,-8.5,1.6,.10,pk),(287.6,-.8,1.4,.8,pk),(305,.1,.7,.3,pk),(206.3,-2.1,.9,.4,pk),(134.8,.9,1.1,.35,pk),(137.6,1.2,1.0,.32,pk),(160.4,-12.2,1.4,.22,pk),(209,-19.4,.7,.9,pk),(206.5,-16.4,.7,.3,pk),(196,-12,4.6,.10,pk),(99.3,3.7,1.3,.2,pk),(353.1,16.9,1.7,.20,bl),(351.6,15.1,1.6,.26,ye),(351.0,17.2,1.1,.12,bl),(166.6,-23.5,1.0,.16,bl),(6.3,23.6,5.0,.05,pk)]:
    dl=((l-L+180)%360-180)*np.cos(np.radians(b)); d=np.sqrt(dl**2+(b-Bq)**2)/r; q=np.exp(-d**2*1.1)*(.62+.5*np.clip(tx,-1.1,2.2))*np.clip(det2,.4,1.4); m+=(np.clip(q,0,None)*s*.30)[...,None]*np.array(c,np.float32)
G_=m@np.array([.25,.6,.15],np.float32); c_=(1-ss(.10,.62,G_))*(1-.75*np.exp(-(l/15)**2-(b/9)**2)); m*=1+c_[...,None]*np.array([-.42,-.20,.34],np.float32); m+=np.array([.0014,.0024,.0075],np.float32); np.save('gmap.npy',m.astype(np.float32)); print(m.shape,np.percentile(m,[50,95,99,99.9]).round(3))
np.save('dens.npy',cv2.resize(B(v,3),(1300,650),interpolation=cv2.INTER_AREA)); p=lambda q,e=1.6:(np.clip(1-np.exp(-q*e),0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1]
cv2.imwrite('g1.png',np.vstack([p(cv2.resize(m[H//2-620:H//2+620],(2000,382),interpolation=cv2.INTER_AREA)),p(cv2.resize(m[H//2-560:H//2+560,W//2-1000:W//2+1000],(2000,1120)))]))
