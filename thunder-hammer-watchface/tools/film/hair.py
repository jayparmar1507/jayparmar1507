"""long fair hair in the wind, beard and brows: thousands of single hairs"""
import numpy as np, numba as nb, pose; from pose import B,I,U; from noise import soft,fbm,_f
from scipy.spatial import cKDTree
V0=B.rest[:13380]; F0=B.faces[:13378]; HEADC=np.array([0.,-.055,2.025]); RAD=np.array([.098,.136,.128])
def scatter(mask,n,seed):
    """n places on the skin where mask (a function of the point) says so, with the way out"""
    rs=np.random.RandomState(seed); f=F0[(V0[F0][:,:,2].min(1)>1.84)]; t=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]); a,b,c=V0[t[:,0]],V0[t[:,1]],V0[t[:,2]]; cr=np.cross(b-a,c-a); ar=np.linalg.norm(cr,axis=1); ok=ar>1e-12; a,b,c,cr,ar=a[ok],b[ok],c[ok],cr[ok],ar[ok]; P=np.empty((0,3)); N=np.empty((0,3)); D=np.empty(0)
    while len(P)<n: i=rs.choice(len(ar),n*6,p=ar/ar.sum()); u,v=rs.uniform(0,1,(2,len(i))); s=u+v>1; u[s],v[s]=1-u[s],1-v[s]; p=a[i]+(b[i]-a[i])*u[:,None]+(c[i]-a[i])*v[:,None]; q=mask(p); k=rs.uniform(0,1,len(p))<q; P=np.concatenate([P,p[k]]); N=np.concatenate([N,cr[i][k]/ar[i][k,None]]); D=np.concatenate([D,q[k]])
    return P[:n],N[:n],D[:n]
def scalp(p):
    x,y,z=np.abs(p[:,0]),p[:,1],p[:,2]; line=np.interp(y,[-.21,-.165,-.13,-.095,-.07,-.045,-.02,.0,.06],[2.13,2.088,2.066,2.035,2.005,2.025,2.000,1.925,1.905])+.010*np.sin(x*55)*(y<-.12)-.012*np.exp(-(x/.018)**2)*(y<-.13); ear=(x>.088)&(y>-.085)&(y<-.005)&(z<2.035); return soft(-.004,.008,z-line)*(~ear)
def beard(p):
    x,y,z=np.abs(p[:,0]),p[:,1],p[:,2]; up=np.interp(y,[-.20,-.175,-.15,-.12,-.095,-.075,-.06],[1.975,1.972,1.952,1.957,1.985,2.020,2.03]); lips=((x/.0315)**2+((z-1.9435)/.0125)**2)<1; nose=((z>1.9725)|((z>1.9665)&(x<.019)))&(y<-.15); low=np.interp(y,[-.19,-.15,-.10,-.06,-.03],[1.86,1.872,1.885,1.90,1.95]); back=soft(-.050,-.066,y); bald=np.exp(-((x-.024)/.009)**2-((z-1.925)/.006)**2)*.8; return soft(0,.008,up-z)*soft(0,.007,z-low)*back*(~lips)*(~nose)*(1-bald)
def brows(p):
    x,y,z=np.abs(p[:,0]),p[:,1],p[:,2]; u=(x-.013)/.048; mid=2.0315+.0128*soft(0,.80,u)-.0065*soft(.72,1.05,u); w=.0072*(1-.58*np.clip(u,0,1)); return ((u>0)&(u<1)&(y<-.12))*np.exp(-((z-mid)/w)**4)*soft(0,.15,u)
