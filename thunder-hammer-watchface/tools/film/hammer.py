"""the hammer: handle along z with the grip at 0, head across x with its middle at z=HEAD. Every mark is real shape."""
import numpy as np; from noise import *
HEAD=.50; HX,HY,HZ=.235,.128,.128
def braid(s,t,n=3,w=.30):
    """a plait: s runs along it, t from -1 to 1 across. height 0..1"""
    h=np.zeros_like(s)
    for i in range(n):
        a=s+2*np.pi*i/n; y=.62*np.sin(a); slope=np.sqrt(1+(.62*np.cos(a)*1.1)**2); d=np.abs(t-y)/slope/w; over=.5+.5*np.cos(2*a-.6 if n%2 else 2*a); r=np.where(d<1,np.sqrt(np.maximum(1-d*d,0))*(.62+.38*over),0); h=np.maximum(h,r)
    return h
def seg(x,y,a,b): a=np.array(a,float); b=np.array(b,float); d=b-a; t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/(d@d),0,1); return np.hypot(x-a[0]-t*d[0],y-a[1]-t*d[1])
RUNES={'thurs':[((-.28,-1),(-.28,1)),((-.28,.52),(.34,0)),((.34,0),(-.28,-.52))],'ur':[((-.38,-1),(-.38,1)),((-.38,1),(.38,.45)),((.38,.45),(.38,-1))],'reid':[((-.34,-1),(-.34,1)),((-.34,1),(.34,.55)),((.34,.55),(-.34,.05)),((-.34,.05),(.38,-1))]}      # THUR, the god's name as it stands on old stones
def rune(n,x,y): return np.min([seg(x,y,a,b) for a,b in RUNES[n]],0)
def groove(d,w): return np.clip(1-d/w,0,1)
def head(N=520):
    V=[];F=[];A=[];o=0
    for face in range(6):
        ax=face//2; sg=1 if face%2==0 else -1; H=np.array([HX,HY,HZ]); u,v=[i for i in range(3) if i!=ax]; nu,nv=(int(N*1.8),N) if u==0 else (N,N); q=lambda n:np.sin(np.linspace(-1,1,n)*np.pi/2*.93)/np.sin(np.pi/2*.93)
        a,b=np.meshgrid(q(nu),q(nv),indexing='ij'); P=np.zeros(a.shape+(3,)); P[...,ax]=sg*H[ax]; P[...,u]=a*H[u]; P[...,v]=b*H[v]
        # a block whose corners are cut: narrower towards both ends, with a step
        x=np.abs(P[...,0]); cut=.030*soft(.165,.235,x)+.007*soft(.158,.164,x)-.010*soft(.060,.066,x)*(1-soft(.150,.158,x)); lim=np.stack([np.full_like(x,HX),HY-cut,HZ-cut],-1); c=np.clip(P,-lim,lim); rad=.012; core=np.clip(c,-(lim-rad),lim-rad); d=c-core; n=d/np.maximum(np.linalg.norm(d,axis=-1,keepdims=True),1e-9); yz=n[...,1:2]*0
        # cut long edges: an octagon
        ay,az=np.abs(c[...,1]),np.abs(c[...,2]); e=ay+az-(lim[...,1]+lim[...,2]-.034); m=e>0; S=core+n*rad; k=np.maximum(np.abs(S[...,1])+np.abs(S[...,2])-(lim[...,1]+lim[...,2]-.034),0)/2; S[...,1]-=np.sign(S[...,1])*k; S[...,2]-=np.sign(S[...,2])*k; w=np.clip(k/.004,0,1)[...,None]; nn=np.stack([n[...,0]*0,np.sign(S[...,1]),np.sign(S[...,2])],-1)/np.sqrt(2); n=n*(1-w)+nn*w; n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
        h=np.zeros_like(x); g=np.zeros_like(x); X=S[...,0]
        if ax!=0:
            t=(S[...,v] if u==0 else S[...,u]); L=(HZ if v==2 or u==2 else HY); tt=t/L; ring=np.hypot(X,t)
            # the middle: a round shield with a plait round a rune
            plate=(1-soft(.098,.101,ring)); h+=.0035*plate; br=braid(np.arctan2(t,X)*8,(ring-.082)/.0135,3,.34); band=soft(.066,.068,ring)*(1-soft(.096,.098,ring)); h+=band*(br*.0055-.0035); h-=.0030*(1-soft(.060,.0615,ring)); h+=.0016*np.exp(-((ring-.0615)/.0012)**2)
            q0=(-sg if ax==1 else 1); nm,fl={3:('thurs',-1),2:('thurs',1),4:('ur',1),5:('reid',1)}[face]; r=rune(nm,X/.046*q0*fl,t/.046*fl)*.046; h-=.0060*(1-soft(.0035,.0062,r)); g=np.maximum(g,1-soft(.0030,.0058,r)); h+=.0012*np.exp(-((r-.0085)/.0013)**2)*(1-soft(.050,.056,ring))
            # plaits round both ends of the middle
            for s0 in (-1,1):
                z=(X-s0*.125)/.020; bb=soft(-1.25,-1.18,z)*(1-soft(1.18,1.25,z)); flat=1-soft(L-.034,L-.026,np.abs(t)); h+=bb*(braid(t*88,z,3,.34)*.0060-.0042)*flat-bb*.001*(1-flat)
                for e0 in (.098,.152): h-=.0022*np.exp(-((X-s0*e0)/.0016)**2); g=np.maximum(g,.85*np.exp(-((X-s0*e0)/.0013)**2)*(ring>.103))
                for e0 in (.186,.196): h-=.0016*np.exp(-((X-s0*e0)/.0013)**2)
        else:
            a1=np.maximum(np.abs(S[...,1])/(HY-.037),np.abs(S[...,2])/(HZ-.037)); h-=.0035*soft(.80,.79,a1)*0; h+=.0025*(1-soft(.70,.74,a1)); h-=.0018*np.exp(-((a1-.84)/.014)**2)
        q3=S/np.array([1,1,1]); nz=fbm(q3[...,0]*9+3.1,q3[...,1]*9+q3[...,2]*7.3,0.,4,11); h+=.0011*nz      # beaten by hand
        dents=value(q3[...,0]*31+q3[...,2]*5,q3[...,1]*31-q3[...,2]*29,0.,5); h-=.0032*soft(.55,.95,dents); d2=fbm(q3[...,0]*70+q3[...,2]*33,q3[...,1]*70+q3[...,2]*51,0.,3,8); h-=.0006*soft(.1,.7,d2)
        scr=0
        for i in range(26):
            rs=np.random.RandomState(100*face+i); p0=rs.uniform(-1,1,2); an=rs.uniform(0,np.pi); ln=rs.uniform(.1,.5); uu,vv=a,b; dd=seg(uu,vv,p0,p0+ln*np.array([np.cos(an),np.sin(an)])); scr=np.maximum(scr,np.clip(1-dd/rs.uniform(.003,.008),0,1)*rs.uniform(.3,1))
        h-=.0007*scr
        edge=np.clip(np.abs(k/.004-.5)*0,0,1); ck=soft(.30,.85,fbm(q3[...,0]*17,q3[...,1]*17+q3[...,2]*17,0.,2,3)); near=np.exp(-(np.abs(np.abs(S[...,1])+np.abs(S[...,2])-(lim[...,1]+lim[...,2]-.034))/.005)**2)+np.exp(-((HX-x)/.006)**2); h-=.0021*ck*np.clip(near,0,1)
        # curvature of the height: hollows are dark, ridges are worn bright
        from scipy.ndimage import gaussian_filter as G
        sm=G(h,7); hol=np.clip((sm-h)/.0022,-1,1); worn=np.clip(near*.8+np.clip(-hol,0,1)*.8+scr*.5-.2*ck,0,1)
        P=S+n*h[...,None]; P[...,2]+=HEAD; i=np.arange(a.size).reshape(a.shape)+o; f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); nrm=np.cross(P[1,0]-P[0,0],P[0,1]-P[0,0]); cen=P[nu//2,nv//2]-np.array([0,0,HEAD]); 
        if np.cross(P[nu//2+1,nv//2]-P[nu//2,nv//2],P[nu//2,nv//2+1]-P[nu//2,nv//2])@cen<0: f=f[:,::-1]
        V.append(P.reshape(-1,3)); F.append(f); A.append(np.stack([np.clip(hol,0,1),worn,g],-1).reshape(-1,3)); o+=a.size
    return np.concatenate(V),np.concatenate(F),np.concatenate(A)
def lathe(z,r,h,n,flip=False):
    """a turned body: r(z) plus h(angle,z)"""
    t=np.linspace(0,2*np.pi,n,endpoint=False); Z,T=np.meshgrid(z,t,indexing='ij'); R=r[:,None]+h(T,Z); P=np.stack([R*np.cos(T),R*np.sin(T),Z],-1); i=np.arange(Z.size).reshape(Z.shape); j=np.roll(i,-1,1); f=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4); return P.reshape(-1,3),f,T,Z
LEAD=.034
def grip():
    z=np.linspace(-.135,HEAD-HZ+.01,1500); r=np.full_like(z,.0215)+.0025*np.exp(-((z+.02)/.09)**2)
    def h(T,Z):
        p=(Z/LEAD-T/(2*np.pi)); q=p%1; lap=.0026*(1-q)**.7*soft(0,.05,q)+.0007*np.exp(-((q-.10)/.03)**2)
        st=((T*11/(2*np.pi)+np.floor(p)*.5)%1-.5); stitch=np.exp(-((q-.16)/.022)**2)*(np.abs(st)<.30)*.0009; wr=.0007*fbm(T*9,Z*160,0.,4,2)+.0005*fbm(T*3+Z*40,Z*30,0.,3,4); return lap+stitch+wr
    V,F,T,Z=lathe(z,r,h,360); q=(Z/LEAD-T/(2*np.pi))%1; return V,F,np.stack([np.exp(-(q/.05)**2)+np.exp(-((1-q)/.04)**2),np.clip(1-q,0,1)*.6,0*q],-1).reshape(-1,3)
def metal_parts():
    out=[]
    def ring(z0,z1,r0,r1,pl,n=900,m=150,turns=6):
        z=np.linspace(z0,z1,m); u=np.linspace(-1,1,m); r=np.interp(u,[-1,-.94,.94,1],[r0-.006,r0,r1,r1-.006]); r+=.0016*(np.exp(-((u+.88)/.05)**2)+np.exp(-((u-.88)/.05)**2))
        h=lambda T,Z: pl*((braid(T*turns,(Z-(z0+z1)/2)/((z1-z0)/2)*1.28,3,.34)*.0042-.0022)*(np.abs((Z-(z0+z1)/2)/((z1-z0)/2))<.78))+.0004*fbm(T*8,Z*120,0.,3,7)
        V,F,T,Z=lathe(z,r,h,n); c=1-np.clip(h(T,Z)/.002+.5,0,1); out.append((V,F,np.stack([c*.9*(np.abs((Z-(z0+z1)/2)/((z1-z0)/2))<.78),1-c*.8,0*c],-1).reshape(-1,3)))
    ring(HEAD-HZ-.050,HEAD-HZ+.006,.0330,.0420,1); ring(-.150,-.108,.0300,.0285,1,turns=5)
    # the knob: turned steps and a ring
    z=np.linspace(-.196,-.146,200); u=(z+.196)/.050; r=np.interp(u,[0,.04,.30,.42,.50,.62,.72,1],[.001,.016,.029,.0335,.0325,.0265,.0245,.0285]); V,F,T,Z=lathe(z,r,lambda T,Z:.0018*np.cos(T*8)*np.exp(-((Z+.176)/.006)**2)+.0004*fbm(T*7,Z*90,0.,3,1),240); out.append((V,F,np.stack([np.clip(-np.cos(T*8),0,1)*np.exp(-((Z+.176)/.006)**2)*.7,.6+0*T,0*T],-1).reshape(-1,3)))
    a=np.linspace(0,2*np.pi,96,endpoint=False); b=np.linspace(0,2*np.pi,20,endpoint=False); A,B=np.meshgrid(a,b,indexing='ij'); R=.0215+.0034*np.cos(B); P=np.stack([R*np.cos(A),.0034*np.sin(B),R*np.sin(A)-.2145],-1); i=np.arange(A.size).reshape(A.shape); j=np.roll(i,-1,0); k=np.roll(i,-1,1); l=np.roll(j,-1,1); out.append((P.reshape(-1,3),np.stack([i,j,l,k],-1).reshape(-1,4),np.stack([0*A,.7+0*A,0*A],-1).reshape(-1,3)))
    V,F,A=[],[],[];o=0
    for v,f,a in out: V.append(v); F.append(f+o); A.append(a); o+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(A)
def build(bl,bpy,N=520):
    """three objects under one empty; 'power' is the light in the runes"""
    top=bpy.data.objects.new('hammer',None); bl.S.collection.objects.link(top); top.rotation_mode='QUATERNION'
    def attr(o,A):
        for i,n in enumerate(('hollow','worn','rune')): a=o.data.attributes.new(n,'FLOAT','POINT'); a.data.foreach_set('value',A[:,i].astype(np.float32))
    def steel(glow):
        m,t=bl.material('steel'); at=lambda n:t.add('Attribute',{'attribute_name':n}).outputs[2]; co=t.add('TexCoord').outputs[3]; big=t.add('TexNoise',Vector=co,Scale=9.,Detail=8.,Roughness=.62); fine=t.add('TexNoise',Vector=co,Scale=140.,Detail=4.,Roughness=.6)
        worn=t.math('ADD',at('worn'),t.math('MULTIPLY_ADD',big.outputs[0],.5,-.27),clamp=True); hol=at('hollow'); base=t.mix(worn,(.105,.112,.125),(.50,.515,.54)); base=t.mix(t.math('MULTIPLY',hol,.92),base,(.012,.012,.014)); rust=t.math('MULTIPLY',t.range(big.outputs[0],.56,.72),.30); base=t.mix(rust,base,(.10,.058,.034))
        sand=t.math('MULTIPLY',t.range(fine.outputs[0],.50,.60),t.math('MULTIPLY_ADD',hol,.55,.02),clamp=True); base=t.mix(sand,base,(.42,.33,.23)); ro=t.math('ADD',t.math('MULTIPLY_ADD',big.outputs[0],.34,.20),t.math('MULTIPLY',hol,.25)); ro=t.math('ADD',ro,t.math('MULTIPLY',worn,-.12),clamp=True); ro=t.mix(sand,ro,(.95,.95,.95)) if False else ro
        b=t.add('Bump',Strength=.12,Distance=.0006,Height=fine.outputs[0]); s=t.add('BsdfPrincipled',Base_Color=base,Metallic=t.math('SUBTRACT',1,sand),Roughness=ro,Normal=b.outputs[0])
        if glow: v=t.add('Value'); v.name='power'; e=t.math('MULTIPLY',at('rune'),v.outputs[0]); t.set(s,'Emission Color',t.ramp(at('rune'),(0,(.10,.34,1)),(1,(.55,.82,1)))); t.set(s,'Emission Strength',e)
        t.out(s); return m
    def leather():
        m,t=bl.material('leather'); at=lambda n:t.add('Attribute',{'attribute_name':n}).outputs[2]; co=t.add('TexCoord').outputs[3]; n=t.add('TexNoise',Vector=co,Scale=60.,Detail=6.,Roughness=.65); v=t.add('TexVoronoi',Vector=co,Scale=520.); w=t.math('MULTIPLY_ADD',n.outputs[0],.9,-.25,clamp=True); base=t.mix(t.math('MULTIPLY',at('worn'),w,clamp=True),(.050,.0120,.0095),(.24,.075,.055)); base=t.mix(t.math('MULTIPLY',at('hollow'),.85),base,(.006,.004,.003)); b=t.add('Bump',Strength=.35,Distance=.0006,Height=t.math('ADD',n.outputs[0],t.math('MULTIPLY',v.outputs[0],.5)))
        t.out(t.add('BsdfPrincipled',Base_Color=base,Roughness=t.math('MULTIPLY_ADD',n.outputs[0],-.35,.72),Normal=b.outputs[0])); return m
    ms=steel(True)
    import os,pickle; c= __import__('os').environ['FILM']+'/cache_hammer_%d.pkl'%N
    if not os.path.exists(c): pickle.dump((head(N),grip(),metal_parts()),open(c,'wb'))
    H,G,M=pickle.load(open(c,'rb'))
    for n,(V,F,A),mt in (('head',H,ms),('grip',G,leather()),('fittings',M,ms)):
        o=bl.mesh(n,V,F,None,mt); attr(o,A); o.parent=top
    return top,ms.node_tree.nodes['power'].outputs[0]
