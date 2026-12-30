"""Jupiter and Saturn from close by: simulated swirling cloud maps on the real belt layout, real ring gaps, traced light and shadows"""
import os,math,numpy as np,cv2; from numba import njit,prange
from star import n3,fbm,PERM,G3
ss_=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def noise(n,m,o0,octs,seed,g=.6,ax=1.):
    o=np.zeros((m,n),np.float32);a=1;t=0
    for k in range(octs):
        q=o0*2**k; qm=max(2,round(q*m/n*ax)); z=np.random.default_rng(seed+k).standard_normal((qm+3,q)).astype(np.float32); z=np.concatenate([z[:,-2:],z,z[:,:2]],1); X,Y=np.meshgrid((np.arange(n)+.5)/n*q+1.5,(np.arange(m)+.5)/m*qm+.5); o+=a*cv2.remap(z,X.astype(np.float32),Y.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); t+=a*a; a*=g
    return o/math.sqrt(t)
def wrap_remap(a,X,Y): n=a.shape[1]; p=8; b=np.concatenate([a[:,-p:],a,a[:,:p]],1); return cv2.remap(b,((X%n)+p).astype(np.float32),Y.astype(np.float32),cv2.INTER_CUBIC if a.ndim==3 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def jupiter(n=4096):
    m=n//2; lat=90-(np.arange(m)+.5)/m*180; lon=(np.arange(n)+.5)/n*360; LA=np.repeat(lat[:,None],n,1).astype(np.float32); LO=np.repeat(lon[None],m,0).astype(np.float32)
    B=[(-90,.30,.29,.30),(-68,.40,.37,.35),(-56,.50,.44,.39),(-50,.42,.35,.30),(-45,.66,.58,.48),(-40,.50,.39,.30),(-36,.74,.65,.54),(-31,.52,.37,.26),(-27.5,.80,.71,.59),(-23,.90,.83,.71),(-20.5,.70,.52,.36),(-18,.44,.23,.13),(-14,.58,.34,.20),(-11,.68,.47,.31),(-8.5,.40,.20,.11),(-6,.80,.67,.51),(-2,.92,.85,.71),(1,.84,.74,.58),(4,.93,.86,.72),(6.5,.72,.58,.44),(8.5,.36,.17,.09),(12,.46,.21,.11),(15,.55,.30,.17),(18,.42,.24,.15),(20.5,.82,.72,.58),(24,.88,.80,.67),(27,.60,.38,.23),(30,.70,.53,.38),(34,.80,.70,.57),(39,.56,.45,.35),(44,.68,.60,.50),(49,.48,.41,.35),(57,.56,.50,.44),(68,.42,.40,.39),(90,.32,.33,.35)]; B=np.array(B); band=lambda l:np.stack([np.interp(l,B[:,0],B[:,i]) for i in(1,2,3)],-1).astype(np.float32)
    J=np.array([(-90,0),(-60,.1),(-52,.45),(-46,-.2),(-40,.4),(-33,-.25),(-26,.5),(-20,-.75),(-13,.15),(-7,1.5),(0,1.05),(7,1.4),(13,.1),(17.5,-.45),(24,1.9),(31,-.3),(39,.35),(46,-.15),(54,.3),(64,.1),(90,0)]); jet=np.interp(lat,J[:,0],J[:,1]).astype(np.float32)[:,None]
    ps=noise(n,m,18,3,11,.55,1.6)*.55+noise(n,m,52,4,31,.62,1.5)*.42; sh=np.abs(np.gradient(jet[:,0])); sh=cv2.GaussianBlur((sh/sh.max())[:,None].astype(np.float32),(1,0+1),0) if False else np.interp(lat,lat[::-1],(sh/sh.max())[::-1])[:,None]; amp=(.35+.95*np.clip(sh*1.4,0,1))*np.cos(np.radians(LA))**.4
    psi=ps*amp*9.; gx=(np.roll(psi,-1,1)-np.roll(psi,1,1))*.5*(n/4096); gy=np.gradient(psi,axis=0)*(n/4096); u=-gy*7+jet*2.2; v=gx*7
    sp=[(-22.3,205,8.6,5.4,5.0,1)]; r=np.random.default_rng(5); sp+=[(-33.4,(205+26+i*27+r.uniform(-5,5))%360,2.3,1.75,2.6,2) for i in range(9)]+[(15.4,(35+i*73)%360,3.4,1.25,1.4,3) for i in range(5)]+[(40+r.uniform(-3,3),r.uniform(0,360),1.6,1.2,2.0,2) for i in range(9)]+[(-41+r.uniform(-2,2),r.uniform(0,360),1.5,1.1,2.0,2) for i in range(9)]
    d2p=n/360; masks=[]
    for la,lo,a,b,s,k in sp:
        dx=(LO-lo+180)%360-180; dy=LA-la; q=np.sqrt((dx/a)**2+(dy/b)**2); w=np.exp(-np.clip(q-.8,0,9)**2/.22)*np.clip(q/.5,0,1); sg=1.; vt=s*w; e=1-np.clip(np.exp(-np.clip(q-1.05,0,9)**2/.18),0,1)*.92; u=u*e+sg*(-dy/b)/np.maximum(q,.05)*vt*a/b*-1*1.; v=v*e+sg*(-dx/a)/np.maximum(q,.05)*vt*1.*1; masks.append((q,k,dx,dy))
    X,Y=np.meshgrid(np.arange(n,dtype=np.float32),np.arange(m,dtype=np.float32)); DX=np.zeros_like(X); DY=np.zeros_like(X)
    for i in range(110):
        bx,by=X-u*.42,np.clip(Y-v*.42,0,m-1); DX=wrap_remap(DX,bx,by)-u*.42; DY=wrap_remap(DY,bx,by)+(by-Y)
    SX,SY=X+DX,np.clip(Y+DY,0,m-1); la0=90-(SY+.5)/m*180; sam=lambda f:wrap_remap(f,SX,SY); st=noise(n,m,60,6,61,.72,3.4); fi=noise(n,m,210,4,91,.75,2.2); wv=noise(n,m,34,4,71,.6,1.)
    c=band(la0+1.15*sam(wv)*np.clip(np.cos(np.radians(la0)),.2,1)+.5*sam(st)); lum=1+.085*sam(st)+.055*sam(fi)+.035*fi; c=c*lum[...,None]; hue=sam(noise(n,m,24,4,131,.6,1.5)); c=c*(1+hue[...,None]*np.array([.035,-.01,-.05],np.float32)); white=np.clip(sam(noise(n,m,44,5,151,.65,1.8))-1.1,0,1)*np.exp(-((LA+13)/6)**2); c=c+white[...,None]*.35*(np.array([.95,.88,.76])-c)
    for q,k,dx,dy in masks:
        in_=1/(1+np.exp((q-1)/.07)); ang=np.arctan2(dy,dx); sw=.5+.5*np.sin(ang*2+q*13+sam(wv)*1.1)
        if k==1: a_=np.arctan2(dy*1.6,dx); arm=noise(n,m,40,4,211,.6,1.); sp_=np.sin(a_*2+np.clip(q,0,1.3)*11+arm*2.6)*np.clip(q*2,0,1)*np.clip(1.25-q,0,1); col=np.array([.70,.315,.185])*(1+.055*sp_+.075*arm+.05*sam(fi))[...,None]*(1+.10*np.exp(-(q/.30)**2))[...,None]*(1-.16*np.exp(-((q-.92)/.12)**2))[...,None]; hol=(ss_(.9,1.05,q)*(1-ss_(1.32,1.62,q)))[...,None]; c=c*(1-hol*.96)+np.array([.90,.82,.70])*(1+.05*sp_+.05*arm)[...,None]*hol*.96; c=c*(1-in_[...,None])+col*in_[...,None]
        elif k==2: c=c*(1-in_[...,None]*.75)+np.array([.95,.91,.83])*(.90+.10*sw)[...,None]*in_[...,None]*.75
        else: c=c*(1-in_[...,None]*.7)+np.array([.30,.13,.07])*in_[...,None]*.7
    c=c+.45*(c-cv2.GaussianBlur(c.astype(np.float32),(0,0),2.2)); return np.clip(c,.01,1.1).astype(np.float32)**1.55
def saturn(n=2048):
    m=n//2; lat=90-(np.arange(m)+.5)/m*180; LA=np.repeat(lat[:,None],n,1); B=np.array([(-90,.44,.40,.32),(-70,.56,.49,.37),(-60,.64,.55,.40),(-52,.72,.62,.44),(-44,.64,.53,.36),(-38,.78,.67,.47),(-30,.70,.58,.40),(-24,.82,.71,.51),(-16,.74,.62,.43),(-10,.86,.75,.55),(0,.93,.83,.63),(8,.90,.79,.58),(13,.80,.67,.46),(18,.88,.76,.55),(25,.76,.63,.44),(32,.83,.71,.51),(39,.70,.58,.41),(46,.76,.65,.47),(54,.62,.54,.42),(62,.55,.52,.43),(72,.45,.47,.43),(78,.36,.41,.42),(90,.30,.36,.40)])
    w=noise(n,m,8,5,3,.6,5.)*.5; l=LA+w*.8; c=np.stack([np.interp(l,B[:,0],B[:,i]) for i in(1,2,3)],-1); r=np.random.default_rng(8); fine=cv2.GaussianBlur(r.standard_normal((m,1)).astype(np.float32),(1,9),2.2); fine=np.repeat(fine/fine.std(),n,1); c=c*(1+.030*fine+.022*noise(n,m,50,5,41,.7,6.))[...,None]; return np.clip(c,.01,1).astype(np.float32)**1.6*np.array([1.,.93,.80],np.float32)*.92
def rings(n=4096):
    """radius 1.1-2.35 planet radii: colour and thickness, with the Cassini and Encke gaps where they really are"""
    km=np.linspace(66300,141600,n); r=np.random.default_rng(12); f=np.zeros(n)
    for s,a in((1.2,.5),(3.5,.7),(11,.9),(34,.8),(95,.6)): g=cv2.GaussianBlur(r.standard_normal((n,1)),(1,0+2*int(s*4)+1),s)[:,0]; f+=a*g/g.std()
    f/=f.std(); S=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); T=np.zeros(n); reg=lambda a,b,e=250:S(a-e,a+e,km)*(1-S(b-e,b+e,km))
    T+=reg(74658,92000)*np.clip(.10+.09*(km-74658)/17342+.035*f,.02,.4); T+=reg(92000,117580,300)*np.clip(.86+.10*f*(.4+.6*(km<104500)),.45,.985); T+=reg(117580,122170,150)*np.clip(.10+.035*f,.03,.2); T+=reg(122170,136775,150)*np.clip(.62+.045*f,.4,.8); T*=1-.96*np.exp(-((km-133589)/165)**2)-.8*np.exp(-((km-136505)/60)**2); T+=.07*np.exp(-((km-140180)/220)**2)
    c=np.stack([np.interp(km,[66300,74658,91000,92500,99000,104500,116000,118000,122300,136700,141600],q) for q in([.30,.36,.42,.62,.74,.86,.80,.46,.70,.66,.6],[.27,.32,.37,.54,.65,.77,.72,.42,.64,.61,.56],[.24,.28,.31,.42,.51,.62,.60,.37,.55,.54,.5])],-1); c*=(1+.085*f)[:,None]; return np.dstack([np.clip(c,0,1.1)[None]**1.45*.74,np.clip(T,0,1)[None]])[0].astype(np.float32)
