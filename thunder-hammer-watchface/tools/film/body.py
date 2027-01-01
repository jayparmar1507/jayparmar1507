"""the hero's body: shape, bones and poses. Blender's axes: x to his left, -y to the front, z up, in metres."""
import numpy as np, mhp
SHAPE={'macrodetails/caucasian-male-young':1,'macrodetails/universal-male-young-maxmuscle-averageweight':.62,'macrodetails/universal-male-young-maxmuscle-maxweight':.38,'macrodetails/height/male-young-maxmuscle-averageweight-maxheight':.55,'macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions':.8,
 'torso/torso-vshape-incr':.5,'torso/torso-muscle-pectoral-incr':.5,'torso/torso-scale-horiz-incr':.35,'neck/neck-scale-horiz-incr':.5,'neck/neck-scale-depth-incr':.3,'head/head-square':.45,'chin/chin-width-incr':.5,'chin/chin-prominent-incr':.3,'chin/chin-bones-incr':.5,'eyebrows/eyebrows-trans-down':.5,'eyebrows/eyebrows-angle-down':.35,'eyebrows/eyebrows-trans-forward':.5,
 'cheek/l-cheek-bones-incr':.5,'cheek/r-cheek-bones-incr':.5,'cheek/l-cheek-inner-decr':.4,'cheek/r-cheek-inner-decr':.4,'mouth/mouth-angles-down':.3,**{f'expression/units/caucasian/{k}':v for k,v in (('eyebrows-left-down',.75),('eyebrows-right-down',.75),('eye-left-slit',.22),('eye-right-slit',.22),('nose-compression',.45),('mouth-compression',.3))},**{f'armslegs/{s}-{w}-muscle-incr':1. for s in 'lr' for w in ('upperarm','lowerarm','upperarm-shoulder')}}
def rot(axis,deg):
    a=np.asarray(axis,float); a=a/np.linalg.norm(a); t=np.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def turn(a,b):
    """the shortest rotation that brings a to b"""
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b
    if c<-.9999: return rot(np.cross(a,[1,0,0]) if abs(a[0])<.9 else np.cross(a,[0,1,0]),180)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
class Body:
    def __init__(s,shape):
        m,a=mhp.load('base.pack'); tm,t=mhp.load('targets.pack'); p=a['positions'].reshape(-1,3).astype(float).copy(); s.names=list(tm['targets'])
        for k,w in shape.items():
            o,n,q=tm['targets'][k]; i=np.cumsum(t['idx'][o:o+n].astype(np.int64)); d=np.stack([np.cumsum((t[c+'lo'][o:o+n].astype(np.int32)|t[c+'hi'][o:o+n].astype(np.int32)<<8).astype(np.uint16).astype(np.int16).astype(np.int64)) for c in 'xyz'],1)*q; np.add.at(p,i,d*w)
        p=np.stack([p[:,0],-p[:,2],p[:,1]],1)/10; s.ground=p[:13380,2].min(); p[:,2]-=s.ground; s.rest=p
        s.faces=a['faceVerts'].reshape(-1,4); s.fuv=a['faceUVs'].reshape(-1,4); s.uv=a['uvs'].reshape(-1,2); s.region=a['regions']
        s.bones=[b['name'] for b in m['bones']]; J={k:p[v].mean(0) for k,v in m['joints'].items()}; s.head=np.array([J[b['head']] for b in m['bones']]); s.tail=np.array([J[b['tail']] for b in m['bones']]); s.par=[s.bones.index(b['parent']) if b.get('parent') in s.bones else -1 for b in m['bones']]; s.id={n:i for i,n in enumerate(s.bones)}
        n=len(p); s.W=np.zeros((n,len(s.bones)),np.float32); w=a['wOff']; r=np.repeat(np.arange(n),np.diff(w)); s.W[r,a['wBone']]=a['wVal']; s.W/=np.maximum(s.W.sum(1,keepdims=True),1e-6)
        s.order=[]; done=set()
        while len(s.order)<len(s.bones):
            for i,q in enumerate(s.par):
                if i not in done and (q<0 or q in done): s.order.append(i); done.add(i)
    def pose(s,moves,at=(0,0,0)):
        """moves: bone -> ('aim',direction[,roll]) or ('rot',axis,degrees) or a 3x3 matrix, all in the axes of the world"""
        n=len(s.bones); R=np.zeros((n,3,3)); T=np.zeros((n,3))
        for i in s.order:
            q=s.par[i]; P=R[q] if q>=0 else np.eye(3); h=(P@s.head[i]+T[q]) if q>=0 else s.head[i]+np.asarray(at,float); Q=np.eye(3); mv=moves.get(s.bones[i])
            if mv is not None:
                for v in (mv if isinstance(mv,list) else [mv]):
                    if isinstance(v,np.ndarray): Q=v@Q
                    elif v[0]=='aim':
                        d=np.asarray(v[1],float); cur=Q@P@(s.tail[i]-s.head[i]); Q=turn(cur,d)@Q
                        if len(v)>2: Q=rot(d,v[2])@Q
                    elif v[0]=='rot': Q=rot(v[1],v[2])@Q
                    elif v[0]=='loc': L=Q@P; Q=L@rot(v[1],v[2])@L.T@Q      # about the bone's own axes at rest
            R[i]=Q@P; T[i]=h-R[i]@s.head[i]
        s.R,s.T=R,T; return R,T
    def skin(s,p=None,W=None):
        p=s.rest if p is None else p; W=s.W if W is None else W; M=np.einsum('vb,bij->vij',W,s.R); return np.einsum('vij,vj->vi',M,p)+W@s.T
