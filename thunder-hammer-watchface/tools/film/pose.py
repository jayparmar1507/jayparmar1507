"""how he stands, how the hand closes, and where the hammer is in it"""
import numpy as np, body; from body import rot,turn
B=body.Body(body.SHAPE); I=B.id
def thicker():
    """arms and neck of somebody who swings a hammer all day"""
    v=B.rest
    for sd in 'LR':
        for a,b,g in (('upperarm01.','lowerarm01.',.24),('lowerarm01.','wrist.',.17)):
            p,q=B.head[I[a+sd]],B.head[I[b+sd]]; L=np.linalg.norm(q-p); d=(q-p)/L; r=v-p; u=r@d/L; w=B.W[:,[i for n,i in I.items() if n.startswith((a[:-3],)) and n.endswith(sd)]].sum(1); k=g*w*np.clip(np.sin(np.pi*np.clip(u*.92+.06,0,1)),0,1)**.7; c=p+np.outer(u*L,d); v+=(v-c)*k[:,None]
    w=B.W[:,[i for n,i in I.items() if n.startswith('neck')]].sum(1); c=B.head[I['neck02']]; v[:,0]+=v[:,0]*w*.13; v[:,1]+=(v[:,1]-c[1])*w*.08
def carve():
    """muscles stand out more: what rises above a smoothed body rises further"""
    import scipy.sparse as sp; n=13380; F=B.faces[:13378]; a=F.ravel(); b=np.roll(F,-1,1).ravel(); k=a!=b; A=sp.csr_matrix((np.ones(k.sum()),(a[k],b[k])),(n,n)); A=((A+A.T)>0).astype(float); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A; v=B.rest[:n]
    w=B.W[:n][:,[i for m,i in I.items() if m.startswith(('upperarm','lowerarm'))]].sum(1); face=((v[:,2]>1.93)&(v[:,1]<-.10)).astype(float); near_eye=np.minimum(np.linalg.norm(v-B.head[I['eye.L']],axis=1),np.linalg.norm(v-B.head[I['eye.R']],axis=1))<.034; s=v.copy(); q=None
    for i in range(7):
        s=.5*s+.5*(A@s)
        if i==3: q=s.copy()
    B.rest[:n]=v+(v-s)*(w*1.75)[:,None]+(v-q)*(face*~near_eye*.28)[:,None]
thicker(); carve()
U=lambda v:np.asarray(v,float)/np.linalg.norm(v)
def frame(side,R=None,T=None):
    """wrist, direction of the hand, out of the palm, towards the thumb; at rest or posed"""
    p=lambda n:(R[I[n]]@B.head[I[n]]+T[I[n]]) if R is not None else B.head[I[n]]
    w=p('wrist.'+side); a=p('finger2-1.'+side); c=p('finger5-1.'+side); m=p('finger3-1.'+side); d=U(m-w); th=U((a-c)-(a-c)@d*d); n=np.cross(d,th)*(1 if side=='L' else -1); return w,d,n,th
# which side is the palm: the fingers bend a little towards it at rest
for sd in 'LR':
    w,d,n,th=frame(sd); tip=B.tail[I['finger3-3.'+sd]]; assert True
PALM={sd:(1 if (B.tail[I['finger3-3.'+sd]]-frame(sd)[0])@frame(sd)[2]>0 else -1) for sd in 'LR'}
def fingers(side,close,mv,spread=0):
    """close 0: open hand, 1: round the handle, 1.25: a fist"""
    w,d,n,th=frame(side); n=n*PALM[side]; ax=np.cross(d,n)
    for f in (2,3,4,5):
        for j,(o,c) in enumerate(((-4,62),(8,82),(6,48))): e=B.tail[I[f'finger{f}-{j+1}.{side}']]-B.head[I[f'finger{f}-{j+1}.{side}']]; a=np.cross(U(e),n); mv[f'finger{f}-{j+1}.{side}']=[('loc',a,o+(c-o)*close+(3 if f==5 else 0)*close)]+([('loc',n,spread*(f-3.3)*(1 if side=='R' else -1)*6)] if j==0 and spread else [])
    k=float(np.clip(close,0,1)); z=THUMB[side]
    for j in range(3): r=z[j]*k; a_=np.linalg.norm(r); mv[f'finger1-{j+1}.{side}']=[('loc',r/a_ if a_>1e-6 else d,np.degrees(a_))]
