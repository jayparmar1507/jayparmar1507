"""fine skin: the body's coarse net divided until every point is a millimetre or two apart, with veins, wrinkles and muscle edges as real shape"""
import numpy as np, scipy.sparse as sp, pose; from pose import B,I,U; from noise import fbm,soft; from scipy.spatial import cKDTree
def divide(F,n,UV):
    """one Catmull-Clark step: matrix from old to new points, new quads, new corner coordinates"""
    m=len(F); a=F; b=np.roll(F,-1,1); E=np.sort(np.stack([a,b],-1).reshape(-1,2),1); k=E[:,0].astype(np.int64)*n+E[:,1]; u,inv,cnt=np.unique(k,return_inverse=True,return_counts=True); ne=len(u); e0,e1=u//n,u%n; ef=inv.reshape(m,4); r=np.arange(m)
    FP=sp.csr_matrix((np.full(4*m,.25),(np.repeat(r,4),F.ravel())),(m,n)); EM=sp.csr_matrix((np.full(2*ne,.5),(np.r_[np.arange(ne),np.arange(ne)],np.r_[e0,e1])),(ne,n)); EF=sp.csr_matrix((np.ones(4*m),(ef.ravel(),np.repeat(r,4))),(ne,m)); inner=(cnt==2); D=sp.diags
    EP=D(np.where(inner,.5,1.))@EM+D(np.where(inner,.25,0.))@(EF@FP)
    VF=sp.csr_matrix((np.ones(4*m),(F.ravel(),np.repeat(r,4))),(n,m)); val=np.asarray(VF.sum(1)).ravel(); VE=sp.csr_matrix((np.ones(2*ne),(np.r_[e0,e1],np.r_[np.arange(ne),np.arange(ne)])),(n,ne)); ev=np.asarray(VE.sum(1)).ravel(); bd=np.zeros(n,bool); be=~inner; bd[e0[be]]=True; bd[e1[be]]=True; v=np.maximum(val,1); iv=1/v; iev=1/np.maximum(ev,1)
    VI=D(iv*iv)@(VF@FP)+D(2*iv*iev)@(VE@EM)+D((v-3)*iv); VB=sp.csr_matrix((np.ones(2*be.sum()),(np.r_[e0[be],e1[be]],np.r_[np.flatnonzero(be)]*1 if False else np.r_[np.flatnonzero(be),np.flatnonzero(be)])),(n,ne)); nb=np.maximum(np.asarray(VB.sum(1)).ravel(),1); VBm=D(.5/nb)@(VB@EM)+sp.identity(n)*.5; VP=D((~bd).astype(float))@VI+D(bd.astype(float))@VBm
    S=sp.vstack([VP,EP,FP]).tocsr(); ei=ef+n; fi=(r+n+ne)[:,None]; ep=np.roll(ei,1,1); G=np.stack([np.stack([F[:,i],ei[:,i],fi[:,0],ep[:,i]],1) for i in range(4)],1).reshape(-1,4); um=(UV+np.roll(UV,-1,1))/2; uc=UV.mean(1); up=np.roll(um,1,1); V=np.stack([np.stack([UV[:,i],um[:,i],uc,up[:,i]],1) for i in range(4)],1).reshape(-1,4,2); return S,G,V
import numba as nb
@nb.njit(cache=True)
def normals(p,F):
    n=np.zeros_like(p)
    for i in range(len(F)):
        a,b,c,d=F[i]; x0,x1,x2=p[c,0]-p[a,0],p[c,1]-p[a,1],p[c,2]-p[a,2]; y0,y1,y2=p[d,0]-p[b,0],p[d,1]-p[b,1],p[d,2]-p[b,2]; q0,q1,q2=x1*y2-x2*y1,x2*y0-x0*y2,x0*y1-x1*y0
        for k in (a,b,c,d): n[k,0]+=q0; n[k,1]+=q1; n[k,2]+=q2
    for i in range(len(p)): l=np.sqrt(n[i,0]**2+n[i,1]**2+n[i,2]**2)+1e-20; n[i,0]/=l; n[i,1]/=l; n[i,2]/=l
    return n
