"""Draws the pictures of the face from the finished film. The dial is 480 points wide; on it the middle is nought, the rim is one and y goes down.
  make_art.py WORK still          marks, hands, the night in its four lights, the quiet picture
  make_art.py WORK frames K N     every Nth picture of the film from number K, into WORK/frames
  make_art.py WORK film           puts them together in one moving picture
WORK holds 720 point pictures with 16 bits: f720/ (the film, 48 a second), end720/ (its last flash, seen from where the resting scene is seen), lit/ (the resting scene in four lights) and quiet720.png (the outlines of the hammer)."""
import os,sys,json; import numpy as np,cv2; from PIL import Image; from scipy.ndimage import gaussian_filter as GF
W,what=sys.argv[1],sys.argv[2]; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D=f'{R}/res/drawable-nodpi'; N=480; S=348; cv2.setNumThreads(1)
TAP,OUT,HOV,GO,CATCH,BOLT,END=3.6,4.55,5.5,6.35,8.,10.75,13.6; LEAVE,AWAY,BACK,HOME=TAP+.02,.80,END+.42,.95; REST,LAST=170,719
BLUE=np.array([.36,.60,1.])
def soft(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def read(p): return cv2.imread(p,-1)[...,::-1].astype(np.float64)/65535
class Grid:
    """a square of n points whose half width is one"""
    def __init__(s,n): y,x=np.mgrid[0:n,0:n]; s.n=n; s.x=(x+.5)/n*2-1; s.y=(y+.5)/n*2-1; s.r=np.hypot(s.x,s.y); s.p=2/n
    def fill(s,d): return soft(.85,-.85,d/s.p)
def rim(r): return (1-soft(.945,.985,r))*(1-.6*soft(.68,.97,r))
def cold(r): return rim(r)[...,None]**(1.60,1.16,.86)      # the same through blue, like the night behind it
def sink(i,r):
    """towards the edge the picture sinks into black; what is very bright holds out longer"""
    i=np.clip(i,0,1); hi=soft(.55,.95,i.min(-1)); return i*((1-soft(.945,.985,r))*(1-.60*soft(.68,.97,r)*(1-.55*hi)))[...,None]**(1.60,1.16,.86)
def crisp(i,s,k): return np.clip(i+(i-cv2.GaussianBlur(i,(0,0),s))*k,0,1)
# ---- where the numbers stand while the film runs. Before and after, the film itself covers this place with a piece of the resting scene and the mark for six
PY,PW,PH,PE=.850,.152,.058,.022
def plate(g,wide=0.,edge=PE): d=np.hypot(np.maximum(np.abs(g.x)-PW-wide,0),np.maximum(np.abs(g.y-PY)-PH-wide,0)); return 1-soft(0,edge,d)
def inner(g,a,b):
    """the same place, drawn in: full until a inside its border, gone at b inside it"""
    return 1-soft(-a,-b,np.maximum(np.abs(g.x)-PW,np.abs(g.y-PY)-PH))
def marks(g,six):
    """light and coverage of the marks. six: only the one at six o'clock, or all the others"""
    an=np.arctan2(g.x,-g.y)%(2*np.pi); hour=np.round(an/(np.pi/6)); dh=np.abs(an-hour*np.pi/6)*g.r; dm=np.abs(an-np.round(an/(np.pi/30))*np.pi/30)*g.r; q=hour%3==0; mine=(hour==6)==six; px=g.p*200
    big=np.maximum(dh-.0062*np.where(q,1.25,1),np.maximum(.845-.035*q-g.r,g.r-.935)); big=np.where(mine,big,1.); sh=GF(g.fill(big),3*.0025/g.p)*.45; a=g.fill(big); v=(an-hour*np.pi/6)*g.r; c=(.58+.30*np.clip(-v*np.cos(hour*np.pi/6)/.00275,-1,1))[...,None]*np.array([.90,.95,1.])*a[...,None]; al=1-(1-sh)*(1-a)
    if not six: k=g.fill(np.maximum(dm-.0016,np.maximum(.915-g.r,g.r-.935)))*.75*(np.abs(dh)>.02); c=c*(1-k[...,None])+np.array([.62,.70,.80])*k[...,None]; al=1-(1-al)*(1-k)
    return c*cold(g.r),al
# ---- pictures of the face that do not move
META={}
def keep(name,c,al,x=0,y=0,w=None,h=None,near=False,q=92):
    """c: light already multiplied by its coverage"""
    a=np.clip(al,0,1); o=np.where(a[...,None]>1/510,c/np.maximum(a,1/510)[...,None],0); p=(np.clip(np.dstack([o,a]),0,1)*255+.5).astype(np.uint8); im=Image.fromarray(p if a.min()<1 else p[...,:3]); im.save(f'{D}/{name}.webp',lossless=near,quality=100 if near else q,method=6,exact=True); META[name]=dict(x=x,y=y,w=w or im.width,h=h or im.height); print(name,im.size,os.path.getsize(f'{D}/{name}.webp'))
HANDS=dict(hour=(-.10,.50,.021,.012),minute=(-.12,.765,.0155,.007),second=(-.17,.765,.0032,.0016)); CORE=dict(hour=(.30,.47,.0028),minute=(.48,.735,.0022))
def strip(name,pad,z=2):
    """a hand that points up, z times as fine as the dial; returns its box on the dial and the places in it"""
    r0,r1,w0,w1=HANDS[name]; U=N/2; hw=int(np.ceil((max(w0,w1)+pad)*U)); top=int(np.ceil((r1+pad)*U)); bot=int(np.ceil((-r0+pad)*U)); y,x=np.mgrid[0:(top+bot)*z,0:2*hw*z]; v=((x+.5)/z-hw)/U; u=(top-(y+.5)/z)/U; q=np.clip((u-r0)/(r1-r0),0,1); w=w0+(w1-w0)*q; return (240-hw,240-top,2*hw,top+bot),u,v,w,np.maximum(np.abs(v)-w,np.maximum(r0-u,u-r1)),1/U/z
def stills():
    os.makedirs(D,exist_ok=True); g=Grid(N); G7=Grid(720); dn=lambda i:cv2.resize(i,(N,N),interpolation=cv2.INTER_AREA); base=None
    for n,s in (('night','lit_0'),('left','lit_l'),('right','lit_r'),('rune','lit_p')):
        i=crisp(dn(sink(crisp(read(f'{W}/lit/{s}.png'),1.0,.35),G7.r)),.8,.35)
        if n=='night': base=i; keep(n,i,np.ones((N,N)),q=95); continue
        off=1-plate(g,.02,.09)      # no light where the film covers the numbers: it would show the edge of that piece
        if n!='rune': off=off*(1-soft(.93,.975,g.r)); keep(n,i*off[...,None],off,q=88)
        else: d=GF(np.abs(i-base).max(-1),2.); m=soft(.012,.05,GF(d,3))*off; ys,xs=np.nonzero(m>.01); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1; k=(slice(y0,y1),slice(x0,x1)); keep(n,(i*m[...,None])[k],m[k],int(x0),int(y0),q=90)
    c,a=marks(Grid(N*2),False); c=cv2.resize(c,(N,N),interpolation=cv2.INTER_AREA); a=cv2.resize(a,(N,N),interpolation=cv2.INTER_AREA); keep('marks',c,a,near=True)
    # black behind the numbers, so the night does not shine through the film there. At rest the film hides it
    x0,y0=240-40,round(240+240*PY)-18; k=(slice(y0,y0+36),slice(x0,x0+80)); keep('shade',np.zeros((36,80,3)),inner(g,.004,0)[k],x0,y0,near=True)
    for n in ('hour','minute'):
        box,u,v,w,d,p=strip(n,.05); al=soft(.85,-.85,d/p); dim=cold(u)
        for side,sg in (('a',1),('b',-1)):      # bright on one side or on the other; the face mixes the two for the way the hand points
            lit=.5-.5*sg*np.clip(v/.0036,-1,1); c=((.34+.58*lit+.05*np.sin(v/w*9))[...,None])*np.array([.90,.95,1.]); e=np.maximum(np.abs(v)-CORE[n][2],np.maximum(CORE[n][0]-u,u-CORE[n][1])); k=soft(.85,-.85,e/p)[...,None]; c=c*(1-k)+np.array([.62,.82,1.])*k; gl=np.exp(-np.maximum(e,0)/.012)*.16; c=(c*al[...,None]+gl[...,None]*BLUE)*dim; keep(f'{n}_{side}',c,al+(1-al)*gl,*box,near=True)
        keep(f'{n}_shadow',np.zeros(d.shape+(3,)),soft(.016,-.012,d)*.50,*box,near=True)
    box,u,v,w,d,p=strip('second',.03); al=soft(.85,-.85,d/p); keep('second',np.array([.55,.78,1.])*al[...,None]*cold(u),al,*box,near=True); keep('second_shadow',np.zeros(d.shape+(3,)),soft(.010,-.008,d)*.35,*box,near=True)
    y,x=np.mgrid[0:48,0:48]; x=(x+.5-24)/480; y=(y+.5-24)/480; r=np.hypot(x,y); p=1/480; c=(.30+.45*np.clip(.5-x*9-y*9,0,1))[...,None]*np.array([.9,.95,1]); k=soft(.85,-.85,(r-.011)/p)[...,None]; c=c*(1-k)+np.array([.06,.08,.11])*k; a=soft(.85,-.85,(r-.030)/p); keep('hub',c*a[...,None],a,228,228,24,24,near=True)
    # always-on: thin lines and nothing else
    i=dn(sinkq(read(f'{W}/quiet720.png'),G7.r)); g2=Grid(N*2); an=np.arctan2(g2.x,-g2.y)%(2*np.pi); hr=np.round(an/(np.pi/6)); dh=np.abs(an-hr*np.pi/6)*g2.r; m=g2.fill(np.maximum(dh-.0036,np.maximum(.875-.03*(hr%3==0)-g2.r,g2.r-.935)))*(1-.45*soft(.68,.97,g2.r)); m=cv2.resize(m,(N,N),interpolation=cv2.INTER_AREA); i=i*(1-m[...,None])+np.array([.50,.58,.68])*m[...,None]; keep('quiet',i,np.ones((N,N)),near=True)
    for n in ('hour','minute'):
        box,u,v,w,d,p=strip(n,.03); d=np.maximum(d,.06-u); l=soft(.6,-.6,(np.abs(d+.0045)-.0042)/p); a=soft(.85,-.85,(d-.012)/p); keep(f'{n}_quiet',np.array([.68,.76,.86])*(l*(1-.35*soft(.68,.97,u)))[...,None],a,*box,near=True)
    l=soft(.6,-.6,(np.abs(r-.032)-.0042)/p); keep('hub_quiet',np.array([.68,.76,.86])*l[...,None],soft(.85,-.85,(r-.036)/p),228,228,24,24,near=True)
    META['film']=dict(x=0,y=0,w=N,h=N); META['plate']=dict(y=PY); json.dump(META,open(f'{R}/tools/assets.json','w'),indent=0)
def sinkq(i,r): return np.clip(i,0,1)*((1-soft(.945,.985,r))*(1-.45*soft(.68,.97,r)))[...,None]
# ---- the film: which of its pictures are used, and how long each stays. The more happens, the more pictures
def plan():
    o=[]; f=173
    for to,step in ((198,2),(219,3),(264,2),(305,4),(385,2),(419,3),(467,3),(517,3),(653,4),(LAST+1,3)):
        while f<to: o.append(f); f+=step
        f=max(f,to) if to in (219,517,653) else f
    return o
def mixed(f):
    """a picture of the film. In slow parts it also holds a little of its neighbours, which makes few pictures a second look softer"""
    rd=lambda k:read(f'{W}/f720/{k:04d}.png') if k<653 else read(f'{W}/end720/{min(k,LAST):04d}.png'); i=rd(f); t=f/48
    if HOV+.1<t<GO-.1 or 9.7<t<BOLT-.3 or t>END+.10: i=.5*i+.25*rd(f-1)+.25*rd(min(f+1,LAST))
    return i
def rough(n,seed,first=5,o=6,g=.55):
    """clouds of chance between nought and one"""
    r=np.random.RandomState(seed); i=np.zeros((n,n)); a=1.
    for k in range(o): c=first*2**k+3; i+=a*cv2.resize(r.uniform(-1,1,(c,c)),(n,n),interpolation=cv2.INTER_CUBIC); a*=g
    return np.clip(i/i.std()*.20+.5,0,1)
def front(g):
    """when each place turns to sand: from the hammer outwards, along a ragged ring"""
    a=rough(g.n,5,7); b=1-np.abs(rough(g.n,6,9)*2-1); return .84*np.hypot(g.x+.02,g.y-.06)**.9+.13*a+.07*b
def edge(f,d,wide):
    """the burning edge: bright in some places and nearly out in others, and never the same twice"""
    e=np.exp(-(d/wide)**2); k=np.roll(SPARK,(f*97%720,f*211%720),(0,1)); return e*(.10+1.35*k**2.2)
def grains(g,age,sign,col,n=2000):
    """glowing sand that the front throws off: age says for how long a grain that lies in a place has been flying"""
    r=np.random.RandomState(9 if sign>0 else 10); a=r.uniform(0,6.2832,n); d=.94*r.uniform(0,1,n)**.72; x,y=d*np.cos(a),d*np.sin(a); H=g.n/2; fr=FR[np.clip(((y+1)*H).astype(int),0,g.n-1),np.clip(((x+1)*H).astype(int),0,g.n-1)]; no=r.normal(size=(n,2)); u=r.uniform(0,1,(n,4)); ag=age(fr); L=.22+.50*u[:,0]; ok=(ag>0)&(ag<L); e=np.clip(ag,0,2)**1.5; ux,uy=x/(d+1e-6),y/(d+1e-6)
    px=x+(.34*ux-.20*sign*uy+.42)*e*(.5+u[:,1])+no[:,0]*.055*e; py=y+(.34*uy+.20*sign*ux-.16)*e*(.5+u[:,1])+no[:,1]*.055*e; b=(1-np.clip(ag/L,0,1))**1.3*np.clip(ag/.03,0,1)*(.25+.75*u[:,3]**2)*ok; X=(px+1)*H-.5; Y=(py+1)*H-.5; k=(b>0)&(X>1)&(X<g.n-3)&(Y>1)&(Y<g.n-3); X,Y,b=X[k],Y[k],b[k]; X0,Y0=X.astype(int),Y.astype(int); fx,fy=X-X0,Y-Y0; o=np.zeros((g.n,g.n))
    for i in (0,1):
        for j in (0,1): np.add.at(o,(Y0+j,X0+i),b*(fx if i else 1-fx)*(fy if j else 1-fy))
    o=GF(o,.75)*3.0; return np.minimum(o,1.2)[...,None]*np.array(col)+(GF(o,4)*1.1)[...,None]*np.array([.30,.48,.9])
def frame(f):
    """light (multiplied) and coverage of one picture, 720 points. f None: how the film lies over the face before and after"""
    g=G7; six,asix=MK; pl=np.maximum(plate(g),asix); base=NIGHT
    if f is None: return base*pl[...,None]*(1-asix[...,None])+six,pl
    t=f/48; i=sink(crisp(mixed(f),1.0,.35),g.r); E=np.zeros((720,720,3)); off=0.
    if t<LEAVE+1.9:
        q=(t-LEAVE)/AWAY*1.15; m=np.clip((q-FR)/.012,0,1); mark=1-m; ed=edge(f,FR-q-.008,.013); E+=(ed*.95)[...,None]*np.array([.74,.87,1.])+(GF(ed,2.5)*.50+GF(ed,9)*.75)[...,None]*BLUE+grains(g,lambda fr:(q-fr)*AWAY/1.15,1,(.92,.90,.84))*.75
        s=t-TAP; r=np.hypot(g.x-.02,g.y-.05); E+=((np.exp(-((r-.05-s*1.9)/.014)**2)*.45+np.exp(-((r-.03-s*1.4)/.04)**2)*.16+np.exp(-(r/.07)**2)*.7*np.exp(-s*9))*np.clip(1-s/.65,0,1)*(s>0))[...,None]*np.array([.70,.86,1.])
    elif t>END+.1:
        q=(t-BACK)/HOME*1.15; b=np.clip((q-FR)/.012,0,1); m=1-b; mark=b; ed=edge(f,FR-q-.008,.014); hot=np.exp(-np.clip(q-FR,0,9)/.14)*b*(1-soft(.90,1.09,q)); E+=(ed*1.05)[...,None]*np.array([.74,.87,1.])+(GF(ed,2.5)*.50+GF(ed,9)*.85+hot*.20)[...,None]*BLUE+grains(g,lambda fr:(fr-q)*HOME/1.15,-1,(.70,.86,1.))*.7
    else: m=np.ones((720,720)); mark=np.zeros((720,720))
    E*=rim(g.r)[...,None]; a=m+(1-m)*pl; c=i*m[...,None]+base*((1-m)*pl)[...,None]; c=c*(1-(asix*mark)[...,None])+six*mark[...,None]; dc=float(soft(OUT+.2,OUT+.9,t)*(1-soft(END-.45,END-.1,t))); c=c+E; e=np.clip(E.max(-1),0,1); a=a+(1-a)*e
    if dc>0: sh=np.exp(-((g.x/.25)**2+((g.y-PY)/.12)**2)**1.3); k=dc*inner(g,.016,.005); c=c*(1-.38*dc*sh)[...,None]; a=a*(1-k*(1-np.clip(c.max(-1),.25,.5))); c=np.minimum(c,a[...,None])      # as dark as it is there, the film keeps its colour although most of it is taken away
    return np.clip(c,0,1),np.clip(a,0,1)
def small(c,a):
    c=cv2.resize(c,(S,S),interpolation=cv2.INTER_AREA); a=cv2.resize(a,(S,S),interpolation=cv2.INTER_AREA); c=np.clip(c+(c-cv2.GaussianBlur(c,(0,0),.8))*.40*(a>.995)[...,None],0,1); o=np.where(a[...,None]>1/510,c/np.maximum(a,1/510)[...,None],0); return (np.clip(np.dstack([o,a]),0,1)*255+.5).astype(np.uint8)
if what=='still': stills()
if what=='frames':
    G7=Grid(720); FR=front(G7); SPARK=rough(720,7,24,4); MK=marks(Grid(1440),True); MK=tuple(cv2.resize(x,(720,720),interpolation=cv2.INTER_AREA) for x in MK); NIGHT=sink(crisp(read(f'{W}/lit/lit_0.png'),1.0,.35),G7.r); os.makedirs(f'{W}/frames',exist_ok=True); k,n=int(sys.argv[3]),int(sys.argv[4]); only=[int(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else None
    for f in ([0]+plan())[k::n]:
        o=f'{W}/frames/{f:04d}.png'
        if (only and f not in only) or (not only and os.path.exists(o)): continue
        Image.fromarray(small(*frame(f or None))).save(o)
if what=='film':
    P=plan(); L=[0]+P+[0]; at=[0]+[round((f-173)/48*1000)+24 for f in P]+[round((LAST+1-173)/48*1000)+24]; du=[b-a for a,b in zip(at[:-1],at[1:])]+[60]; im=[Image.open(f'{W}/frames/{f:04d}.png') for f in L]; [i.load() for i in im]; im[0]=im[0].copy(); [im[0].putpixel(c,(0,0,0,1)) for c in ((0,0),(S-1,S-1))]; q=int(sys.argv[3]) if len(sys.argv)>3 else 92      # the two corner points, which nobody sees, make the first picture as large as all others
    im[0].save(f'{D}/film.webp',save_all=True,append_images=im[1:],duration=du,loop=1,quality=q,alpha_quality=90,method=4,kmin=0,kmax=1,minimize_size=False,allow_mixed=False,exact=True,background=(0,0,0,0)); im[0].save(f'{D}/film_still.webp',quality=92,method=6,exact=True)
    print(len(L),'pictures',sum(du),'ms; in memory',round(len(L)*S*S*4/2**20,1),'MB; file',round(os.path.getsize(f'{D}/film.webp')/2**20,2),'MB'); print(min(du),max(du))
