"""a real 3-D landscape (height field seen from a lake shore), drawn in the same view as the sky; three lights: night, twilight, day"""
from geo import *
import sys
N=3000; SZ=52000.; c=N/2; mpp=SZ/N
def terrain():
    """ridged mountains, eroded valleys, a lake in front of the viewer; metres"""
    wx,wy=fb(N,5,5,301)*110,fb(N,5,5,341)*110; Y,X=np.mgrid[0:N,0:N].astype(np.float32); o=np.zeros((N,N),np.float32); w=np.ones((N,N),np.float32); a=1.
    for k in range(9):
        q=fb(N,8*2**k,1,400+k) if 8*2**k<N else 0; r=np.clip(1-np.abs(q)/1.35,0,1)**2; o+=a*r*w; w=np.clip(r*1.7,0,1)*.75+.25*w; a*=.50
    o=cv2.remap(o,X+wx,Y+wy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); o=(o-o.min())/(np.percentile(o,99.7)-o.min())
    x=(X-c)*mpp; y=(Y-c)*mpp; d=np.hypot(x,y); big=fb(N,6,3,77); far=ss(5200,15500,d+1500*big); h=2350*o**1.25*far*(.80+.22*np.clip(big,-2,2))+170*far-150*(1-ss(3600,6400,d+1400*fb(N,14,5,88)))+90*fb(N,30,6,12)*ss(4200,7000,d); return np.where(h<0,0,h).astype(np.float32)
def panorama():
    h=terrain(); gy,gx=np.gradient(h,mpp); f1=fb(N,300,3,5); f2=fb(N,90,4,6)
    AZ=np.arange(-118,118,.05,dtype=np.float32); A1,A0,dA=15.,-62.,.045; AL=np.arange(A1,A0,-dA,dtype=np.float32); ds=np.concatenate([np.geomspace(260,6000,260),np.linspace(6010,25500,1500)]).astype(np.float32); hv=95.
    s,k=np.sin(np.radians(AZ)),np.cos(np.radians(AZ)); mx=(c+ds[:,None]*s[None]/mpp).astype(np.float32); my=(c+ds[:,None]*k[None]/mpp).astype(np.float32); S=lambda a:cv2.remap(a,mx,my,cv2.INTER_LINEAR)
    H=S(h); an=np.degrees(np.arctan((H-hv)/ds[:,None])); cm=np.maximum.accumulate(an,0); nA=len(AL); idx=np.full((nA,len(AZ)),-1,np.int32)
    for j in range(len(AZ)): i=np.searchsorted(cm[:,j],AL,side='left'); idx[:,j]=np.where(i<len(ds),i,-1)
    jj=np.broadcast_to(np.arange(len(AZ)),idx.shape); hit=idx>=0; ii=np.maximum(idx,0); G=lambda a:S(a)[ii,jj]; hh=H[ii,jj]; D=ds[ii]; NX,NY=G(gx),G(gy); nn=np.sqrt(NX**2+NY**2+1); T1,T2=G(f1),G(f2); lake=(hh<1.)&hit&(AL[:,None]<0)
    return AZ,AL,dict(hit=hit,h=hh,d=D,nx=-NX/nn,ny=-NY/nn,nz=1/nn,t1=T1,t2=T2,lake=lake)
SKYG=dict(  # sky colour by altitude: horizon, 12 deg, 40 deg, 90 deg (linear light)
 night=[(.0100,.0230,.060),(.0050,.0138,.043),(.0022,.0070,.0265),(.0012,.0040,.0170)], dusk=[(.30,.15,.12),(.095,.090,.17),(.018,.040,.125),(.006,.015,.062)], day=[(.26,.42,.68),(.105,.235,.54),(.034,.108,.375),(.014,.050,.225)])
def grad(kind,al): t=np.clip(al,0,90); return np.stack([np.interp(t,[0,12,40,90],[q[i] for q in SKYG[kind]]) for i in range(3)],-1).astype(np.float32)
def glow(al,az,side):
    """sunset light around the west (side=1) or east (-1) point"""
    a=np.radians(az-side*84); e=np.radians(np.maximum(al,0)); g=np.degrees(np.arccos(np.clip(np.cos(e)*np.cos(a),-1,1))); b=np.exp(-(np.maximum(al,0)/7.5))*np.exp(-(g/44)**2); w=np.exp(-np.maximum(al,0)/16)*np.exp(-(g/62)**2); return b[...,None]*np.array([1.55,.50,.10],np.float32)*.95+w[...,None]*np.array([.55,.17,.16],np.float32)*.55
