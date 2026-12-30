"""Draws every picture the Akash Ganga dial uses.
Run from the galaxy render folder (gsky.py, gmap.npy, ../sky2):  python make_assets.py PROJECT_DIR [part ...]"""
import sys,os,json,math; sys.path[:0]=[os.getcwd(),'../sky2']
from gsky import *; import planet; from show import film; from PIL import Image
P=sys.argv[1]; D=f'{P}/res/drawable-nodpi'; os.makedirs(D,exist_ok=True); MF=f'{P}/tools/assets.json'; META=json.load(open(MF)) if os.path.exists(MF) else {}
N=450; u=N/17.4; only=set(sys.argv[2:]); do=lambda k:not only or k in only
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); se=lambda a,b,x:(lambda t:t*t*t*(t*(6*t-15)+10))(np.clip((x-a)/(b-a),0,1))
GOLD=np.array([1.,.74,.42],np.float32); ICE=np.array([.80,.90,1.],np.float32); LW=np.array([.25,.6,.15],np.float32)
def grid(n,z): c=(np.arange(n,dtype=np.float32)+.5-n/2)/z; return np.meshgrid(c,-c)
def down(a,k): return cv2.resize(a.astype(np.float32),(a.shape[1]//k,a.shape[0]//k),interpolation=cv2.INTER_AREA)
def light(c): c=np.clip(c,0,1); return np.dstack([c,c.max(-1)])                       # glowing things: cover equals brightness
def save(name,a,scale=2,lossy=None,trim=False,x=None,y=None,thr=.004):
    """a: premultiplied rgba or rgb, display space, centred on the dial unless x,y (screen px) are given"""
    h,w=a.shape[:2]; x=N/2-w/scale/2 if x is None else x; y=N/2-h/scale/2 if y is None else y
    if trim:
        q=a[...,3] if a.shape[-1]==4 else a.max(-1); Y,X=np.where(q>thr); s=scale; x0,y0,x1,y1=[int(v) for v in(X.min()//s*s,Y.min()//s*s,-(-(X.max()+1)//s)*s,-(-(Y.max()+1)//s)*s)]; a=a[y0:y1,x0:x1]; x+=x0/s; y+=y0/s
    if a.shape[-1]==4: a=a.copy(); a[...,:3]=np.minimum(a[...,:3]/np.maximum(a[...,3:],1e-4),1)
    im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)); im.save(f'{D}/{name}.webp',**(dict(quality=lossy,method=6,alpha_quality=100,use_sharp_yuv=True) if lossy else dict(lossless=True,quality=100,method=6))); META[name]=dict(x=x,y=y,w=im.width/scale,h=im.height/scale)
# ---------------------------------------------------------------- the galaxy, gone to pure black before the glass ends
R_BLACK=8.20; edge=lambda r:np.clip(1-se(4.55,R_BLACK,r),0,1)
def galaxy():
    S=Sky(); n=1760; Z=n/(2*8.5095); k=8.18*Z/(2*math.tan(rad(17.5)))*1.2; B=gbasis(3,-2.5,60); X,Y=grid(n,Z); r=np.hypot(X,Y); V,M,C=S.V,S.M,S.C; hero=M<4.75; q=1.62
    S.V,S.M,S.C=V[~hero],M[~hero],C[~hero]; f=S.view(B,k,n,n,n/2,n/2,q,1.30); g=f@LW; f=np.maximum(g[...,None]+(f-g[...,None])*1.42,0)*(.46+.54*ss(0,.30,g))[...,None]*(1-.26*ss(.42,1.3,g))[...,None]; f=f*(1-.30*(1-ss(.8,5.2,r)))[...,None]
    d=film(f); d=d**1.06; d=d+.40*(d-cv2.GaussianBlur(d,(0,0),2.2)); a=np.clip(d,0,1)*edge(r)[...,None]; a=down(a,2); a[a.max(-1)<1.2/255]=0; save('galaxy',a,2,93)
    b=S.view(B,k,n,n,n/2,n/2,q,1.42,0,1.,.25); lm=cv2.GaussianBlur(b@LW,(0,0),2.4); w=cv2.GaussianBlur(ss(.36,.92,lm),(0,0),5); a=film(cv2.GaussianBlur(b,(0,0),1.)*(w*.080)[...,None])*(1-se(2.8,6.3,r))[...,None]; a=down(a,4); a[a.max(-1)<5/255]=0; save('galaxy_aod',light(a),1)
    I=np.where(hero)[0]; I=I[np.argsort(M[I])]; vis=[]
    for i in I:
        p=B@V[i]
        if p[2]>.4 and math.hypot(p[0],p[1])*2/(1+p[2])*k/Z<7.4: vis.append(i)
    rng=np.random.default_rng(6); print('near stars',len(vis))
    for j in range(3):
        I=np.array(vis[j::3]); f=np.zeros((n,n,3),np.float32); splat(f,V[I].astype(np.float64),M[I].astype(np.float64),C[I],B.astype(np.float64),k,n/2,n/2,1.85,1.75,0.)
        for t in range(26):                                                              # a few extra far suns so every part of the dial sparkles
            a_,q_=rng.uniform(0,6.283),7.3*math.sqrt(rng.uniform(.03,1)); x,y=q_*math.cos(a_),q_*math.sin(a_); d=np.hypot(X-x,Y-y); s=rng.uniform(.020,.034); f+=(np.exp(-(d/s)**2)*rng.uniform(.35,.95)+np.exp(-d/(s*2.6))*.05)[...,None]*bvc(np.array([rng.normal(.35,.5)]))[0]
        for i in I[:3]:
            p=B@V[i]; z=2/(1+p[2])*k/Z; dx,dy=np.abs(X-p[0]*z),np.abs(Y-p[1]*z); f+=((np.exp(-dx/.19-(dy/.013)**2)+np.exp(-dy/.19-(dx/.013)**2))*.62)[...,None]*C[i]
        rim=(213-(8.5+1.6*j)*math.sqrt(2))/u; f=film(f)*np.clip(1-se(4.9,rim,r),0,1)[...,None]**.8; save(f'stars_{j}',light(down(f,2)),2)      # black by the point that can glide to the edge at full tilt
# ---------------------------------------------------------------- orbits, planets
ORB=dict(mercury=34,venus=54,earth=78,mars=102,jupiter=133,saturn=157); SZ=dict(mercury=5.6,venus=9.,earth=11.5,mars=7.4,jupiter=18.,saturn=12.6); FR=dict(mercury=1,venus=48,earth=96,mars=60,jupiter=96,saturn=48); TILT=dict(mercury=0,venus=3,earth=23,mars=25,jupiter=3,saturn=27)
def planets():
    t='dl/E/package/src/assets/textures/'; G=dict(mercury=1.7,venus=1.25,earth=3.3,mars=1.9,jupiter=1.45,saturn=1.35); T={}
    for k,f in dict(mercury='mercury-2k',venus='venus-2k-balanced',earth='earth-bmng-july-4k',mars='mars-2k',jupiter='jupiter-2k',saturn='saturn-2k').items(): a=cv2.imread(t+f+'.jpg')[...,::-1].astype(np.float32)/255; a=cv2.resize(a,(1024,512),interpolation=cv2.INTER_AREA); a=np.clip(a+.5*(a-cv2.GaussianBlur(a,(0,0),3)),0,1)**2.2; T[k]=a*G[k]
    v=T['venus']@LW; v=v/v.mean(); T['venus']=((.50+.50*v**.8)[...,None]*np.array([1.30,.98,.52],np.float32)*1.15).astype(np.float32); c=np.clip(planet.noise(1024,512,14,6,5,.68)*.6+.02,0,1)[...,None]; e=T['earth']; g=(e@LW)[...,None]; e=np.maximum(g+(e-g)*1.25,0)+np.array([.004,.022,.075],np.float32); T['earth']=(e*(1-c)+c*1.75).astype(np.float32); g=T['jupiter']@LW; T['jupiter']=np.clip(g[...,None]+(T['jupiter']-g[...,None])*1.35,0,2).astype(np.float32); ring=np.load('../sky2/cu/ring.npy').astype(np.float32); K=6
    for k in ORB:
        R=SZ[k]; sat=k=='saturn'; half=math.ceil(R*(2.42 if sat else 1.0)+2); m=half*2*2*K//2; Rk=R*K*1.; el=rad(19 if sat else 8); Dc=14.; cam=Dc*np.array([math.cos(1.)*math.cos(el),math.sin(1.)*math.cos(el),math.sin(el)]); B=planet.look(cam,(0,0,0),rad(TILT[k])*.8); l=np.array([.12,.20,.97]); l/=np.linalg.norm(l); sun=l[0]*B[0]+l[1]*B[1]-l[2]*B[2]
        for i in range(FR[k]):
            o=planet.trace(m,cam,B,Rk*math.sqrt(Dc*Dc-1),m/2,m/2,sun,{'jupiter':.0649,'saturn':.098}.get(k,.003),T[k],2.2+2*math.pi*i/FR[k],ring,sat,np.zeros((0,7)),1); y,x=np.ogrid[0:m,0:m]; q=np.hypot(x+.5-m/2,y+.5-m/2)/Rk; al=o[...,3:]; c=film(o[...,:3]/np.maximum(al,1e-3)*1.06)*al; sp=np.exp(-(((x+.5-m/2)/Rk+.02)**2+((m/2-y-.5)/Rk-.40)**2)/.10)[...,None]*.13*al*(q<1)[...,None]; c=c+sp*(1-c); a=np.dstack([np.minimum(c,al),al]); a=down(a,K//2); a[...,:3]=np.clip(a[...,:3]+.45*(a[...,:3]-cv2.GaussianBlur(a[...,:3],(0,0),.9)),0,a[...,3:]); save(f'{k}_{i:02d}',a,2,x=0,y=0)
        # night side: the sun is straight down in this picture, the group turns it to the real direction
        X,Y=grid(half*2*8,8.); q=np.hypot(X,Y)/R; z=np.sqrt(np.clip(1-q*q,0,1)); lit=np.clip((-Y/R*.80+z*.60+.10)/.92,0,1)**.9; a=(1-lit)*.90*(1-ss(.955,1.005,q)); o=np.dstack([np.zeros(a.shape+(3,)),a]) 
        if k in('earth','venus'):
            col=dict(earth=(.36,.68,1.),venus=(1.,.86,.58))[k]; h=np.exp(-np.abs(q-1.0)/.085)*np.clip(.42-Y/R*.62,0,1)*(.85 if k=='earth' else .4)*(q>.86); gl=h[...,None]*np.array(col,np.float32); o=np.dstack([o[...,:3]*(1-h[...,None])+gl,np.clip(o[...,3]*(1-h)+h,0,1)])
        save(f'{k}_night',down(o.astype(np.float32),4),2,x=0,y=0)
    a=cv2.imread(t+'moon-lroc-2k.jpg')[...,::-1].astype(np.float32)/255; a=cv2.resize(a,(512,256),interpolation=cv2.INTER_AREA)**2*2.1; R=3.4; m=96; cam=14*np.array([1.,0,0]); B=planet.look(cam,(0,0,0),0.); l=np.array([0,-.72,.70]); o=planet.trace(m,cam,B,R*8*math.sqrt(195),m/2,m/2,l[0]*B[0]+l[1]*B[1]-l[2]*B[2],.001,a.astype(np.float32),2.,ring,False,np.zeros((0,7)),2); al=o[...,3:]; save('moon',down(np.dstack([np.minimum(film(o[...,:3]/np.maximum(al,1e-3)*1.4)*al+.10*al,al),al]),4),2,x=0,y=0)
    for k,r in ORB.items():                                                              # the light each planet leaves on its orbit; planet at 12 o'clock, trail to its right
        h=r+7; n=h*2*4; X,Y=grid(n,4.); q=np.hypot(X,Y); a=np.arctan2(X,Y)%(2*math.pi); e=(np.exp(-((q-r)/.62)**2)*(np.exp(-a/.50)*.95+np.exp(-a/.12)*.25)+np.exp(-((q-r)/2.6)**2)*np.exp(-a/.30)*.20)*(1-ss(4.2,6.0,a)); save(f'trail_{k}',light(down(np.clip(e,0,1)[...,None]*np.array([1.,.82,.56],np.float32),2)),2)
    r=np.random.default_rng(12)
    for j in range(2):                                                                   # asteroid belt, two depths
        n=(125*2)*8; f=np.zeros((n,n),np.float32)
        for _ in range(420):
            a,q,s=r.uniform(0,6.283),r.normal(115.5,2.0),r.choice([.34,.46,.66],p=[.62,.30,.08])*r.uniform(.85,1.2); x,y=n/2+q*8*math.cos(a),n/2+q*8*math.sin(a); cv2.ellipse(f,((x,y),(s*16,s*16*r.uniform(.6,1)),r.uniform(0,180)),float(r.uniform(.35,.95)),-1,cv2.LINE_AA)
        save(f'belt_{j}',light(down(f,4)[...,None]*np.array([.86,.76,.62],np.float32)*(.95 if j else .70)),2)
# ---------------------------------------------------------------- polished metal
def metal(mask,px,bevel,az,gold=False,round_=.55):
    """mask at px per screen pixel; az: where the light comes from, degrees clockwise from up"""
    d=cv2.distanceTransform((mask>.5).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)/px; h=np.minimum(d,bevel); h=bevel*(1-(1-h/bevel)**(1+round_)); h=cv2.GaussianBlur(h.astype(np.float32),(0,0),.22*px); gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8*px; gy=-cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8*px; w=1/np.sqrt(gx*gx+gy*gy+1); nx,ny,nz=-gx*w,-gy*w,w; rx,ry,rz=2*nz*nx,2*nz*ny,2*nz*nz-1
    out=[]
    for a in(az if hasattr(az,'__len__') else[az]):
        lx,ly=math.sin(rad(a)),math.cos(rad(a)); al=rx*lx+ry*ly; ac=rx*ly-ry*lx; key=ss(.30,.72,al)*(1-ss(.93,1.02,al)*.35)*(1-ss(.55,.95,np.abs(ac))); fill=ss(.25,.9,-al)*.22; top=.30+.16*rz+.10*al; edge_=ss(.55,.95,np.abs(ac))*.24; s=.055+top*.62*np.clip(rz,0,1)**.7+key*1.02+fill+edge_
        base=np.array([1.02,.86,.62] if gold else [.93,.965,1.03],np.float32); cool=np.array([.62,.60,.60] if gold else [.52,.66,.90],np.float32); t=np.clip(key+.55*rz,0,1)[...,None]; out.append(np.clip(s[...,None]*(cool*(1-t)+base*t),0,1.15)**.92)
    return out if hasattr(az,'__len__') else out[0]
def poly(shape,pts,px,ox,oy): m=np.zeros(shape,np.float32); cv2.fillPoly(m,[np.round(np.array([[(ox+x)*px*16,(oy-y)*px*16] for x,y in pts])).astype(np.int32)],1.,cv2.LINE_AA,4); return m
def hand(L,W,T,tail):
    """outline, opening and lume of one hand, screen pixels, pointing up from 0,0"""
    b=.60*L; out=[(-1.6,0),(-T*1.15,L*.10),(-W*.62,L*.36),(-W,b),(0,L),(W,b),(W*.62,L*.36),(T*1.15,L*.10),(1.6,0)]; tl=[(-2.1,0),(-3.0,-tail*.55),(-1.9,-tail*.94),(0,-tail),(1.9,-tail*.94),(3.0,-tail*.55),(2.1,0)]; g=T; op=[(0,L*.155),(-W*.62+g*1.02,L*.375),(-W+g*1.15,b-g*.9),(W-g*1.15,b-g*.9),(W*.62-g*1.02,L*.375)]; lu=[(-W+g*1.15,b+g*.55),(0,L-g*5.2),(W-g*1.15,b+g*.55)]; return out,tl,op,lu
def hands():
    q=8
    for nm,L,W,T,tail in(('hour',113,10.6,2.35,24),('minute',170,8.6,2.05,30)):
        hw=math.ceil(W+3); up=math.ceil(L+3); dn=math.ceil(tail+3); shp=((up+dn)*q,hw*2*q); o,tl,op,lu=hand(L,W,T,tail); po=lambda p:poly(shp,p,q,hw,up); body=np.maximum(po(o),po(tl)); hole=po(op); lm=po(lu); m=np.clip(body-hole-lm,0,1); Im=metal(m,q,1.75 if nm=='hour' else 1.5,[30*i for i in range(12)]); dl=cv2.distanceTransform((lm>.5).astype(np.uint8),cv2.DIST_L2,5)/q; yy=((up-(np.arange(shp[0])+.5)/q)/L)[:,None]; gr=.80+.20*ss(.55,.95,yy); r=np.random.default_rng(3); tex=1+.012*cv2.GaussianBlur(r.standard_normal(shp).astype(np.float32),(0,0),2.2)*4.4; lc=(ICE*np.array([.86,.95,1.06],np.float32))*(gr*(.62+.38*ss(0,1.5,dl))*tex)[...,None]; al=np.clip(m+lm,0,1); hb=np.zeros(shp,np.float32)
        for i,c in enumerate(Im): save(f'{nm}_{i:02d}',down(np.dstack([np.clip(c,0,1)*m[...,None]+np.clip(lc,0,1)*lm[...,None],al]),4),2,x=N/2-hw,y=N/2-up)
        p=16; full=np.pad(np.clip(body,0,1),((p*q,p*q),(p*q,p*q))); s=down(full,4); h1=cv2.GaussianBlur(s,(0,0),3.4); h2=cv2.GaussianBlur(s,(0,0),11); a=np.clip(h1*.62+h2*.70,0,.72); save(f'{nm}_shadow',np.dstack([np.zeros(a.shape+(3,),np.float32),a]),2,x=N/2-hw-p,y=N/2-up-p)
        # always-on: outline and a dim lume only
        rim=np.clip(m-ss(1.0,1.5,cv2.distanceTransform((m>.5).astype(np.uint8),cv2.DIST_L2,5)/q),0,1); c=rim[...,None]*np.array([.40,.44,.50],np.float32)+lm[...,None]*ICE*np.array([.80,.88,.98],np.float32)*.58; save(f'{nm}_aod',down(np.dstack([c,np.clip(body-hole,0,1)]),4 if nm=='x' else 8),1,x=N/2-hw,y=N/2-up)
# ---------------------------------------------------------------- star ring, hour markers, scales
def figures(Z,n):
    """the twelve zodiac figures from the real star chart, bent round the ring"""
    g=np.zeros((n,n),np.float32); dts=np.zeros_like(g); pt_=lambda r,a:(int((n/2+r*Z*math.sin(a))*16),int((n/2-r*Z*math.cos(a))*16)); J={f['id']:f['geometry']['coordinates'] for f in json.load(open(D_+'constellations.lines.json'))['features']}; S=json.load(open(D_+'stars.6.json'))['features']; SV=eqv(*np.array([f['geometry']['coordinates'] for f in S],float).T); SM=np.array([f['properties']['mag'] for f in S])
    for q,cid in enumerate(['Ari','Tau','Gem','Cnc','Leo','Vir','Lib','Sco','Sgr','Cap','Aqr','Psc']):
        V=[eqv(*np.array(x)[:,:2].T.astype(float)) for x in J[cid]]; c=np.concatenate(V).mean(0); c/=np.linalg.norm(c); r=np.cross([0,0,1.],c); r/=np.linalg.norm(r); w=np.cross(c,r); Pn=[np.stack([-(v@r),v@w],1) for v in V]; al=np.concatenate(Pn)
        best=None
        for th in np.radians(np.arange(0,180,5)):                                        # turn each figure to lie along the ring
            R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]]); a=al@R.T; e=np.ptp(a,0); k=min(66/max(e[0],1e-6),16.5/max(e[1],1e-6)); best=max(best or (0,),(k,th))
        k,th=best; R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]]); a=al@R.T; md=(a.max(0)+a.min(0))/2; a0=rad(90-(q*30+15)); r0=194.; seen={}
        for v,p in zip(V,Pn):
            z=(p@R.T-md)*k; pt=[(r0+y,a0+x/r0) for x,y in z]
            for A,B in zip(pt,pt[1:]):
                m=8; seg=[pt_(A[0]+(B[0]-A[0])*t/m,A[1]+(B[1]-A[1])*t/m) for t in range(m+1)]
                for s,t in zip(seg,seg[1:]): cv2.line(g,s,t,1.,max(1,round(.62*Z)),cv2.LINE_AA,4)
            for A,sv in zip(pt,v): i=np.argmax(SV@sv); seen[int(i)]=(A,SM[i])
        for A,mg in seen.values(): cv2.circle(dts,pt_(*A),int(np.clip(1.75-.24*mg,.72,1.7)*Z*16),1.,-1,cv2.LINE_AA,4)
    return g,dts
