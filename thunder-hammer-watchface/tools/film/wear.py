"""what he wears: every piece is built round the body at rest and then moves with the bones"""
import numpy as np, pose, body; from pose import B,I,U; from noise import *; from hammer import braid,rune,seg
from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter as GF
SKIN=B.rest[:13380]; TREE=cKDTree(SKIN); WB=B.W[:13380]
Jn=lambda n,e='head':getattr(B,e)[I[n]]
ARM=[i for n,i in I.items() if n.split('.')[0].startswith(('upperarm','lowerarm','wrist','finger','metacarpal'))]; LEG=[i for n,i in I.items() if n.split('.')[0].startswith(('upperleg','lowerleg','foot','toe'))]
warm=WB[:,ARM].sum(1); wleg=WB[:,LEG].sum(1); used=np.zeros(13380,bool); used[np.unique(B.faces[:13378])]=True
KEEP=6
def few(W):
    """only the strongest bones of every point: which, and how much"""
    if isinstance(W,tuple): return W
    W=np.asarray(W,np.float32); i=np.argpartition(-W,KEEP-1,axis=1)[:,:KEEP]; w=np.take_along_axis(W,i,1); return i.astype(np.uint8),w/w.sum(1,keepdims=True)
def weights(P,k=24,only=None):
    if len(P)>40000: q=[few(weights(P[i:i+40000],k,only)) for i in range(0,len(P),40000)]; return tuple(np.concatenate([a[j] for a in q]) for j in (0,1))
    idx=np.flatnonzero(used if only is None else used&only); t=cKDTree(SKIN[idx]); d,i=t.query(P,k=k); w=1/(d+.01)**2; w/=w.sum(1,keepdims=True); return np.einsum('pk,pkb->pb',w,WB[idx][i])
def quad(nu,nv,o=0,ring=False):
    i=np.arange(nu*nv).reshape(nu,nv)+o; j=np.roll(i,-1,1) if ring else None
    return (np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1) if ring else np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1)).reshape(-1,4)
class Tube:
    """a smooth shell round part of the body: radius over the way along an axis and the angle"""
    def __init__(s,a,b,mask,ns=60,nt=72,blur=(2.,2.5),ref=(0,-1,0),pct=92):
        s.a,s.b=np.asarray(a),np.asarray(b); s.ax=U(s.b-s.a); s.L=np.linalg.norm(s.b-s.a); s.e=U(np.asarray(ref)-np.asarray(ref)@s.ax*s.ax); s.f=np.cross(s.ax,s.e); p=SKIN[mask&used]; q=p-s.a; u=q@s.ax/s.L; x,y=q@s.e,q@s.f; s.ns,s.nt=ns,nt; R=np.full((ns,nt),np.nan); cu=(np.arange(ns)+.5)/ns; th=np.arctan2(y,x); r=np.hypot(x,y)
        for i in range(ns):
            for j in range(nt):
                t=(j+.5)/nt*2*np.pi; d=np.abs((th-t+np.pi)%(2*np.pi)-np.pi); w=(np.abs(u-cu[i])*s.L<.035)&(d<.16); R[i,j]=np.percentile(r[w],pct) if w.sum()>1 else np.nan
        m=np.nanmedian(R,1,keepdims=True); m=np.where(np.isnan(m),np.nanmedian(R),m); R=np.where(np.isnan(R),m,R); s.R=GF(R,blur,mode=('nearest','wrap'))
    def r(s,u,t):
        a=np.clip(np.asarray(u)*s.ns-.5,0,s.ns-1.001); b=(np.asarray(t)/(2*np.pi)*s.nt-.5)%s.nt; i=a.astype(int); j=b.astype(int)%s.nt; fa,fb=a-i,b-np.floor(b); k=(j+1)%s.nt; R=s.R; return (R[i,j]*(1-fb)+R[i,k]*fb)*(1-fa)+(R[i+1,j]*(1-fb)+R[i+1,k]*fb)*fa
    def at(s,u,t,h=0.): R=s.r(u,t)+h; return s.a+np.multiply.outer(np.asarray(u)*s.L,s.ax)+np.multiply.outer(R*np.cos(t),s.e)+np.multiply.outer(R*np.sin(t),s.f)