def shade(AZ,AL,p,kind):
    side=-1 if kind=='dawn' else 1; dk=kind in('dusk','dawn'); base='dusk' if dk else kind
    V={'day':(-48,36,(1.25,1.10,.92),(.16,.24,.40)),'night':(42,44,(.050,.078,.135),(.008,.016,.040)),'dusk':(84,5,(.95,.42,.18),(.075,.085,.17)),'dawn':(-84,5,(.95,.42,.18),(.075,.085,.17))}[kind]; az,el=np.radians(V[0]),np.radians(V[1]); L=np.array([math.cos(el)*math.sin(az),math.cos(el)*math.cos(az),math.sin(el)]); nl=np.clip(p['nx']*L[0]+p['ny']*L[1]+p['nz']*L[2],0,1)
    snow=ss(1050,1500,p['h']+230*p['t2']+110*p['t1'])*ss(.60,.78,p['nz']+.05*p['t1']); rock=np.array([.20,.175,.155])*(1+.22*p['t1'])[...,None]; wood=np.array([.030,.050,.026])*(1+.35*p['t1'])[...,None]; fw=(1-ss(430,980,p['h']+170*p['t2']))[...,None]; alb=np.clip(rock*(1-fw)+wood*fw,.01,1); alb=alb*(1-snow[...,None])+np.array([.80,.84,.90])*snow[...,None]
    col=alb*(nl[...,None]*np.array(V[2])*1.35+np.array(V[3])*(.55+.45*p['nz'][...,None])); hz=grad(base,np.full_like(p['d'],1.)); 
    if dk: hz=hz*.75+.5*glow(np.full(p['d'].shape,2.),np.broadcast_to(AZ,p['d'].shape),side)*.55
    f=1-np.exp(-np.clip(p['d']-3500,0,None)/{'day':30000,'night':21000,'dusk':17000}[base]); mist=np.exp(-np.clip(p['h'],0,None)/160)*.42*ss(4500,9000,p['d']); f=np.clip(f+mist*(1-f),0,1)[...,None]; col=col*(1-f)+hz*f*{'day':.80,'night':.95,'dusk':.80}[base]
    # lake: mirror of the far shore and sky, broken by ripples that shorten with distance
    r=np.random.default_rng(3); nA,nz=len(AL),len(AZ); rp=cv2.GaussianBlur(r.standard_normal((nA,nz)).astype(np.float32),(0,0),sigmaX=26,sigmaY=.9); rp/=rp.std(); rp2=cv2.GaussianBlur(r.standard_normal((nA,nz)).astype(np.float32),(0,0),sigmaX=90,sigmaY=4); rp2/=rp2.std(); al=AL[:,None]+0*rp; amp=.10+.055*np.clip(-al,0,20); ma=np.clip(-al*1.0+amp*(rp*1.0+.7*rp2),.02,40)
    row=((AL[0]-ma)/(AL[0]-AL[1])).astype(np.float32); X=np.broadcast_to(np.arange(nz,dtype=np.float32),row.shape).copy(); full=np.where(p['hit'][...,None],col,grad(base,np.broadcast_to(AL[:,None],p['d'].shape))+(glow(np.broadcast_to(AL[:,None],p['d'].shape),np.broadcast_to(AZ,p['d'].shape),side)*.6 if dk else 0)).astype(np.float32); m=cv2.remap(full,X,row,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); hi=ma>AL[0]; m[hi]=(grad(base,ma)+(glow(ma,np.broadcast_to(AZ,ma.shape),side)*.6 if dk else 0))[hi]
    fr=(.30+.62*np.exp(np.minimum(al,0)/9.))[...,None]; wtr=m*fr+np.array({'day':(.006,.022,.040),'night':(.0004,.001,.003),'dusk':(.004,.006,.012)}[base]); shore=np.exp(-np.clip(p['h'],0,99)/2.); return np.where(p['lake'][...,None],wtr,col).astype(np.float32)
XW,YW0,YW1=12.6,-9.2,8.9          # the painted sheet, wider than the window so the view can look left and right
def sheet(): w,h=round(2*XW*ZH),round((YW1-YW0)*ZH); X,Y=np.meshgrid((np.arange(w)+.5)/ZH-XW,YW1-(np.arange(h)+.5)/ZH); return X.astype(np.float32),Y.astype(np.float32)
if __name__=='__main__':
    AZ,AL,p=panorama(); X,Y=sheet(); al,az=altaz(X,Y); al=al.astype(np.float32); az=az.astype(np.float32); mx=((az-AZ[0])/.05).astype(np.float32); my=((AL[0]-al)/(AL[0]-AL[1])).astype(np.float32); rm=lambda a:cv2.remap(a,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    a=rm(cv2.GaussianBlur(p['hit'].astype(np.float32),(0,0),.7)); a=np.where(al>14,0,a); o=dict(a=a.astype(np.float16))
    for k in('night','dusk','dawn','day'):
        o['g_'+k]=rm(shade(AZ,AL,p,k)).astype(np.float16)
        if k!='dawn': o['s_'+k]=grad(k,al).astype(np.float16)
    o['ext']=ss(-.5,11,al).astype(np.float16); o['glw']=glow(al,az,1).astype(np.float16); o['gle']=glow(al,az,-1).astype(np.float16); print('sheet',X.shape,'highest peak',AL[np.where(p['hit'].any(1))[0][0]])
    for k,v in o.items(): np.save(f'out/{k}.npy',v)
    from show import film; from PIL import Image; t=[]
    for k in('night','dusk','day'): s=o['s_'+k].astype(np.float32)+(o['glw'].astype(np.float32) if k=='dusk' else 0); g=o['g_'+k].astype(np.float32); f=s*(1-a[...,None])+g*a[...,None]; t.append(film(cv2.resize(f,(1000,round(1000*X.shape[0]/X.shape[1])),interpolation=cv2.INTER_AREA)))
    Image.fromarray((np.vstack([q[150:] for q in t])*255).astype(np.uint8)).save('out/d.png')