D_='../data/sky/package/data/'
def frame():
    q=6; n=N*q; X,Y=grid(n,q); r=np.hypot(X,Y); a=np.degrees(np.arctan2(X,Y))%360; g,dts=figures(q,n); ring=lambda R,w:np.clip((w/2-np.abs(r-R))*q+.5,0,1); d=lambda s:np.abs((a+s/2)%s-s/2)*r*math.pi/180; tick=lambda s,w,r0,r1:np.clip((w/2-d(s))*q+.5,0,1)*np.clip((r-r0)*q+.5,0,1)*np.clip((r1-r)*q+.5,0,1)
    gold=np.maximum.reduce([ring(181.5,.7)*.62,tick(1,.55,181.5,184.2)*.62,tick(5,.75,181.5,186.6)*.9,g*.50,dts])
    orb=np.zeros_like(r)
    for k,R in ORB.items(): orb=np.maximum(orb,ring(R,.75)*(.26 if k!='earth' else .32))
    N0=lambda Y,doy:365*(Y-2000)+(Y-1997)//4+doy-1.5; J_=math.radians
    for doy in(1,32,60,91,121,152,182,213,244,274,305,335):                                # Earth's orbit carries the twelve months
        z=N0(2027,doy); M=357.529+.98560028*z; lam=280.459+.98564736*z+1.915*math.sin(J_(M))+.02*math.sin(J_(2*M))+180-24.2; x,y=78*math.cos(J_(lam)),78*math.sin(J_(lam)); orb=np.maximum(orb,np.clip(((1.75 if doy==1 else 1.25)-np.hypot(X-x,Y-y))*q+.5,0,1)*(.95 if doy==1 else .62))
    m=np.zeros((n,n),np.float32); lm=np.zeros_like(m)
    for h in range(12):
        t=rad(h*30); rt=np.array([math.cos(t),math.sin(t)]); up=np.array([math.sin(t),-math.cos(t)])
        def put(M,x0,w0,w1,r0,r1): p=[(x0-w0,r0),(x0+w0,r0),(x0+w1,r1),(x0-w1,r1)]; cv2.fillPoly(M,[np.round(np.array([(n/2+(x*rt+y*up)*q)*16 for x,y in p])).astype(np.int32)],1.,cv2.LINE_AA,4)
        if h==6: continue
        for x0 in((-4.4,4.4) if h==0 else (0,)): e=.35 if h%3 else .85; put(m,x0,2.15+e*.5,2.9+e*.5,180-(6 if h%3==0 else 2),208.5); put(lm,x0,.95+e*.5,1.6+e*.5,182.5-(6 if h%3==0 else 2),206)
    met=np.clip(m-lm,0,1); keep=1-cv2.GaussianBlur(m,(0,0),1.3*q)*1.0; gold=gold*np.clip(1-3*cv2.GaussianBlur(m,(0,0),1.2*q),0,1); six=np.clip(1-ss(12,17,np.hypot(X,(Y+196)*1.15)),0,1); gold=gold*(1-six*(r>186.8))
    mins=np.maximum(tick(6,.8,205.5,209.5)*.62,tick(30,0,0,1))*np.clip(1-3*cv2.GaussianBlur(m,(0,0),1.2*q),0,1); fade=lambda z:1-.45*ss(196,212,z)
    ang=np.radians(a); gl=.62+.30*np.clip(np.cos(ang-.75),0,1)**6+.22*np.clip(np.cos(ang+2.45),0,1)**8
    lume=ICE*np.array([.90,.97,1.05],np.float32)*(.72+.28*ss(0,1.2,cv2.distanceTransform((lm>.5).astype(np.uint8),cv2.DIST_L2,5)/q))[...,None]
    def comp(gb,mt,mb,ob,dark=0.):
        c=np.zeros((n,n,3),np.float32); al=np.zeros((n,n),np.float32)
        for w,col in((orb*ob,np.array([.95,.83,.64],np.float32)),(gold*gb,GOLD*np.array([1,1.04,1.1],np.float32)),(mins*mb*fade(r),ICE)): c=c*(1-w[...,None])+col*w[...,None]; al=al*(1-w)+w
        sh=cv2.GaussianBlur(m,(0,0),2.2*q)*dark; c*=(1-sh)[...,None]; al=al*(1-sh)+sh; w=np.clip(met+lm,0,1)[...,None]; c=c*(1-w)+(np.clip(mt,0,1)*met[...,None]+np.clip(lume,0,1)*lm[...,None]*(1 if dark else 0))*np.clip(w,0,1); return np.dstack([c,al*(1-w[...,0])+w[...,0]*(1 if dark else 0)])
    a_=comp(np.clip(gl*.92,0,1),metal(met,q,1.1,-38),.85,1.,.55); save('frame',down(a_,q),1)
    lit=np.maximum(gold,orb*.55); c=lit[...,None]*np.array([1.,.93,.74],np.float32)+cv2.GaussianBlur(gold,(0,0),1.6*q)[...,None]*GOLD*.55; mm=metal(met,q,1.1,[40,130,220,310]); c=np.maximum(c,np.max(mm,0)*met[...,None]); c=np.maximum(c,lm[...,None]*np.array([.92,.97,1.],np.float32)); c+=cv2.GaussianBlur(lm+met,(0,0),2.4*q)[...,None]*ICE*.35; save('frame_lit',light(down(c,q)),1)
    y=lm[...,None]*ICE*np.array([.76,.86,.98],np.float32)*.50+gold[...,None]*GOLD*.17+orb[...,None]*np.array([.9,.8,.62],np.float32)*.42+mins[...,None]*ICE*.10; save('frame_aod',light(down(y.astype(np.float32),q)),1)
    w=np.minimum(a,360-a); wd=(1-ss(2,34,w))+.55*(1-ss(0,16,np.abs(w-180))); wd=np.clip(wd,0,1)*(r<213)*(r>20); save('wedge',down(np.dstack([np.ones((n,n,3),np.float32)*wd[...,None],wd]).astype(np.float32),q),1)