K=34
@nb.njit(parallel=True,cache=True)
def grow(P,N,comb,L,stiff,ph,wd,wsp,t,hc,hR,rad,caps,out):
    """every hair starts out of the skin, lies back along the head, then the wind takes it"""
    from_=0
    for i in nb.prange(len(P)):
        p=P[i].copy(); ds=L[i]/(K-1); d=N[i]*.75+comb[i]*.65; d/=np.sqrt((d*d).sum()); a,b,c,e=ph[i]
        for k in range(K):
            out[i,k]=p; s=k/(K-1); free=min(max((s-.10)/.45,0.),1.); w=t*(3.2+.9*a)-s*L[i]*9.+b*6.28; lift=np.sin(w+1.7*np.sin(t*1.3+c*6.28)); side=np.sin(w*1.27+e*6.28)
            ty=wd*wsp*.30; tg=np.array([ty[0]+.38*side*wd[1]*free,ty[1]-.38*side*wd[0]*free,ty[2]-.60+.62*lift*free*min(wsp/3.5,1.6)]); tg/=np.sqrt((tg*tg).sum())+1e-9
            tg=comb[i]*(1-free)+tg*free; kk=stiff*(.35+1.2*free)*ds*30; d=d+(tg-d)*min(kk,.6); d/=np.sqrt((d*d).sum())+1e-9; p=p+d*ds
            # the skull, an egg in the space of the head
            q=hR.T@(p-hc); r=q/rad; m=np.sqrt((r*r).sum())
            if m<1.03+.05*s: q=q*(1.03+.05*s)/max(m,1e-6); p=hc+hR@q
            for j in range(len(caps)):
                A=caps[j,:3]; Bv=caps[j,3:6]-A; R=caps[j,6]; h=((p-A)*Bv).sum()/((Bv*Bv).sum()+1e-9); h=min(max(h,0.),1.); v=p-A-Bv*h; l=np.sqrt((v*v).sum())
                if l<R: p=A+Bv*h+v*R/max(l,1e-6)
