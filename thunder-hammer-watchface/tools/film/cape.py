"""the red cape: real cloth (threads that do not stretch), blown by the wind, resting on shoulders, back and sand"""
import numpy as np, numba as nb, act, pose, sys, os; from pose import B,I,U; from noise import soft,_v; from scipy.interpolate import CubicSpline
G= __import__('os').environ['FILM']+'/'; NU,NV=180,126; YN,YM=300,46; FPS=30; T0,T1=5.2,13.9
# where it lies on the shoulders, at rest: an inner line round the neck and an outer one over the shoulders
S_=B.head[I['upperarm01.L']]; zN=B.head[I['neck01']][2]
def line(pts): p=np.array(pts,float); p=np.concatenate([p*[-1,1,1],p[::-1][1:] if abs(p[-1][0])<1e-6 else p[::-1]]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; return CubicSpline(d/d[-1]*2-1,p)
INN=line([(.140,-.172,zN-.078),(.122,-.118,zN-.030),(.106,-.060,zN+.002),(.094,.002,zN+.020),(.064,.066,zN+.022),(0,.094,zN+.014)]); OUT=line([(.158,-.186,zN-.088),(.236,-.168,zN-.050),(.284,-.076,zN+.036),(.288,.030,zN+.036),(.215,.138,zN-.030),(0,.168,zN-.110)])
A0=.56      # from here backwards the cloth hangs free
def yoke():
    a,b=np.meshgrid(np.linspace(-1,1,YN),np.linspace(0,1,YM),indexing='ij'); p,q=INN(a),OUT(a); m=p*(1-b[...,None])+q*b[...,None]; n=np.stack([a*0+.35*np.sign(a)*np.abs(a),-.15*a*a+.55*(1-np.abs(a)),1+0*a],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); wid=np.linalg.norm(q-p,axis=-1); arch=.15*np.sin(np.pi*np.clip(b*1.02,0,1))**.75*wid*(1-.45*np.abs(a)**2)+.008
    # folds that run from the clasp along the shoulder, and pleats towards the free edge
    f=.0075*np.sin(b*19+2.2*np.sin(a*3)+1.1*a)*np.sin(np.pi*b)**.5*(1-.5*np.abs(a)**4)+.0048*np.sin(b*47+3*a); pl=(.0110*np.sin(a*62+1.3*np.sin(a*9))*soft(.66,.50,np.abs(a))+.0035*np.sin(a*23+2)*soft(1.,.8,np.abs(a)))*soft(.45,1,b); fin=soft(1.0,.93,np.abs(a)); return m+n*((arch+f)*fin+pl)[...,None]
YO=yoke(); from wear import weights,warm; YW=weights(YO.reshape(-1,3),40,warm<.6); K0=int(round((1-A0)/2*(YN-1))); K1=YN-1-K0
def skin(V,W): i,w=W if isinstance(W,tuple) else None; M=np.concatenate([B.R.reshape(-1,9),B.T],1); A=np.einsum('vk,vkm->vm',w,M[i]); return np.einsum('vij,vj->vi',A[:,:9].reshape(-1,3,3),V)+A[:,9:]
def yoke_now():
    W=YW if isinstance(YW,tuple) else FEW; return skin(YO.reshape(-1,3),W).reshape(YN,YM,3)
import wear; FEW=wear.few(YW) if not isinstance(YW,tuple) else YW
def caps():
    j=lambda n,e='head':B.R[I[n]]@getattr(B,e)[I[n]]+B.T[I[n]]; o=[[*j('spine04'),*j('spine02'),.205],[*j('spine02'),*(j('neck01')-np.array([0,0,.13])),.215],[*(j('spine05')-np.array([0,0,.10])),*j('spine04'),.215]]
    for s in 'LR': o+=[[*(j('upperarm01.'+s)+np.array([0,0,-.02])),*(j('upperarm01.'+s)*.55+j('upperarm02.'+s)*.45),.150],[*j('upperarm02.'+s),*j('lowerarm01.'+s),.085],[*j('lowerarm01.'+s),*j('wrist.'+s),.075],[*j('upperleg01.'+s),*j('lowerleg01.'+s),.145],[*j('lowerleg01.'+s),*j('foot.'+s),.105]]
    return np.array(o)
@nb.njit(cache=True)
def air1(x,v,f,i,wx,wy,ws,t,lift):
    nu,nv=x.shape[:2]; i0,i1=max(i-1,0),min(i+1,nu-1)
    for j in range(1,nv):
        j1=min(j+1,nv-1); a0,a1,a2=x[i1,j,0]-x[i0,j,0],x[i1,j,1]-x[i0,j,1],x[i1,j,2]-x[i0,j,2]; b0,b1,b2=x[i,j1,0]-x[i,j-1,0],x[i,j1,1]-x[i,j-1,1],x[i,j1,2]-x[i,j-1,2]; n0,n1,n2=a1*b2-a2*b1,a2*b0-a0*b2,a0*b1-a1*b0; m=np.sqrt(n0*n0+n1*n1+n2*n2)+1e-9; n0/=m; n1/=m; n2/=m
        q0,q1,q2=x[i,j,0]*1.9-wx*ws*t*.75,x[i,j,1]*1.9-wy*ws*t*.75,x[i,j,2]*1.9; g=ws*(1+.55*_v(q0,q1,q2,7)+.30*_v(q0*2.3,q1*2.3,q2*2.3+t,8)); sd=ws*.45*_v(q0*1.3+9,q1*1.3,q2*1.3,9)
        r0=wx*g-wy*sd-v[i,j,0]; r1=wy*g+wx*sd-v[i,j,1]; r2=ws*(lift+.35*_v(q0+5,q1,q2,10))-v[i,j,2]; m=np.sqrt(r0*r0+r1*r1+r2*r2); d=(r0*n0+r1*n1+r2*n2)*m*1.75; e=m*.030; f[i,j,0]=n0*d+r0*e; f[i,j,1]=n1*d+r1*e; f[i,j,2]=n2*d+r2*e-9.81
@nb.njit(parallel=True,cache=True)
def air(x,v,wd,ws,t,dt,lift):
    f=np.zeros_like(x); wx,wy=wd[0],wd[1]
    for i in nb.prange(x.shape[0]): air1(x,v,f,i,wx,wy,ws,t,lift)
    return f
@nb.njit(cache=True)
def pull(x,pr,im,ru,rv,it):
    nu,nv=x.shape[:2]
    def c(i,j,k,l,L,s):
        a=im[i,j]; b=im[k,l]; w=a+b
        if w==0: return
        d0=x[i,j,0]-x[k,l,0]; d1=x[i,j,1]-x[k,l,1]; d2=x[i,j,2]-x[k,l,2]; m=np.sqrt(d0*d0+d1*d1+d2*d2)+1e-12; g=s*(m-L)/m/w
        if s<.3 and m>L: return
        x[i,j,0]-=a*g*d0; x[i,j,1]-=a*g*d1; x[i,j,2]-=a*g*d2; x[k,l,0]+=b*g*d0; x[k,l,1]+=b*g*d1; x[k,l,2]+=b*g*d2
    for _ in range(it):
        for j in range(nv):
            for i in range(nu):
                if j>0: c(i,j-1,i,j,rv,1.)
                if i>0: c(i-1,j,i,j,ru[j],.9)
                if i>0 and j>0: D=np.sqrt(ru[j]**2+rv**2); c(i-1,j-1,i,j,D,.35); c(i,j-1,i-1,j,D,.35)
                if j>2: c(i,j-3,i,j,rv*2.8,.06)
                if i>2: c(i-3,j,i,j,ru[j]*2.7,.06)
        for i in range(nu):
            for j in range(1,nv):
                d0=x[i,j,0]-x[i,0,0]; d1=x[i,j,1]-x[i,0,1]; d2=x[i,j,2]-x[i,0,2]; m=np.sqrt(d0*d0+d1*d1+d2*d2); M=rv*j*1.01
                if m>M: g=M/m; x[i,j,0]=x[i,0,0]+d0*g; x[i,j,1]=x[i,0,1]+d1*g; x[i,j,2]=x[i,0,2]+d2*g
@nb.njit(cache=True)
def hit1(x,pr,cap,gz,i):
    for j in range(1,x.shape[1]):
        p0,p1,p2=x[i,j,0],x[i,j,1],x[i,j,2]; o0,o1,o2=p0,p1,p2
        for k in range(len(cap)):
            if (k==3 or k==8) and j<14: continue
            A0,A1,A2=cap[k,0],cap[k,1],cap[k,2]; B0,B1,B2=cap[k,3]-A0,cap[k,4]-A1,cap[k,5]-A2; R=cap[k,6]; h=((p0-A0)*B0+(p1-A1)*B1+(p2-A2)*B2)/(B0*B0+B1*B1+B2*B2+1e-9); h=min(max(h,0.),1.); c0,c1,c2=A0+B0*h,A1+B1*h,A2+B2*h; v0,v1,v2=p0-c0,p1-c1,p2-c2; l=np.sqrt(v0*v0+v1*v1+v2*v2)
            if l<R: g=R/max(l,1e-6); p0,p1,p2=c0+v0*g,c1+v1*g,c2+v2*g
        if p2<gz: p2=gz
        if p0!=o0 or p2!=o2 or p1!=o1: pr[i,j,0]+=(p0-pr[i,j,0])*.35; pr[i,j,1]+=(p1-pr[i,j,1])*.35; pr[i,j,2]+=(p2-pr[i,j,2])*.35; x[i,j,0]=p0; x[i,j,1]=p1; x[i,j,2]=p2
@nb.njit(parallel=True,cache=True)
def hit(x,pr,cap,gz):
    for i in nb.prange(x.shape[0]): hit1(x,pr,cap,gz,i)
def run(t0=T0,t1=T1,sub=26,verbose=1):
    """every frame of the cloth, kept in a file"""
    import time; tm=time.time(); L=1.80; rv=L/(NV-1); wtop,wbot=1.05,3.3; v=np.linspace(0,1,NV); ru=(wtop+(wbot-wtop)*v**.85)/(NU-1); im=np.ones((NU,NV)); im[:,0]=0; n=int(round((t1-t0)*FPS))+1; outY=np.empty((n,YN,YM,3),np.float32); outX=np.empty((n,NU,NV,3),np.float32); idx=np.linspace(K0,K1,NU)
    def top(Y): a=idx.astype(int); f=(idx-a)[:,None]; e=Y[:,-1]; return e[a]*(1-f)+e[np.minimum(a+1,YN-1)]*f
    act.at(t0); Y=yoke_now(); E=top(Y); C=caps(); c=E.mean(0); dr=E-c; dr[:,2]=0; x=E[:,None]+dr[:,None]*v[None,:,None]*.9+np.array([.10,.55,-.80])*(v*L*.9)[None,:,None]; x=x.copy(); p=x.copy(); h=1/FPS/sub
    for k in range(-25,n):
        t=t0+max(k,0)/FPS; act.at(t); Y1=yoke_now(); E1=top(Y1); C1=caps(); ws=act.wind(t); wd=U(np.array([.93,.36+.12*np.sin(t*.8),.0]))
        for s in range(sub):
            f=(s+1)/sub; vel=(x-p)/h; a=air(x,vel,wd,ws,t+(k<0)*k/FPS+s*h,h,.10); p[:]=x; x=x+vel*h*.9985+a*h*h; x[:,0]=E*(1-f)+E1*f; pull(x,p,im,ru,rv,2); hit(x,p,C*(1-f)+C1*f,.012)
        E,C=E1,C1
        if k>=0: outY[k]=Y1; outX[k]=x
    np.savez(G+'cache_cape.npz',Y=outY,X=outX,t0=t0); print('cape',n,'frames',round(time.time()-tm,1),'s; stretch',np.percentile(np.linalg.norm(np.diff(x,axis=1),axis=2)/rv,[50,99,100]).round(2),flush=True)
class Cape:
    def __init__(s,bl,bpy):
        from wear import quad; s.bl=bl; z=np.load(G+'cache_cape.npz'); s.Y,s.X,s.t0=z['Y'],z['X'],float(z['t0']); m,t=bl.material('cape'); uv=t.add('UVMap').outputs[0]; co=t.add('TexCoord').outputs[3]
        w1=t.add('TexWave',{'bands_direction':'X'},Vector=uv,Scale=130.); w2=t.add('TexWave',{'bands_direction':'Y'},Vector=uv,Scale=130.); n=t.add('TexNoise',Vector=uv,Scale=7.,Detail=7.,Roughness=.62); fz=t.add('TexNoise',Vector=uv,Scale=240.,Detail=2.); h_=t.math('ADD',t.math('MULTIPLY',w1.outputs[1],w2.outputs[1]),fz.outputs[0]); c=t.mix(t.range(n.outputs[0],.35,.72),(.175,.0065,.0085),(.36,.022,.020)); sx=t.add('SeparateXYZ'); t.set(sx,0,uv); hem=t.range(sx.outputs[1],1.66,1.80); c=t.mix(t.math('MULTIPLY',hem,t.range(n.outputs[0],.35,.6)),c,(.16,.095,.060)); bu=t.add('Bump',Strength=.35,Distance=.0010,Height=h_)
        p=t.add('BsdfPrincipled',Base_Color=c,Roughness=.78,Sheen_Weight=.35,Sheen_Roughness=.4,Normal=bu.outputs[0],Specular_IOR_Level=.25); t.set(p,'Sheen Tint',(1,.35,.30)); tr=t.add('BsdfTranslucent',Color=t.mix(.5,c,(.85,.05,.04)),Normal=bu.outputs[0]); q=t.add('MixShader'); t.set(q,0,.26); t.set(q,1,p); t.set(q,2,tr); t.out(q)
        def uvs(nu,nv,wu,wv): a,b=np.meshgrid(np.linspace(0,wu,nu),np.linspace(0,wv,nv),indexing='ij'); F=quad(nu,nv); return F,np.stack([a,b],-1).reshape(-1,2)[F]
        F,u=uvs(YN,YM,1.6,.2); s.a=bl.mesh('yoke',s.Y[0].reshape(-1,3),F,u,m); F,u=uvs(NU,NV,2.6,1.80); s.b=bl.mesh('cape',s.X[0].reshape(-1,3),F,u,m)
        for o in (s.a,s.b): q=o.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=2 if o is s.b else 1
    def put(s,t):
        k=np.clip((t-s.t0)*FPS,0,len(s.X)-1.001); i=int(k); f=k-i; s.bl.move(s.a,(s.Y[i]*(1-f)+s.Y[i+1]*f).reshape(-1,3)); s.bl.move(s.b,(s.X[i]*(1-f)+s.X[i+1]*f).reshape(-1,3))
if __name__=='__main__': a=[float(x) for x in sys.argv[1:]]; run(*a) if a else run()