# ---------------------------------------------------------------- comet, sun, shooting star, burst of light
def lights():
    R=170.; h=184; n=h*2*4; X,Y=grid(n,4.); r=np.hypot(X,Y); b=(-np.arctan2(X,Y))%(2*math.pi); rng=np.random.default_rng(4)
    for j in range(2):
        w=.95+3.4*np.clip(b/1.35,0,1)**.8; wob=np.sin(b*23+j*2.1)*.9*np.clip(b/.8,0,1)+np.sin(b*9.7+j*4)*1.3*np.clip(b/1.2,0,1); t=np.exp(-b/.42)*np.exp(-((r-R-wob)/w)**2)*(1-ss(1.5,2.1,b)); t2=np.exp(-b/.85)*np.exp(-((r-R-.4*wob+1.6*b)/(.55+.9*b))**2)*.5*(1-ss(1.5,2.1,b)); c=t[...,None]*np.array([.52,.78,1.12],np.float32)*.92+t2[...,None]*np.array([1.,.84,.60],np.float32)*.8
        for _ in range(170):
            be=rng.exponential(.42)+.03
            if be>1.7: continue
            rr=R+rng.normal(0,.8+3.0*min(be,1.2)); x,y=-rr*math.sin(be),rr*math.cos(be); s=rng.uniform(.32,.62); i0,i1=int(n/2+x*4)-6,int(n/2-y*4)-6; v=c[i1:i1+13,i0:i0+13]; v+=(np.exp(-((X[i1:i1+13,i0:i0+13]-x)**2+(Y[i1:i1+13,i0:i0+13]-y)**2)/s**2)*rng.uniform(.4,1.)*math.exp(-be/.9))[...,None]*np.array([.90,.96,1.],np.float32)
        d=np.hypot(X,Y-R); c=c+(np.exp(-(d/1.7)**2)*1.6+np.exp(-d/3.0)*.62+np.exp(-d/9.)*.20)[...,None]*np.array([.86,.94,1.05],np.float32); save(f'comet_{j}',light(down(np.minimum(c,1)*ss(h,h-6,np.maximum(np.abs(X),np.abs(Y)))[...,None],2)),2)
    m=64; n=m*2*6; X,Y=grid(n,6.); r=np.hypot(X,Y); a=np.arctan2(Y,X); Rs=10.4
    for j,(p,q_) in enumerate(((9,5),(7,12))):
        ray=(.5+.5*np.sin(a*p+1.3*j))*(.5+.5*np.sin(a*q_+.7+j))*(.75+.25*np.sin(a*31+j)); z=np.maximum(r-Rs,0); g=np.exp(-z/9.5)*(.14+1.25*ray)*.95+np.exp(-z/2.4)*.75*(j==0)+np.exp(-z/20)*.26*(j==0); g=g*ss(m-1,m*.60,r)*ss(Rs-1.2,Rs-.2,r); save(f'corona_{j}',light(down(np.clip(g,0,1)[...,None]*np.array([1.,.72,.36],np.float32),3)),2)
    n=28*16; X,Y=grid(n,16.); r=np.hypot(X,Y); z=np.sqrt(np.clip(1-(r/Rs)**2,0,1)); g=planet.noise(n,n,26,4,7,.62); g2=planet.noise(n,n,9,3,19,.6); mu=.42+.58*z**.65; c=(mu*(1+.050*g+.060*g2))[...,None]*np.array([1.16,.86,.46],np.float32); hot=np.clip(mu*1.05-.55,0,1)[...,None]*np.array([.10,.32,.62],np.float32)*1.5; al=1-ss(Rs-.10,Rs+.10,r); rim=np.exp(-((r-Rs+.55)/.38)**2)*.5; c=np.clip(c+hot,0,1); c=c*(1-rim[...,None]*.6)+rim[...,None]*np.array([1.,.56,.20],np.float32)*.6; save('sun',down(np.dstack([c*al[...,None],al]).astype(np.float32),8),2)
    w,hh=170,14; X=(np.arange(w*8)+.5)/8; Y=(np.arange(hh*8)+.5)/8-hh/2; X,Y=np.meshgrid(X,Y); t=X/(w-12); th=.35+1.15*t**2; e=np.exp(-(Y/th)**2)*np.clip(t,0,1)**2.1*(X<w-12)+np.exp(-np.hypot(X-w+12,Y)**2/2.0)*1.3+np.exp(-np.hypot(X-w+12,Y)/2.4)*.45; save('meteor',light(down(np.clip(e,0,1)[...,None]*np.array([.90,.96,1.],np.float32)*ss(0,9,X)[...,None]*ss(w,w-5,X)[...,None],4).astype(np.float32)),2,x=0,y=0)
    # raise the wrist: starlight streams outward and a ring of light opens the galaxy
    n=428*2; X,Y=grid(n,2.); r=np.hypot(X,Y); a=np.arctan2(Y,X); K=18; rng=np.random.default_rng(31); ST=[(rng.uniform(0,6.283),rng.uniform(.02,.62),rng.uniform(.6,1.5),rng.uniform(.4,1.)) for _ in range(330)]; ez=lambda t:1-(1-t)**2.6
    for i in range(K):
        t=(i+.35)/K; f=np.zeros((n,n),np.float32); p0,p1=ez(max(t-.085,0)),ez(t)
        for A,s,w_,br in ST:
            r0,r1=(s+p0*.98)*212,(s+p1*.98)*212
            if r0>212: continue
            for z in range(6): e0,e1=r0+(r1-r0)*z/6,r0+(r1-r0)*(z+1)/6; cv2.line(f,(int((n/2+e0*2*math.cos(A))*16),int((n/2+e0*2*math.sin(A))*16)),(int((n/2+e1*2*math.cos(A))*16),int((n/2+e1*2*math.sin(A))*16)),float(br*((z+1)/6)**1.7),2 if w_>1.25 and z>3 else 1,cv2.LINE_AA,4)
        v=(1-t)**1.25*min(1,t*7); rr=p1*206; wv=np.exp(-((r-rr)/(3.+9*t))**2)*.62+np.exp(-np.clip(rr-r,0,999)/(26+40*t))*(r<rr)*.24; tx=.72+.28*np.sin(a*37+i)*np.sin(a*13-i*.7); c=(f*.85)[...,None]*np.array([.86,.94,1.],np.float32)+(wv*tx)[...,None]*np.array([.62,.76,1.],np.float32)+(np.exp(-r/(16+60*t))*.85*(1-t)**2)[...,None]*np.array([1.,.84,.56],np.float32); save(f'wake_{i:02d}',light(down(np.clip(c*v,0,1)*(1-se(150,212,r))[...,None],2)),1,88)
for k,fn in dict(galaxy=galaxy,planets=planets,hands=hands,frame=frame,lights=lights).items():
    if do(k): fn(); print(k,'done',flush=True); M0=json.load(open(MF)) if os.path.exists(MF) else {}; M0.update(META); json.dump(M0,open(MF,'w'),indent=0,sort_keys=True)