WAIST=Jn('spine04')[2]; NECK=Jn('neck01'); SHO=Jn('upperarm01.L')
torso=Tube((0,Jn('spine04')[1]-.01,WAIST-.13),(0,NECK[1]+.01,NECK[2]),(warm<.35)&(wleg<.6),70,90,(2.5,3.),pct=97)
side={}
for sd in 'LR':
    lo=WB[:,[I['lowerarm01.'+sd],I['lowerarm02.'+sd]]].sum(1)>.35; up=WB[:,[I['upperarm01.'+sd],I['upperarm02.'+sd]]].sum(1)>.35; lg=WB[:,[I['lowerleg01.'+sd],I['lowerleg02.'+sd]]].sum(1)>.35
    side[sd]=dict(low=Tube(Jn('lowerarm01.'+sd),Jn('wrist.'+sd),lo,40,48,(1.5,2.)),up=Tube(Jn('upperarm01.'+sd),Jn('lowerarm01.'+sd),up,40,48,(1.5,2.)),leg=Tube(Jn('lowerleg01.'+sd),Jn('foot.'+sd),lg,40,48,(1.5,2.)))
P={}      # name -> points, faces, attributes (hollow, worn, rune), kind of stuff, weights
def add(n,V,F,A,stuff,W): P[n]=(np.asarray(V,np.float32),F.astype(np.int32),np.asarray(A,np.float32),stuff,few(W))
def grid(u0,u1,t0,t1,nu,nv): return np.meshgrid(np.linspace(u0,u1,nu),np.linspace(t0,t1,nv),indexing='ij')
def shade(h,s=3.,k=.0018): d=np.clip((GF(h,s)-h)/k,-1,1); return np.clip(d,0,1),np.clip(-d,0,1)
def medal(n,c,nrm,up,rad,W,bulge=.010,rn='thurs',stuff='steel',glow=1.,N=100):
    """a round brooch: plait round a rune, like the one on the hammer"""
    a,b=np.meshgrid(np.linspace(.0,1,N),np.linspace(0,2*np.pi,4*N,endpoint=False),indexing='ij'); q=a; x,y=q*np.cos(b),q*np.sin(b); h=bulge*(1-q**4)+.0012*np.exp(-((q-.95)/.03)**2); k=rad/.098; h=h+soft(.66,.68,q)*(1-soft(.90,.93,q))*(braid(b*8,(q-.79)/.125,3,.34)*.0052-.0030)*k-.0022*k*(1-soft(.58,.60,q)); r=rune(rn,x/.40,y/.40)*.40; cut=1-soft(.04,.075,r); h=h-.0032*k*cut; hol,wo=shade(h,3,.0014*k); nrm=U(nrm); up=U(up-np.dot(up,nrm)*nrm); rt=np.cross(up,nrm); V=c+np.multiply.outer(x*rad,rt)+np.multiply.outer(y*rad,up)+np.multiply.outer(h-.004*(q>.985),nrm); add(n,V.reshape(-1,3),quad(N,4*N,0,True)[:, ::-1],np.stack([hol,wo,cut*glow],-1).reshape(-1,3),stuff,np.repeat(np.asarray(W)[None],V.size//3,0))
def one(**k): w=np.zeros(len(B.bones)); [w.__setitem__(I[a.replace('_','.') if a[-2]=='_' else a],b) for a,b in k.items()]; return w/w.sum()
def build():
    zu=lambda z:(z-torso.a[2])/(torso.b[2]-torso.a[2]); body_only=warm<.25
    # the chest armour of his picture: dark blue panels, bright steel in the middle, round steel discs
    NU,NT=430,1040; u,t=grid(.0,1.0,-np.pi,np.pi,NU,NT); z=torso.a[2]+u*torso.L; ta=np.abs(t); Lz=(z-WAIST)/(NECK[2]-WAIST); X=t*.215; aX=np.abs(X)
    h=np.full_like(u,.014); st=np.full_like(u,-1.)
    def line(d,w=.0016,k=.0026): return -k*np.exp(-(d/w)**2)
    mid=.030+.052*soft(.42,.95,Lz)+.012*soft(.40,.0,Lz); plate=(aX<mid)&(Lz>.30)&(Lz<1.02); e=np.minimum(mid-aX,(Lz-.30)*.56); pl=np.where(plate,soft(0,.005,e),0); h=h+.0065*pl+.0035*pl*np.exp(-((aX-.0)/.006)**2); notch=np.abs(aX-(.012+.085*np.clip(Lz-.52,0,1))); h=h+np.where(plate,line(notch,.0017,.0030)+line(np.abs(Lz-.52-aX*1.2)*.56,.0016,.0030)+.0012*np.exp(-((e-.006)/.0016)**2),0); st=np.where(plate&(e>.0012),0.,st)
    tr=.0032*np.exp(-((aX-mid-.010)/.0034)**2)*(Lz>.05)*(Lz<1.0); h=h+tr
    for a0,b0 in ((.150,.30),(.214,.62)): h=h+line(aX-(a0-.035*np.clip(1-Lz,0,1)+.022*np.sin(Lz*3.1)),.0019,.0034)
    for c0 in (.10,.205,.31): h=h+np.where((aX>mid+.012)&(aX<.19),line(Lz*.56-c0*.56-.10*(aX-.05)**1*.9+.012*np.cos(aX*18),.0022,.0038),0)+.0024*soft(0,.02,(Lz*.56-c0*.56-.09*(aX-.05)+.012*np.cos(aX*18)))*(Lz*.56-c0*.56-.09*(aX-.05)+.012*np.cos(aX*18)<.055)*(Lz<.45)*(aX>mid+.012)
    che=(Lz>.46)&(aX>mid+.014); h=h+.0055*soft(.46,.50,Lz-.18*(aX-.05))*(aX>mid+.014)*(1-soft(1.9,2.1,ta)); h=h+np.where(che,line((Lz-.49-.2*(aX-.05))*.56,.0020,.0036),0)
    weave=.00045*np.sin(X*900+z*520)*np.sin(z*900-X*300); leather=.0009*fbm(X*40,z*40,0.,5,4); h=h+np.where(st<0,weave+leather,.0006*fbm(X*30,z*30,0.,4,9)-.0012*soft(.45,.8,value(X*55,z*55,0.,6))); hol,wo=shade(h,3,.0016); V=torso.at(u,t%(2*np.pi),h)
    add('cuirass',V.reshape(-1,3),quad(NU,NT),np.stack([hol,wo,st],-1).reshape(-1,3),'armour',weights(V.reshape(-1,3),30,body_only))
    def spot(x,lz,h0=.0): return torso.at(np.array((WAIST+lz*(NECK[2]-WAIST)-torso.a[2])/torso.L),np.array((x/.215)%(2*np.pi)),h0)
    for s,sd in ((1,'L'),(-1,'R')):
        for j,(x,lz,r) in enumerate(((.118,.76,.036),(.108,.44,.030),(.100,.17,.026))):
            c=spot(s*x,lz,.019); q1,q2=spot(s*(x+.02),lz,.019)-spot(s*(x-.02),lz,.019),spot(s*x,lz+.03,.019)-spot(s*x,lz-.03,.019); nm=U(np.cross(q1,q2))*s; nm=nm*np.sign(-nm[1]); medal(f'disc{sd}{j}',c,nm,q2,r,weights(c[None],30,body_only)[0],bulge=.012,rn=('thurs','ur','reid')[j],glow=0.)
        c=spot(s*.165,.985,.058)+np.array([0,-.012,.006]); medal('clasp'+sd,c,(s*.45,-1,.35),(0,0,1),.047,weights(c[None],40,body_only)[0],bulge=.016,rn='ur' if s>0 else 'reid',glow=0.)
    # belt, buckle, and the hanging strips with the wool under them
    u,t=grid(zu(WAIST-.050),zu(WAIST+.085),0,2*np.pi,150,720); q=(u-zu(WAIST-.050))/(zu(WAIST+.085)-zu(WAIST-.050))*2-1; bw=(q*2.5+.55*np.sin(t+.5)+.20*np.sin(2*t))%1; h=.026+.0055*np.sin(np.pi*bw)**.45-.004*soft(.9,1,np.abs(q))+.0009*fbm(t*30,u*60,0.,4,5); hol,wo=shade(h,3); V=torso.at(u,t,h)[:,:-1]; add('belt',V.reshape(-1,3),quad(90,719,0,True),np.stack([hol,wo,0*hol],-1)[:,:-1].reshape(-1,3),'leather',weights(V.reshape(-1,3),30,body_only))
    c=torso.at(np.array(zu(WAIST-.010)),np.array(0.),.036); medal('buckle',c,(0,-1,0),(0,0,1),.060,one(pelvis_L=.5,pelvis_R=.5) if False else weights(c[None],30,body_only)[0])
    hipc=torso.at(np.full(200,zu(WAIST-.03)),np.linspace(0,2*np.pi,200,endpoint=False),0); cen=hipc.mean(0)
    def skirt(u,t,h,fl,fold=0.,nf=17,ph=0.):
        """hangs from the belt: u from 0 to 1 is the way down in metres"""
        R=torso.r(np.full_like(t,zu(WAIST-.040)),t)+.018+h; R=R+fl*u+fold*np.cos(nf*t+ph+2.1*np.sin(3*t))*np.clip(u/.25,0,1); x=R*np.cos(t); y=R*np.sin(t); return np.stack([cen[0]+x*torso.e[0]+y*torso.f[0],torso.a[1]+x*torso.e[1]+y*torso.f[1],WAIST-.045-u+0*t],-1)
    def legw(V,u):
        """near the belt with the hips, lower down more and more with the nearer leg"""
        s=soft(-.10,.10,V[...,0]); k=.62*soft(.04,.40,u); w=np.zeros(V.shape[:-1]+(len(B.bones),),np.float32); w[...,I['root']]=1-k; w[...,I['upperleg01.L']]=k*s; w[...,I['upperleg01.R']]=k*(1-s); return w.reshape(-1,len(B.bones))
    VV=[];FF=[];AA=[];WW=[];o=0
    for s_ in (1,-1):
        for lay,(ln,hh0,cs) in enumerate(((.52,.010,(.98,1.50,2.02,2.50)),(.33,.022,(.80,1.24,1.76,2.26,2.74)))):
            for j,tc in enumerate(cs):
                a,b=np.meshgrid(np.linspace(0,1,120),np.linspace(-1,1,40),indexing='ij'); wdt=.245*np.where(a>.95,1-.35*((a-.95)/.05)**2,1); uu=a*(ln+.02*np.sin(j*2.3+lay)); tt=s_*tc+b*wdt; lat=np.abs(((a*ln/.060+b*.9)%1)-.5)*.060; lat2=np.abs(((a*ln/.060-b*.9)%1)-.5)*.060; cross=np.exp(-(np.minimum(lat,lat2)/.0022)**2); inn=(np.abs(b)<.80)&(a<.95); hg=hh0+.0035*(1-b**2)+.0015*np.exp(-((np.abs(b)-.90)/.06)**2)-.0012*np.exp(-((np.abs(b)-.80)/.04)**2)-.0020*cross*inn+.0007*fbm(a*9+j,b*3,0.,4,7+lay); stud=0
                for c0 in (.14,.86): dd=np.hypot((a-c0)*ln,b*.045); stud=np.maximum(stud,np.sqrt(np.clip(1-(dd/.0110)**2,0,1)))
                hg=hg+.005*stud; ho,wo=shade(hg,1.6,.0012); V=skirt(uu,tt,hg,.10); VV.append(V.reshape(-1,3)); FF.append(quad(120,40,o)[:, ::-1]); AA.append(np.stack([ho,np.clip(wo+.25*(np.abs(b)>.9),0,1),0*a-(stud>.05)],-1).reshape(-1,3)); WW.append(legw(V,uu)); o+=4800
    add('strips',np.concatenate(VV),np.concatenate(FF),np.concatenate(AA),'leather',np.concatenate(WW))
    for s_,sd in ((1,'L'),(-1,'R')):
        for j,(tc,dz) in enumerate(((.56,-.012),(.66,-.115))): c=torso.at(np.array(zu(WAIST+dz)),np.array((s_*tc)%(2*np.pi)),.040 if j==0 else .046); medal(f'hip{sd}{j}',c,(s_*.55,-1,.05),(0,0,1),.036-.006*j,weights(c[None],30,body_only)[0],rn=('thurs','ur')[j],glow=0.)
    for sd in 'LR':
        low,up,leg=(side[sd][k] for k in ('low','up','leg')); m=WB[:,[I['lowerarm01.'+sd],I['lowerarm02.'+sd],I['upperarm02.'+sd],I['wrist.'+sd]]].sum(1)>.5
        # bracer: leather, five steel splints, a plait at both ends
        u,t=grid(.10,.93,0,2*np.pi,300,520); q=u*low.L; L0,L1=.10*low.L,.93*low.L; e=np.minimum(q-L0,L1-q); h=.009+.0006*fbm(t*9,u*30,0.,4,3); rg=(e<.030); h=h+np.where(rg,.0035+(braid(t*7,(e-.015)/.0115,3,.34)*.0044-.0015)*(np.abs(e-.015)<.0135),0); k=6; pt=((t/(2*np.pi)*k)%1-.5)*2; spl=(1-soft(.60,.66,np.abs(pt)))*soft(.033,.036,e); h=h+spl*(.0042+.0022*np.exp(-(pt/.10)**2)-.0016*np.exp(-((np.abs(pt)-.46)/.05)**2)); h=h+.0028*np.sqrt(np.clip(1-((np.abs(pt)*.030)**2+(e-.048)**2)/.0055**2,0,1)); hol,wo=shade(h,2.5); V=low.at(u,t,h)[:,:-1]; st=np.where(rg|(spl>.5),0.,-1.); add('bracer'+sd,V.reshape(-1,3),quad(300,519,0,True),np.stack([hol,wo,st],-1)[:,:-1].reshape(-1,3),'mixed',weights(V.reshape(-1,3),16,m))
        # shoulder plates: three bent sheets of steel, one under the other
        s=1 if sd=='L' else -1; c=Jn('upperarm01.'+sd); out=U(Jn('upperarm02.'+sd,'tail')-c); out=U(out*.55+np.array([s*.75,0,.12])); upv=U(np.array([0,0,1.])-out[2]*out); fw=np.cross(out,upv)
        a,b=np.meshgrid(np.linspace(0,1,13),np.linspace(-1,1,11),indexing='ij'); wd=np.where(a<.5,1,np.sqrt(np.clip(1-((a-.5)/.52)**2,0,1))); hh=.0042*(1-b**2)+.0020*np.exp(-(b/.13)**2)*(1-.6*a)+.0010*np.exp(-((np.hypot(b,np.clip(a-.5,0,1)*1.95)-.86)/.06)**2); ho,wo=shade(np.pad(hh,4,mode='edge'),1.5,.0012); ho,wo=ho[4:-4,4:-4],wo[4:-4,4:-4]
        def dome(A,Bz,H): 
            R=.126-.010*soft(.7,1.5,A)+H; n_=np.multiply.outer(np.cos(Bz),upv)+np.multiply.outer(np.sin(Bz),fw); pr=np.sin(A)[...,None]*out+np.cos(A)[...,None]*n_; return c+np.array([0,.004,-.022])+out*(.030*soft(.5,1.5,A))[...,None]+R[...,None]*pr*np.array([1,1.08,1])
        VV=[];FF=[];AA=[];WW=[];o=0; rs=np.random.RandomState(8)
        for k,a0 in enumerate(np.arange(1.50,-.32,-.125)):
            ring=max(np.sin(max(a0,.25)+.18),.35)*.13*3.7; n=max(int(ring/.030),6)
            for j in range(n):
                tc=-1.85+3.7*(j+.5+.5*(k%2))/n; ang=a0+(a-.15)*.30; bz=tc+b*wd*.56*3.7/n; V=dome(ang,bz,hh+.0095*a+rs.uniform(0,.001)); VV.append(V.reshape(-1,3)); FF.append(quad(13,11,o)[:, ::(1 if sd=='L' else -1)]); AA.append(np.stack([np.clip(ho+.7*(a<.12),0,1),np.clip(wo+rs.uniform(-.2,.2),0,1),0*a],-1).reshape(-1,3)); kk=np.clip(.72-.36*a0,.15,.7); WW.append(np.repeat(one(**{'clavicle_'+sd:kk,'upperarm01_'+sd:1-kk})[None],143,0)); o+=143
        add('scales'+sd,np.concatenate(VV),np.concatenate(FF),np.concatenate(AA),'bluesteel',np.concatenate(WW))
        a,b=grid(1.50,1.78,-1.9,1.9,70,420); w=(a-1.50)/.28; h=.010+.0030*np.sin(np.pi*np.clip(w,0,1))+(braid(b*13,(w-.5)*2.5,3,.36)*.0042-.0018)*(np.abs(w-.5)<.40); hol,wo=shade(h,2.5,.0013); V=dome(a,b,h); add('rim'+sd,V.reshape(-1,3),quad(70,420)[:, ::(1 if sd=='L' else -1)],np.stack([hol,wo,0*a],-1).reshape(-1,3),'steel',np.repeat(one(**{'clavicle_'+sd:.16,'upperarm01_'+sd:.84})[None],a.size,0))
        # wraps round the shins
        u,t=grid(-.02,.99,0,2*np.pi,360,200); p=u*13-t/(2*np.pi); q=p%1; h=.014+.0050*(1-q)*soft(0,.06,q)+.0010*fbm(t*5,u*30,0.,4,17); hol,wo=shade(h,3); V=leg.at(u,t,h)[:,:-1]; ml=WB[:,[I['lowerleg01.'+sd],I['lowerleg02.'+sd],I['upperleg02.'+sd],I['foot.'+sd]]].sum(1)>.5; add('wrap'+sd,V.reshape(-1,3),quad(360,199,0,True),np.stack([hol,wo,0*u],-1)[:,:-1].reshape(-1,3),'wrap',weights(V.reshape(-1,3),20,ml))
    # trousers and boots: the skin of the legs, moved outwards
    nr=normals(SKIN,B.faces[:13378]); f=B.faces[:13378]; hip=(wleg>.3)|(SKIN[:,2]<WAIST-.06); 
    k=(hip&(SKIN[:,2]>.30)&(SKIN[:,2]<WAIST-.02)&(warm<.2))[f].all(1); fold=.0075*fbm(SKIN[:,0]*17+SKIN[:,2]*6,SKIN[:,2]*17,SKIN[:,1]*14,4,19)+.006*np.exp(-((SKIN[:,2]-.62)/.09)**2)*np.sin(SKIN[:,2]*120+6*np.sin(SKIN[:,0]*9)); add('trousers',SKIN+nr*(.016+fold)[:,None],f[k],np.zeros((13380,3)),'wool',WB)
    for sd in 'LR':
        an=Jn('foot.'+sd); toe=Jn('toe2-1.'+sd) if 'toe2-1.'+sd in I else an+np.array([0,-.16,-.06]); d=toe-an; d[2]=0; d=U(d); sidev=np.array([-d[1],d[0],0.]); L=.335; u,t=grid(0,1,0,2*np.pi,120,120); wd=.050+.016*np.exp(-((u-.68)/.20)**2)-.010*np.exp(-((u-.34)/.14)**2); wd=wd*np.sqrt(np.clip(1-((u-.5)/.5)**8,0,1))+.001; top=.125*(1-soft(.18,.78,u))+.070-.022*soft(.8,1.,u); top=top*np.sqrt(np.clip(1-((u-.5)/.5)**10,0,1)); cy,sz=np.cos(t),np.sin(t); z=np.where(sz>0,sz*top,sz*.018)+.018; x=np.sign(cy)*np.abs(cy)**.8*wd*(1-.35*np.clip(z/.2,0,1)); h=.003*fbm(u*9,t*2,0.,4,31)+.004*np.sin(u*46)*np.exp(-((u-.52)/.13)**2)*(sz>0); V=an*np.array([1,1,0])+np.multiply.outer((u-.27)*L,d)+np.multiply.outer(x,sidev)+np.multiply.outer(z+h*(sz>0),np.array([0,0,1.])); V=V[:,:-1]; add('shoe'+sd,V.reshape(-1,3),quad(120,119,0,True)[:, ::-1],np.zeros((120*119,3)),'boots',np.repeat(one(**{'foot_'+sd:1})[None],120*119,0))
def normals(v,f): a=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,3]]-v[f[:,1]]); n=np.zeros_like(v); [np.add.at(n,f[:,i],a) for i in range(4)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
if __name__=='__main__':
    import time,pickle; t=time.time(); build(); pickle.dump(P,open( __import__('os').environ['FILM']+'/cache_wear.pkl','wb')); print({k:len(v[0]) for k,v in P.items()},sum(len(v[0]) for v in P.values()),round(time.time()-t,1)); print('waist',WAIST,'neck',NECK,'sho',SHO,'radius',torso.R.min(),torso.R.max())