def thumb_fit(side):
    """turns of the three thumb bones, so that it lies round the handle above the first finger"""
    from scipy.optimize import minimize; w,d,n,th=frame(side); n=n*PALM[side]; z=U(th+.16*d); c=w+d*.104+n*.036; b=[I[f'finger1-{j+1}.{side}'] for j in range(3)]; H=[B.head[i] for i in b]; T=[B.tail[i] for i in b]; r0=.0225+.0125; R=lambda v:rot(v,np.degrees(np.linalg.norm(v))) if np.linalg.norm(v)>1e-7 else np.eye(3); ax=np.cross(U(T[1]-H[1]),n)
    def chain(x):
        r=[x[:3],U(ax)*x[3],U(ax)*x[4]]; A=np.eye(3); p=H[0]; o=[]
        for j in range(3): A=A@R(r[j]); q=p+A@(T[j]-H[j]); o.append((p,q)); p=q
        return r,o
    def cost(x):
        _,o=chain(x); e=0
        for (p,q),wt in zip(o,(.15,1.,1.6)):
            for f in (.5,1.): m=p+(q-p)*f-c; m=m-m@z*z; e+=wt*((np.linalg.norm(m)-r0)/.01)**2
        t=o[2][1]-c; h=t@z; g=U(t-h*z); e+=3*((h-.052)/.012)**2+9*(1-g@U(n*.93+d*.36)); j=o[0][1]-c; return e+.9*(x[:3]@x[:3])+.5*(x[3]**2+x[4]**2)+4*np.maximum(-x[3:],0).sum()+6*np.maximum(x[3:]-1.0,0).sum()
    best=min((minimize(cost,x0,method='Nelder-Mead',options=dict(maxiter=5000,maxfev=5000,xatol=1e-4,fatol=1e-5)) for x0 in (np.array([0,0,0,.3,.3]),np.array([.4,0,0,.5,.5]),np.array([0,.4,0,.5,.5]),np.array([0,0,.4,.5,.5]),np.array([-.4,0,0,.5,.5]),np.array([0,-.4,0,.4,.4]),np.array([0,0,-.4,.4,.4]))),key=lambda r:r.fun); return chain(best.x)[0],best.fun
THUMB={}
for sd in 'LR': THUMB[sd],_e=thumb_fit(sd)
if __name__=='__main__': print('thumb',_e,[np.degrees(np.linalg.norm(t)).round() for t in THUMB['R']])
def arm(side,up,low,hand,thumb,mv,sh=0.):
    """upper arm, forearm and hand point along up, low, hand; the thumb side along thumb"""
    mv['upperarm01.'+side]=('aim',up); mv['lowerarm01.'+side]=('aim',low); mv['_hand.'+side]=(hand,thumb); mv['_sh.'+side]=sh