@njit(parallel=True,fastmath=True)
def trace(N,cam,B,k,cx,cy,sun,fl,tex,rot,ring,hasr,moons,SSn):
    """pinhole view of an oblate planet (axis z, equator radius 1) with rings and small moons; returns rgb, cover"""
    o=np.zeros((N,N,4),np.float32); m,n=tex.shape[0],tex.shape[1]; e2=1/(1-fl)**2; nr=ring.shape[0]; ri,ra=1.1,2.3495
    def hit(p0,p1,p2,d0,d1,d2):
        a=d0*d0+d1*d1+d2*d2*e2; b=p0*d0+p1*d1+p2*d2*e2; c=p0*p0+p1*p1+p2*p2*e2-1; q=b*b-a*c
        return (-b-math.sqrt(q))/a if q>0 else -1.
    def rop(x,y):
        q=(math.hypot(x,y)-ri)/(ra-ri)*(nr-1)
        if q<0 or q>=nr-1: return 0.
        i=int(q); return ring[i,3]*(1-q+i)+ring[i+1,3]*(q-i)
    for iy in prange(N):
        for ix in range(N):
            for s in range(SSn*SSn):
                X=(ix+(s%SSn+.5)/SSn-cx)/k; Y=(cy-iy-(s//SSn+.5)/SSn)/k; d0=B[0,0]*X+B[1,0]*Y+B[2,0]; d1=B[0,1]*X+B[1,1]*Y+B[2,1]; d2=B[0,2]*X+B[1,2]*Y+B[2,2]; l=1/math.sqrt(d0*d0+d1*d1+d2*d2); d0*=l;d1*=l;d2*=l; r0=r1=r2=0.; al=0.; t=hit(cam[0],cam[1],cam[2],d0,d1,d2); tm=1e9
                for j in range(moons.shape[0]):
                    q0,q1,q2=cam[0]-moons[j,0],cam[1]-moons[j,1],cam[2]-moons[j,2]; R=moons[j,3]; b=q0*d0+q1*d1+q2*d2; dd=b*b-(q0*q0+q1*q1+q2*q2-R*R)
                    if dd>0:
                        tt=-b-math.sqrt(dd)
                        if 0<tt<tm and (t<0 or tt<t): tm=tt; h0,h1,h2=(q0+tt*d0)/R,(q1+tt*d1)/R,(q2+tt*d2)/R; mu=max(h0*sun[0]+h1*sun[1]+h2*sun[2],0.); g=mu**.75*(1+.22*fbm(h0*3+j*5,h1*3,h2*3,5,0.,PERM,G3,.65)); r0,r1,r2,al=moons[j,4]*g,moons[j,5]*g,moons[j,6]*g,1.
                if tm>1e8 and t>0:
                    x,y,z=cam[0]+t*d0,cam[1]+t*d1,cam[2]+t*d2; nx,ny,nz=x,y,z*e2; l=1/math.sqrt(nx*nx+ny*ny+nz*nz); nx*=l;ny*=l;nz*=l; mu0=nx*sun[0]+ny*sun[1]+nz*sun[2]; mu=-(nx*d0+ny*d1+nz*d2); la=math.asin(min(max(z/(1-fl),-1.),1.)); lo=(math.atan2(y,x)+rot)/6.2831853%1.; u=lo*n-.5; v=(.5-la/3.14159265)*m-.5; v=min(max(v,0.),m-1.001); i=int(math.floor(u)); fu=u-i; j=int(v); fv=v-j; i0=i%n; i1=(i+1)%n
                    sh=1.
                    if hasr and mu0>0 and abs(sun[2])>1e-4:
                        q=-z/sun[2]
                        if q>0: sh=1-.93*rop(x+q*sun[0],y+q*sun[1])
                    for q in range(moons.shape[0]):
                        a0,a1,a2=moons[q,0]-x,moons[q,1]-y,moons[q,2]-z; b=a0*sun[0]+a1*sun[1]+a2*sun[2]
                        if b>0: dd=math.sqrt(max(a0*a0+a1*a1+a2*a2-b*b,0.)); w=min(max((dd/moons[q,3]-.80)/.34,0.),1.); sh*=.02+.98*w*w*(3-2*w)
                    ls=(max(mu0+.02,0.)/1.02)**.92*(max(mu,.0)**.42)*sh*1.12
                    for c in range(3):
                        q=(tex[j,i0,c]*(1-fu)+tex[j,i1,c]*fu)*(1-fv)+(tex[j+1,i0,c]*(1-fu)+tex[j+1,i1,c]*fu)*fv; q=q*ls
                        if c==0: r0=q
                        elif c==1: r1=q
                        else: r2=q
                    al=1.
                if hasr and abs(d2)>1e-6:
                    q=-cam[2]/d2
                    if q>0 and (t<0 or q<t):
                        x,y=cam[0]+q*d0,cam[1]+q*d1; p=(math.hypot(x,y)-ri)/(ra-ri)*(nr-1)
                        if 0<=p<nr-1:
                            i=int(p); f=p-i; op=ring[i,3]*(1-f)+ring[i+1,3]*f; sl=1/max(abs(d2),.08); op=1-(1-min(op,.995))**min(sl*.6+.4,3.); sh=1.; w=hit(x+sun[0]*1e-3,y+sun[1]*1e-3,sun[2]*1e-3,sun[0],sun[1],sun[2]); b=x*sun[0]+y*sun[1]
                            if b<0:
                                a0,a1,a2=x-b*sun[0],y-b*sun[1],-b*sun[2]; dd=math.sqrt(a0*a0+a1*a1+a2*a2*e2); w=min(max((dd-.985)/.03,0.),1.); sh=.012+.988*w
                            g=sh*(1.02+.05*n3(x*160,y*160,1.,PERM,G3)); r0=r0*(1-op)+op*g*(ring[i,0]*(1-f)+ring[i+1,0]*f); r1=r1*(1-op)+op*g*(ring[i,1]*(1-f)+ring[i+1,1]*f); r2=r2*(1-op)+op*g*(ring[i,2]*(1-f)+ring[i+1,2]*f); al=al+(1-al)*op
                w=1./(SSn*SSn); o[iy,ix,0]+=r0*w; o[iy,ix,1]+=r1*w; o[iy,ix,2]+=r2*w; o[iy,ix,3]+=al*w
    return o
def look(cam,tgt,roll=0.):
    f=np.array(tgt,float)-np.array(cam,float); f/=np.linalg.norm(f); r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,f); c,s=math.cos(roll),math.sin(roll); return np.stack([r*c+u*s,u*c-r*s,f])
T={}
def load():
    for n,f in(('jup',jupiter),('sat',saturn),('ring',rings)):
        p=f'cu/{n}.npy'
        if not os.path.exists(p): np.save(p,f().astype(np.float32))
        T[n]=np.load(p)
E3=np.zeros((0,7))
def jup(f,N=900,SSn=2):
    a=math.radians(-96+f*.085); D=6.4-.0045*f; cam=np.array([D*math.cos(a),D*math.sin(a),-.62]); sun=np.array([math.cos(a+.30),math.sin(a+.30),.05]); sun/=np.linalg.norm(sun); b=a-.30+f*.0020; io=np.array([[2.55*math.cos(b+.13),2.55*math.sin(b+.13),-.20,.036,.95,.72,.27],[3.3*math.cos(a-.02+f*.0010),3.3*math.sin(a-.02+f*.0010),.36,.030,.70,.66,.60]])
    return trace(N,cam,look(cam,(0,0,.02),.10),N*2.02,N/2,N/2,sun,.0649,T['jup'],5.62-f*.0052,T['ring'],False,io,SSn)
def sat(f,N=900,SSn=2):
    u=f/130; a=math.radians(-62+15*u); el=math.radians(9.5+6.5*u); D=7.0-1.35*u; cam=np.array([D*math.cos(a)*math.cos(el),D*math.sin(a)*math.cos(el),D*math.sin(el)]); s=a-.80; se=math.radians(25); sun=np.array([math.cos(s)*math.cos(se),math.sin(s)*math.cos(se),math.sin(se)]); mo=np.array([[3.4*math.cos(a+.40),3.4*math.sin(a+.40),.0,.018,.75,.73,.70]])
    return trace(N,cam,look(cam,(0,0,.0),.24),N*1.33,N/2,N/2,sun,.0980,T['sat'],f*.004,T['ring'],True,mo,SSn)
if __name__=='__main__':
    from show import film; from PIL import Image; import time; t=time.time(); load(); print('maps',round(time.time()-t,1)); Image.fromarray((np.clip(cv2.resize(T['jup'],(1800,900),interpolation=cv2.INTER_AREA),0,1)**(1/2.2)*255).astype(np.uint8)).save('out/d2.png'); o=[]
    jup(0,40); sat(0,40); EX=dict(jup=1.02,sat=1.35); from star import star; star('sirius',0,40)
    for n in('betelgeuse','sirius'): a=star(n,30,900); h=np.clip(a-1,0,6); a=a+.09*cv2.GaussianBlur(h,(0,0),6)+.07*cv2.GaussianBlur(h,(0,0),26)+.035*cv2.GaussianBlur(h,(0,0),80); o.append(film(a,.85))
    for g in(jup,sat): t=time.time(); a=g(60); print('sec',round(time.time()-t,2)); o.append(film(a[...,:3]*np.where(a[...,:3]>0,1,1),EX[g.__name__]))
    Image.fromarray((np.vstack([np.hstack(o[:2]),np.hstack(o[2:])])*255).astype(np.uint8)).save('out/d.png')