class Hair:
    def __init__(s,bl,bpy,n=44000,guides=300,nb_=30000):
        s.bl=bl; rs=np.random.RandomState(4); P,N,D=scatter(scalp,n,1); G_,_,_=scatter(scalp,guides,2); s.P,s.N=P,N; s.g=cKDTree(G_).query(P)[1]; s.gp=G_
        def comb(p): # back over the head, a parting near the middle
            x=p[:,0]; d=np.stack([x*6.5+.10*np.sign(x),.95+0*x,.15-3.2*np.clip(2.08-p[:,2],0,.2)],1); return d/np.linalg.norm(d,axis=1,keepdims=True)
        s.comb=comb; s.Pg=G_; _n=cKDTree(P).query(G_)[1]; s.Ng=N[_n]; s.Lg=rs.uniform(.34,.50,guides)*np.where(rs.uniform(size=guides)<.15,.72,1); s.phg=rs.uniform(0,1,(guides,4)); s.ph=.86*s.phg[s.g]+.14*rs.uniform(0,1,(n,4)); s.L=s.Lg[s.g]*(.58+.52*rs.uniform(0,1,n)**.7); s.rs=rs; s.fr=rs.normal(size=(n,3)); s.fr2=rs.uniform(0,6.28,(n,3)); s.cl=rs.uniform(.62,1.,n)**.6; s.cl[rs.uniform(size=n)<.035]*=.15; Gs,_,_=scatter(scalp,2600,12); s.g2=cKDTree(Gs).query(P)[1]; s.Ps=Gs; s.Ns=N[cKDTree(P).query(Gs)[1]]; s.gs=cKDTree(G_).query(Gs)[1]; s.Ls=s.Lg[s.gs]*rs.uniform(.75,1.05,2600); s.phs=.80*s.phg[s.gs]+.20*rs.uniform(0,1,(2600,4))
        s.o=s.curves(bpy,'hair',n,K,.000118,.30); s.o.data.materials.append(s.mat('hair',(.40,.145,.040),.10,.27)); 
        # beard and brows are stiff: they only turn with the head
        P,N,D=scatter(beard,nb_,5); x=P[:,0]; ch=np.exp(-((P[:,2]-1.895)/.030)**2)*np.exp(-(x/.055)**2); mo=(P[:,2]>1.951)&(np.abs(x)<.04); L=.0092+.0165*ch+.006*mo; L=L*rs.uniform(.5,1.2,nb_)*(.45+.55*D); dn=np.stack([x*4+np.where(mo,np.sign(x)*1.3,0),-.18+0*x,-1+0*x],1); dn/=np.linalg.norm(dn,axis=1,keepdims=True); L=L*1.12; s.Bp=s.stiff(P,N,dn,L,9,rs,.38); tc=rs.choice(nb_,2600,replace=False); near_=tc[cKDTree(P[tc]).query(P)[1]]; u9=np.linspace(0,1,9)[None,:,None]; s.Bp=s.Bp+((s.Bp[near_]-P[near_][:,None])*(L/np.maximum(L[near_],1e-6))[:,None,None]+P[near_][:,None]-s.Bp)*(rs.uniform(.25,.85,nb_)[:,None,None]*u9**1.25); s.bo=s.curves(bpy,'beard',nb_,9,.000120,.30); s.bo.data.materials.append(s.mat('beard',(.235,.076,.024),.14,.36))
        P,N,D=scatter(brows,3400,6); sx=np.sign(P[:,0]); dn=np.stack([sx*1.,.25+0*sx,.28+0*sx],1); dn/=np.linalg.norm(dn,axis=1,keepdims=True); s.Ep=s.stiff(P,N,dn,.0098*rs.uniform(.6,1.1,3400),6,rs,.25); s.eo=s.curves(bpy,'brows',3400,6,.000085,.3); s.eo.data.materials.append(s.mat('brows',(.13,.055,.020),.1,.4))
        # lashes along the rims of the lids
        LP=[];LD=[];LL=[]
        for sd in 'LR':
            e=B.head[I['eye.'+sd]]; v=V0[np.unique(F0)]; d=v-e; r=np.linalg.norm(d,axis=1); q=v[(r<.0182)&(d[:,1]<-.006)]
            for up in (1,-1):
                xs=np.linspace(-.0125,.0125,9); rim=[]
                for x in xs: k=(np.abs(q[:,0]-e[0]-x)<.0028)&((q[:,2]-e[2])*up>-.0035); rim.append(q[k][np.argmin(np.abs(q[k][:,2]-e[2]))] if k.any() else None)
                rim=np.array([p for p in rim if p is not None]); m_=120 if up>0 else 60
                if len(rim)<4: continue
                u=np.linspace(.05,.95,m_)*(len(rim)-1); i_=u.astype(int); f=(u-i_)[:,None]; i2=np.minimum(i_+1,len(rim)-1); p=rim[i_]*(1-f)+rim[i2]*f; LP.append(p); x=(p[:,0]-e[0])/.0125; LD.append(np.stack([x*.55,-.9+0*x,.55*up+0*x],1)); LL.append((.0078 if up>0 else .0045)*rs.uniform(.7,1.1,m_))
        LP,LD,LL=map(np.concatenate,(LP,LD,LL)); LD/=np.linalg.norm(LD,axis=1,keepdims=True); s.La=s.stiff(LP,LD,LD*.5+np.stack([0*LL,0*LL,np.sign(LD[:,2])],1)*.9,LL,7,np.random.RandomState(3),.6); s.lo=s.curves(bpy,'lashes',len(LL),7,.00009,.25); s.lo.data.materials.append(s.mat('lashes',(.05,.025,.012),.1,.4)); print('lashes',len(LL))
    def stiff(s,P,N,dn,L,k,rs,out):
        q=[P-N*.0008]; d=N*out*1.6+dn*.55+rs.normal(size=P.shape)*.16
        for j in range(k-1): d=d/np.linalg.norm(d,axis=1,keepdims=True); q.append(q[-1]+d*(L/(k-1))[:,None]); d=d+(dn-d)*.22+rs.normal(size=P.shape)*.09
        return np.stack(q,1)
    def curves(s,bpy,name,n,k,r,tip):
        c=bpy.data.hair_curves.new(name); c.add_curves([k]*n); a=c.attributes.new('radius','FLOAT','POINT') if 'radius' not in c.attributes else c.attributes['radius']; u=np.linspace(0,1,k); a.data.foreach_set('value',np.tile(r*(1-(1-tip)*u**2.2),n).astype(np.float32)); o=bpy.data.objects.new(name,c); s.bl.S.collection.objects.link(o); return o
    def mat(s,name,col,var,ro):
        m,t=s.bl.material(name); hi=t.add('HairInfo'); rn=[x for x in hi.outputs if x.name=='Random'][0]; c=t.ramp(rn,(0,tuple(v*(.62 if var<.14 else .34) for v in col)),(.55,col),(1,tuple(min(v*(1.45 if var<.14 else 2.1),1) for v in col))); p=t.add('BsdfHairPrincipled',Roughness=ro,Radial_Roughness=.35); t.set(p,'Color',c); t.out(p); return m
    def put(s,t,wsp,wd=(.86,.42,.10),only=None):
        """hair for the moment t; the head is where the bones of B are now"""
        i=I['head']; R,T=B.R[i],B.T[i]; f=lambda p:p@R.T+T; wd=U(np.asarray(wd,float)); cap=[]
        j=lambda n,e='head':(lambda q:B.R[q]@getattr(B,e)[q]+B.T[q])(I[n]); cap+=[[*j('neck01'),*j('neck03','tail'),.072],[*(j('spine02')+np.array([0,.01,0])),*j('neck01'),.145]]
        for sd in 'LR': cap+=[[*(j('upperarm01.'+sd)+np.array([0,.01,-.01])),*(j('neck01')+np.array([0,.015,-.03])),.125]]
        cap=np.array(cap,float); hc=f(HEADC[None])[0]
        def g(P,N,L,ph): o=np.empty((len(P),K,3)); grow(np.ascontiguousarray(f(P)),np.ascontiguousarray(N@R.T),np.ascontiguousarray(s.comb(P)@R.T),L,1.,ph,wd,float(wsp),float(t),hc,np.ascontiguousarray(R),RAD,cap,o); return o
        A=g(s.P,s.N,s.L,s.ph); Gd=g(s.Pg,s.Ng,s.Lg,s.phg); G2=g(s.Ps,s.Ns,s.Ls,s.phs); u=np.linspace(0,1,K)[None,:,None]; gg=Gd[s.g]; off=A[:,:1]-gg[:,:1]; tw=u**.8*s.cl[:,None,None]*.95; A=A*(1-tw)+(gg+off*(1-.80*u**.9))*tw; g2=G2[s.g2]; o2=A[:,:1]-g2[:,:1]; g1=Gd[s.gs][s.g2]; oo=g2[:,:1]-g1[:,:1]; mid=g2*(1-.62*u**.8)+(g1+oo*(1-.70*u))*.62*u**.8; t2=np.clip(u*3.,0,1)*(s.cl[:,None,None]**2)*.80; A=A*(1-t2)+(mid+o2*(1-.90*u**.55))*t2; A=A+(.0040*u*np.sin(s.fr2[:,None]+u*9+s.fr[:,None]*2)+.0016*s.fr[:,None]*u)
        s.set(s.o,A); s.set(s.bo,f(s.Bp.reshape(-1,3)).reshape(s.Bp.shape)); s.set(s.eo,f(s.Ep.reshape(-1,3)).reshape(s.Ep.shape)); s.set(s.lo,f(s.La.reshape(-1,3)).reshape(s.La.shape))
    def set(s,o,A): o.data.position_data.foreach_set('vector',A.astype(np.float32).ravel()); o.data.update_tag()