def solve(mv,at=(0,0,0),face=0.):
    """turns the wanted directions of the hands into turns of the bones, half of the twist in the forearm"""
    m={k:v for k,v in mv.items() if k[0]!='_'}
    for sd in 'LR':
        if '_sh.'+sd in mv and mv['_sh.'+sd]: m['clavicle.'+sd]=('rot',(0,1,0),mv['_sh.'+sd]*(-1 if sd=='L' else 1))
    B.pose(m,at)
    for sd in 'LR':
        if '_hand.'+sd not in mv: continue
        hd,tb=map(U,mv['_hand.'+sd]); tb=U(tb-tb@hd*hd)
        for part in (.33,.5,1.):
            w,d,n,th=frame(sd,B.R,B.T); low=U(B.R[I['lowerarm02.'+sd]]@(B.tail[I['lowerarm02.'+sd]]-B.head[I['lowerarm02.'+sd]])); Q=turn(d,hd); t2=Q@th; t2=U(t2-t2@hd*hd); an=np.degrees(np.arctan2(np.cross(t2,tb)@hd,t2@tb))
            if part<1: b={.33:'lowerarm01.',.5:'lowerarm02.'}[part]+sd; old=m.get(b); m[b]=([old] if old is not None and not isinstance(old,list) else (old or []))+[('rot',low,an*part*np.clip(low@hd,0,1))]
            else: m['wrist.'+sd]=[Q,('rot',hd,an)]
            B.pose(m,at)
    return m
def inhand(side='R',flip=False,slide=0.):
    """rotation and place of the hammer (columns: its x, y, z) in the closed hand"""
    w,d,n,th=frame(side,B.R,B.T); n=n*PALM[side]; z=U(th+.16*d); y=U(n-n@z*z)*(-1 if flip else 1); x=np.cross(y,z); c=w+d*.104+n*.036; return np.stack([x,y,z],1),c-z*slide
def mix(a,b,t):
    """from one list of moves to another: directions are turned evenly"""
    o={}
    for k in set(a)|set(b):
        u,v=a.get(k),b.get(k)
        if k.startswith('_sh'): o[k]=(u or 0)*(1-t)+(v or 0)*t
        elif k.startswith('_hand'): o[k]=tuple(U(U(p)*(1-t)+U(q)*t) for p,q in zip(u,v))
        elif isinstance(u,tuple) and u[0]=='aim': o[k]=('aim',U(U(u[1])*(1-t)+U(v[1])*t))
        elif isinstance(u,tuple) or isinstance(v,tuple): u=u or (v[0],v[1],0); v=v or (u[0],u[1],0); o[k]=('rot',U(np.array(u[1],float)*(1-t)+np.array(v[1],float)*t+1e-9),u[2]*(1-t)+v[2]*t)
        else: o[k]=u if t<.5 else v
    return o
def base():
    return {'upperleg01.L':('aim',(.22,-.16,-1)),'lowerleg01.L':('aim',(.16,.10,-1)),'foot.L':('aim',(.35,-1,-.38)),'upperleg01.R':('aim',(-.27,.07,-1)),'lowerleg01.R':('aim',(-.20,.16,-1)),'foot.R':('aim',(-.45,-1,-.38)),'spine03':('rot',(1,0,0),-5)}
def wait(): m=base(); arm('R',(-.86,-.42,.02),(-.62,-.72,.30),(-.55,-.62,.55),(.30,.25,.95),m,4); arm('L',(.50,.20,-1),(.30,-.25,-1),(.18,-.30,-1),(-.25,-1,.25),m); m['head']=('rot',(0,0,1),-16); m['neck02']=('rot',(0,0,1),-8); m['spine02']=('rot',(0,0,1),-8); return m
def caught(): m=base(); arm('R',(-.92,.12,-.10),(-.55,-.42,.72),(-.50,-.50,.60),(.15,.35,.95),m,4); arm('L',(.58,.24,-1),(.34,-.20,-1),(.22,-.25,-1),(-.25,-1,.25),m); m['head']=('rot',(0,0,1),-10); m['neck02']=('rot',(0,0,1),-5); m['spine02']=('rot',(0,0,1),-14); return m
def raised(): m=base(); arm('R',(-.52,-.10,.90),(-.20,-.20,1),(-.35,-.62,.70),(-.05,.60,.80),m,20); arm('L',(.66,.26,-.9),(.42,-.25,-.9),(.30,-.30,-.9),(-.25,-1,.25),m,-3); m['neck02']=('rot',(1,0,0),3); m['spine02']=('rot',(1,0,0),-5); return m