def near(P,lines,w):
    """how close the points lie to lines on the skin: 1 on the line"""
    o=np.zeros(len(P))
    for L,a,wd in lines:
        L=np.asarray(L,float); q=np.concatenate([L[i]+(L[i+1]-L[i])*np.linspace(0,1,max(int(np.linalg.norm(L[i+1]-L[i])/.0006),2))[:,None] for i in range(len(L)-1)]); u=np.linspace(0,1,len(q)); t=cKDTree(q); d,i=t.query(P,distance_upper_bound=.02); ok=np.isfinite(d); o[ok]=np.maximum(o[ok],a*np.exp(-(d[ok]/(wd*w))**2)*np.clip(np.minimum(u[i[ok]],1-u[i[ok]])*8+.25,0,1))
    return o
class Skin:
    """parts: head and neck, upper arms, hands"""
    def __init__(s):
        import wear; rs=np.random.RandomState(21); v=B.rest[:13380]; F0=B.faces[:13378]; quad_=F0[:,0]!=F0[:,3]; uv=B.uv[B.fuv[:13378]]; warm=wear.warm; zN=wear.NECK[2]; s.parts=[]; W=B.W[:13380]
        s_low={sd:((v-B.head[I['lowerarm01.'+sd]])@U(B.head[I['wrist.'+sd]]-B.head[I['lowerarm01.'+sd]]))/np.linalg.norm(B.head[I['wrist.'+sd]]-B.head[I['lowerarm01.'+sd]]) for sd in 'LR'}; low=np.where(v[:,0]>0,s_low['L'],s_low['R']); fore=W[:,[i for n,i in I.items() if n.startswith(('lowerarm','wrist','finger','metacarpal'))]].sum(1); f3=lambda q,fn:fn(q[F0],axis=1)
        arm=(warm>.02)&((fore<.5)|(low<.55)); hand=(fore>.5)&(low>.35); head=(v[:,2]>zN-.13)&(warm<.35)
        for name,mask,lv in (('head',head,3),('arms',arm,4),('hands',hand,3)):
            k=mask[F0].all(1)&quad_; f=F0[k]; u=uv[k]; idx,f=np.unique(f,return_inverse=True); f=f.reshape(-1,4); S=sp.identity(len(idx),format='csr'); n=len(idx)
            for _ in range(lv): M,f,u=divide(f,n,u); S=(M@S).tocsr(); n=S.shape[0]
            P=S@v[idx]; N=normals(P,f); wv=S@W[idx][:,[I['upperarm01.L']]] if 0 else None; vein=np.zeros(n); red=np.zeros(n); h=np.zeros(n); tree=cKDTree(P); on=lambda L:P[tree.query(np.asarray(L,float))[1]]
            if name=='arms':
                # veins that climb the arm, fork and wander
                for sd in 'LR':
                    a,b,c=B.head[I['upperarm01.'+sd]],B.head[I['lowerarm01.'+sd]],B.head[I['wrist.'+sd]]; lines=[]
                    def grow(p,d,L,w,dep):
                        q=[p]; 
                        for _ in range(max(int(L/.012),3)): d=U(d+rs.normal(size=3)*.30); x=P[tree.query(q[-1]+d*.012)[1]]; d=U(U(x-q[-1]+1e-9)*.6+d*.4) if np.linalg.norm(x-q[-1])>1e-4 else d; q.append(x)
                        lines.append((np.array(q),1.*w,1.)); 
                        if dep<3:
                            for _ in range(rs.randint(1,4)): i=rs.randint(2,max(len(q)-2,3)); i=min(i,len(q)-1); g=U(d+rs.normal(size=3)*.9); grow(q[i],g,L*rs.uniform(.25,.55),w*rs.uniform(.55,.85),dep+1)
                    ax=U(a-b); ax2=U(b-c); sgn=1 if sd=='L' else -1
                    for off,L,w in (((0,-.055,.02),.22,1.),((sgn*.03,-.045,.045),.16,.8),((0,.03,.05),.13,.55),((sgn*-.02,-.05,-.03),.17,.7)): grow(on([b+ax*.01+np.array(off)])[0],ax,L,w,0); grow(on([b-ax2*.005+np.array(off)*.9])[0],-ax2,L*.7,w,1)
                    vein=np.maximum(vein,near(P,lines,.0026))
                h=vein*.0024; co=P; fib=fbm(co[:,0]*60+co[:,2]*40,co[:,1]*150,co[:,2]*60,3,5); h+=.00020*fib+.00055*fbm(co[:,0]*34,co[:,1]*34,co[:,2]*34,4,6)
                # where one muscle meets the next: furrows along the arm, and the strands inside a muscle
                for sd in 'LR':
                    a,b=B.head[I['upperarm01.'+sd]],B.head[I['lowerarm01.'+sd]]; ax=U(b-a); L_=np.linalg.norm(b-a); r=P-a; q=r@ax/L_; e1=U(np.array([0,-1.,0])+ax*ax[1]); e2=np.cross(ax,e1); th_=np.arctan2(r@e2,r@e1); near_=((P[:,0]>0)==(sd=='L')); dd=lambda t0:np.angle(np.exp(1j*(th_-t0)))*.055
                    for t0,d_,w_ in ((1.45,.0040,.0085),(-1.45,.0040,.0085),(2.55,.0022,.0075),(.10,.0009,.006)): h-=near_*d_*np.exp(-((dd(t0+.35*np.sin(q*3.))/w_)**2))*soft(.30,.48,q)*(1-soft(.86,1.0,q))
                    h-=near_*.0032*np.exp(-(((q-.36-.13*np.cos(th_))*L_/.0100)**2))*soft(-.5,.4,np.cos(th_-.3)); h+=near_*.0060*np.exp(-((q-.66)/.15)**2)*np.clip(np.cos(th_),0,1)**1.5+near_*.0045*np.exp(-((q-.56)/.16)**2)*np.clip(-np.cos(th_),0,1)**1.5; h+=near_*.00014*np.sin(th_*46+4*fbm(q*6,th_*2,0.,3,31))*soft(.1,.5,fbm(q*3,th_*1.3,0.,3,32)+.35)*soft(.05,.2,q)*(1-soft(.85,1.,q)); red=.35*soft(.1,.6,fbm(co[:,0]*14,co[:,1]*14,co[:,2]*14,3,8))
            elif name=='hands':
                for sd in 'LR':
                    w_=B.head[I['wrist.'+sd]]; lines=[]; _,d,nn,th=pose.frame(sd); back=-nn*pose.PALM[sd]
                    for k_ in (2,3,4,5): kn=B.head[I[f'finger{k_}-1.{sd}']]; off=(k_-3.4)*.004*th; q=[w_+(kn-w_)*t+back*.03+off*np.sin(t*3)+th*.004*np.sin(t*7+k_) for t in np.linspace(.05,.92,7)]; lines.append((on(q),rs.uniform(.7,1.),1.)); red=np.maximum(red,.8*np.exp(-(np.linalg.norm(P-kn,axis=1)/.013)**2)); j2=B.head[I[f'finger{k_}-2.{sd}']]; red=np.maximum(red,.6*np.exp(-(np.linalg.norm(P-j2,axis=1)/.010)**2)); dj=(P-j2)@U(j2-kn); h-=.00045*(np.cos(dj*2*np.pi/.0032)*.5+.5)*np.exp(-(dj/.006)**2)*(np.linalg.norm(P-j2,axis=1)<.016)*(((P-j2)@back)>.001)
                    vein=np.maximum(vein,near(P,lines,.0019))
                h+=vein*.0010+.00022*fbm(P[:,0]*90,P[:,1]*90,P[:,2]*90,4,7)
            else:
                X,Y,Z=P.T; L=[]; m=lambda q:[on(q),on([[-a,b,c] for a,b,c in q])]
                def groove(q,a,w,both=True): [L.append((l,a,w)) for l in (m(q) if both else [on(q)])]
                groove([(.0085,-.19,2.028),(.0105,-.19,2.037),(.0095,-.19,2.047),(.0105,-.18,2.056)],1.,1.); groove([(.0035,-.19,2.032),(.0040,-.19,2.042)],.55,.8)
                for z,a in ((2.0605,.62),(2.0715,.55),(2.0820,.40)): groove([(-.040,-.15,z-.004),(-.024,-.17,z+.0015),(-.008,-.18,z-.001),(.008,-.18,z-.0015),(.024,-.17,z+.001),(.041,-.15,z-.0045)],a,.95,False)
                groove([(.0195,-.175,1.9765),(.0265,-.170,1.9660),(.0335,-.163,1.9520),(.0365,-.158,1.9390)],1.15,1.5); groove([(.0200,-.168,2.0060),(.0300,-.168,1.9995),(.0420,-.160,1.9990)],.55,1.); groove([(.0230,-.168,2.0020),(.0330,-.166,1.9935),(.0440,-.158,1.9900)],.45,1.2)
                for dz,a in ((.006,.5),(.000,.6),(-.006,.5)): groove([(.0570,-.142,2.0170+dz*.4),(.0640,-.132,2.0160+dz),(.0700,-.121,2.0150+dz*1.7)],a,.7)
                groove([(.0600,-.10,1.975),(.0560,-.125,1.955),(.0500,-.14,1.935)],.5,3.); w=near(P,L,.0011); h=-w*.00095; h+=.00022*fbm(X*130,Y*130,Z*130,3,9)+.00030*fbm(X*45,Y*45,Z*45,3,10); ch=np.exp(-((np.abs(X)-.047)/.017)**2-((Z-1.990)/.014)**2)*(Y<-.10); no=np.exp(-(X/.016)**2-((Z-1.985)/.012)**2)*(Y<-.17); fo=.35*np.exp(-((Z-2.062)/.018)**2)*(Y<-.12); ea=.9*((np.abs(X)>.090)&(Y>-.09)&(Y<-.005)&(Z<2.04)); red=np.clip(.75*ch+.9*no+fo+ea+.25*soft(.0,.6,fbm(X*30,Y*30,Z*30,3,11)),0,1); tv=[]      # a vein at the temple
                for sgn in (1,-1): tv.append((on([(sgn*.072,-.120,2.030),(sgn*.076,-.112,2.042),(sgn*.072,-.116,2.053),(sgn*.066,-.128,2.064)]),.55,1.))
                vein=near(P,tv,.0016); h+=vein*.0006
            s.parts.append(dict(name=name,idx=idx,S=S.astype(np.float32).tocsr(),F=f.astype(np.int64),uv=u,rest=P,h=h,A=np.stack([vein,red],1)))
    def place(s,c,part): p=(part['S']@c[part['idx']]).astype(np.float64); return p+normals(p,part['F'])*part['h'][:,None]
if __name__=='__main__':
    import time,pickle; t=time.time(); s=Skin(); pickle.dump(s.parts,open( __import__('os').environ['FILM']+'/cache_skin.pkl','wb')); print([(p['name'],len(p['rest']),len(p['F']),round(float(p['h'].min()*1000),2),round(float(p['h'].max()*1000),2)) for p in s.parts],round(time.time()-t,1)); c=B.rest[:13380]; t=time.time(); [Skin.place(s,c,p) for p in s.parts]; print('place',round(time.time()-t,2))
