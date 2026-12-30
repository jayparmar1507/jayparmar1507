"""Turns the path-traced render layers into the drawables the watch face uses.
Run from the render folder (the one that holds out/ and ecomp.py):  python make_assets.py PROJECT_DIR"""
import sys,os,json; sys.path.insert(0,os.getcwd())
from ecomp import *
P=sys.argv[1]; D=f'{P}/res/drawable-nodpi'; os.makedirs(D,exist_ok=True); META={}; N=450; Q=N/S; u=N/17.4; c0=N/2
d=Dial()
def area(a,n): return cv2.resize(a.astype(np.float32),(n,n),interpolation=cv2.INTER_AREA)
def small(a,n=N): return np.stack([np.asarray(Image.fromarray(a[...,k].astype(np.float32),'F').resize((n,n),Image.LANCZOS)) for k in range(a.shape[-1])],-1)
def sharp(a,k,s=.8):
    """sharpen brightness only, so the hue never moves"""
    l=a[...,:3].max(-1); g=np.clip(l+k*(l-cv2.GaussianBlur(l,(0,0),s)),0,1)/np.maximum(l,1e-4); r=a.copy(); r[...,:3]=a[...,:3]*np.where(l>1e-4,g,1)[...,None]
    if a.shape[-1]==4: r[...,:3]=np.minimum(r[...,:3],a[...,3:])
    return r
def save(name,a,box=None,scale=1,lossy=None):
    """a: premultiplied rgba or rgb in display space; box in pixels of a"""
    x0,y0,x1,y1=box or (0,0,a.shape[1],a.shape[0]); a=a[y0:y1,x0:x1]
    if a.shape[-1]==4: a=a.copy(); a[...,:3]=np.minimum(a[...,:3]/np.maximum(a[...,3:],1e-4),1)
    im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)); im.save(f'{D}/{name}.webp',**(dict(quality=lossy,method=6,alpha_quality=100,use_sharp_yuv=True) if lossy else dict(lossless=True,quality=100,method=6)))
    META[name]=dict(w=im.width,h=im.height,x=x0,y=y0,scale=scale)
def bbox(al,thr=.004,pad=1,even=False):
    ys,xs=np.where(al>thr); b=[max(0,xs.min()-pad),max(0,ys.min()-pad),min(al.shape[1],xs.max()+1+pad),min(al.shape[0],ys.max()+1+pad)]
    return [int(v) for v in ([b[0]//2*2,b[1]//2*2,-(-b[2]//2)*2,-(-b[3]//2)*2] if even else b)]
def over(base,target):
    """smallest premultiplied layer that turns base into target"""
    al=np.clip(((target-base)/np.maximum(1-base,1e-3)).max(-1,keepdims=True),0,1); return np.dstack([np.clip(target-base*(1-al),0,al),al])
def glow(x,n): # the preview's bloom at any size
    h=np.clip(x-1,0,6); k=n/S; return x+.10*(.6*cv2.GaussianBlur(h,(0,0),6*k)+.4*cv2.GaussianBlur(h,(0,0),24*k))
def grid(n): y,x=np.mgrid[0:n,0:n].astype(np.float32)+.5-n/2; k=n/17.4; return np.hypot(x,y)/k,np.degrees(np.arctan2(x,-y))%360,x,y
only=set(sys.argv[2:]); do=lambda k: not only or k in only
# ---- 1 dial, twice the screen size so it stays sharp while the reflections turn
n2=2*N; r2,th2,x2,y2=grid(n2); hold=((.46+.54*ss(1.5,5.2,r2))*(1-ss(6.5,7.72,r2)))[...,None]
A=area(ex('XA_dial')[...,:3],n2)*hold; Co=area(ex('XC_dial')[...,:3],n2)
def corona(A,ray=1.):
    l=A.mean(-1); tex=np.clip(l/np.maximum(cv2.GaussianBlur(l,(0,0),7*n2/S),1e-4),0,2.4); z=r2-1.66
    g=np.where(r2>1.60,np.exp(-np.clip(z,0,9)/.62)*.55*ray+np.exp(-np.clip(z,0,9)/1.7)*.10*ray,0)*(.35+.65*tex); return g[...,None]*np.array([.05,.27,1.],np.float32)
RAY=1.12; lin=A+Co*.86+corona(A,RAY)
if do('dial'):
    t=sharp(tone(glow(lin,n2)),float(os.environ.get('DS','.55')),1.1); b=round(N-7.76*2*u); b-=b%2; save('dial',t,(b,b,n2-b,n2-b),2)
# mean dial over every rotation, the base for light that travels round it
Am=np.zeros_like(A)
for k in range(0,120,4): Am+=rotc(A,k*3,cv2.INTER_LINEAR)/30
Lm=Am+Co*.86+corona(Am,RAY); Tm=tone(glow(Lm,n2)); fade=(1-ss(6.5,7.72,r2))[...,None]
if do('patch'):
    L=[]
    for k in range(15):
        B=area(ex(f'XB_{k:02d}')[...,:3],n2); L.append(over(Tm,tone(glow(Lm+np.maximum(B,0)*fade,n2))))
    m=np.max([l[...,3] for l in L],0); b=bbox(m,.012,2,True); print('patch box',b)
    for k,l in enumerate(L): l=np.where(l[...,3:]>.008,l,0); save(f'spark_{k:02d}',l,b,2,lossy=94)
# ---- 2 light rays turning slowly round the corona: soft shade between the rays, so the facets stay crisp
if do('rays'):
    n=N//2; r,th,_,_=grid(n); f=np.exp(-np.clip(r-1.66,0,9)/1.5)*(1-ss(3.6,4.6,r))*ss(1.78,2.3,r)
    for nm,k,amp,tw in(('rays_a',7,.16,46.),('rays_b',13,.12,-63.)):
        a=amp*f*(.5-.5*np.sin(np.radians(k*th+tw*r))); im=np.zeros((n,n,4),np.float32); im[...,3]=a; b=bbox(a,.004,1); save(nm,im,b,.5)
# ---- 3 fixed parts, their shadows on the dial and the true black surround
M=d.M; base=d.Ad+d.Cd*.86; T=lambda x:tone(x)
lum=lambda a:cv2.GaussianBlur(a.mean(-1),(0,0),2.5)
shadow=np.clip(lum(T(d.Ad*d.sh+d.Cd*.86*d.shc))/np.maximum(lum(T(base)),.02),0,1); shadow=np.where(lum(T(base))<.03,1-(1-shadow)*lum(T(base))/.03,shadow)[...,None]
fu0=(d.Af+d.Cf)*d.keep; rail=np.zeros((S,S,3),np.float32); d.gauges(rail,0,0); fu0=fu0+rail
def furn(fu):
    al=1-(1-M)*shadow; c=T(fu)*M; h=np.clip(bloom(fu*M)-fu*M,0,None)*d.out; g=T(h); ga=g.max(-1,keepdims=True); return np.dstack([c+g*(1-M),1-(1-al)*(1-ga)])
O=furn(fu0)
if do('parts'):
    a=small(O); a[...,3]=np.clip(a[...,3],0,1); a[...,:3]=np.clip(a[...,:3],0,a[...,3:]); save('parts',sharp(a,.30))
# ---- 4 the same parts lit by the passing seconds light, shown through a soft wedge that turns with the hand
if do('lit'):
    Ms=np.clip(small(M),0,1); k450=lambda a:np.clip(small(a),0,None); f0=k450(fu0); T0=T(f0); r,th,_,_=grid(N); R=np.zeros((60,N,N),np.float32); col=np.zeros((N,N,3),np.float32); wt=np.zeros((N,N,1),np.float32)
    for j in range(60):
        dg=j*6; dd=np.abs((d.th-dg+180)%360-180); lit=np.exp(-(dd/3.2)**2)[...,None]*d.stone+.35*np.exp(-(np.where((dg-d.th)%360<180,(dg-d.th)%360,999)/14.))[...,None]*d.stone
        t1=T(f0+k450((d.F[j]+d.Af*lit*2.6)*d.keep)); o=over(T0,t1); R[j]=o[...,3]; w=o[...,3:]**2; col+=o[...,:3]/np.maximum(o[...,3:],1e-4)*w; wt+=w
    col=np.where(wt>1e-6,col/np.maximum(wt,1e-6),1); dl=np.stack([(th-j*6+180)%360-180 for j in range(60)]); W=[5,7,10,14,20,30,45,70]; best=np.full(18,-1.); prof=np.zeros(18)
    use=Ms[...,0]>.3; E=np.zeros((len(W),18)); rb=np.clip((r*2).astype(int),0,17)
    for i,w in enumerate(W):
        g=np.exp(-(np.abs(dl)/w)**1.6); I=np.clip((R*g).sum(0)/(g*g).sum(0),0,1); e=((R-I*g)**2).sum(0)*use; E[i]=np.bincount(rb.ravel(),e.ravel(),18)
    wr=np.array([W[i] for i in E.argmin(0)],float); wr=np.convolve(np.pad(np.log(wr),1,'edge'),[.25,.5,.25],'valid'); print('wedge half-width by radius',np.exp(wr).round(1)); wi=np.exp(np.interp(r*2-.5,np.arange(18),wr))
    g=np.exp(-(np.abs(dl)/wi)**1.6); I=np.clip((R*g).sum(0)/(g*g).sum(0),0,1)*np.clip(Ms[...,0]*1.0,0,1); print('lit parts rms error',float(np.sqrt((((R-np.clip(I,0,1)*g)*Ms[...,0])**2).mean())),'rms light',float(np.sqrt(((R*Ms[...,0])**2).mean())))
    im=np.dstack([col*I[...,None],I]); save('parts_lit',im)
    n=N//2; r,th,_,_=grid(n); wi=np.exp(np.interp(r*2-.5,np.arange(18),wr)); a=np.exp(-(np.abs((th+180)%360-180)/wi)**1.6); im=np.dstack([a,a,a,a]); save('wedge',im,None,.5)
# ---- 5 wake-up: a ring of light runs out from the centre across the facets
if do('wave'):
    lm=area(lin,N); tm=T(lm); r,th,_,_=grid(N); fr=[]
    for k in range(14):
        e=(k+.5)/14; R0=1.2+7.6*(1-(1-e)**1.7); g=np.exp(-((r-R0)/(.55+.45*e))**2)*math.sin(math.pi*min(1,e*1.02))**.7*(1-ss(6.3,7.5,r))*(r>1.55); fr.append(over(tm,T(lm*(1+1.9*g[...,None]*np.clip(lm.max(-1,keepdims=True)/(cv2.GaussianBlur(lm.max(-1),(0,0),5)[...,None]+.02),0,2.2)**1.5))))
    b=bbox(np.max([f[...,3] for f in fr],0),.01,1); z=np.zeros((N,N,4),np.float32)
    for k,f in enumerate([z]+fr+[z]): save(f'wave_{k:02d}',np.where(f[...,3:]>.008,f,0),b,lossy=90)
# ---- 6 moon: one disc per day of the cycle, and the month run-through on tap
mcy=c0+4.72*u*.991; mr=1.30*u*.985
def moon(p,box):
    m=d.getmoon(p%1); k=4; q=2*mr/240*k; x0=c0-box/2; y0=round(mcy)-box/2; a=cv2.warpAffine(m,np.float32([[q,0,(c0-mr-x0)*k],[0,q,(mcy-mr-y0)*k]]),(box*k,box*k),flags=cv2.INTER_AREA); a=cv2.resize(a,(box,box),interpolation=cv2.INTER_AREA); al=np.clip(a[...,3:],0,1)
    return sharp(np.dstack([T(a[...,:3]*1.05/np.maximum(al,1e-3))*al,al]),.45)
if do('moon'):
    for k in range(29): save(f'moon_{k:02d}',moon((k+.5)/29.53,70)); META[f'moon_{k:02d}'].update(x=int(c0-35),y=int(round(mcy)-35))
    nf=54; bx=112
    for k in range(nf):
        f=min(1,k/4)*min(1,(nf-1-k)/5); e=k/(nf-1); save(f'month_{k:02d}',moon(e*.999,bx)*f,lossy=92); META[f'month_{k:02d}'].update(x=int(c0-bx/2),y=int(round(mcy)-bx/2))
# ---- 7 hands at twice the size, and their shadows
if do('hands'):
    for n_,sg,op in(('hour',4,.62),('min',6,.55),('sec',6,.40)):
        h=area(np.maximum(d.H[n_],0),n2); al=np.clip(h[...,3:],0,1); lx=h[...,:3]
        G=np.zeros_like(lx); rim=(1-ss(6.2,8.3,r2))
        if n_=='sec': e=np.hypot(x2,y2+6.93*1.026*2*u)/(2*Q); G=((np.exp(-(e/5.0)**2)*3.2+np.exp(-(e/15)**2)*.55*rim+np.exp(-e/34)*.07*rim*(1-ss(40,110,e)))[...,None]*np.array([.42,.68,1.])).astype(np.float32)
        c=T(lx/np.maximum(al,1e-3))*al; hl=(np.clip(glow(lx,n2)-lx,0,None)*rim[...,None]+G)*(1-ss(8.46,8.64,r2))[...,None]; g=T(hl); k=ss(.02,.3,G.max(-1,keepdims=True)); im=np.dstack([np.clip((c+g*(1-c))*(1-k)+T(lx*.8+hl*.62)*k,0,1),1-(1-al)*(1-g.max(-1,keepdims=True))]); im=sharp(im,.25); im[...,:3]=np.minimum(im[...,:3],im[...,3:])
        b=bbox(im[...,3],.006,2,True); w=max(N-b[0],b[2]-N); save(n_,im,[N-w,b[1],N+w,b[3]],2,lossy=None)
        s1=area(al,N); s1=s1[...,None] if s1.ndim==2 else s1; sh=np.zeros((N,N,4),np.float32); sh[...,3]=1-(1-cv2.GaussianBlur(s1[...,0],(0,0),sg*Q)*op)**.55;      # the shade factor after the film curve
        b=bbox(sh[...,3],.006,1); w=max(225-b[0],b[2]-225); save(n_+'_sh',sh,[225-w,b[1],225+w,b[3]])
        if n_!='sec': dim=np.dstack([T(lx*.26/np.maximum(al,1e-3))*al,al]); dim=sharp(dim,.25); dim[...,:3]=np.minimum(dim[...,:3],dim[...,3:]); b=bbox(dim[...,3],.006,2,True); w=max(N-b[0],b[2]-N); save(n_+'_aod',dim,[N-w,b[1],N+w,b[3]],2)
# ---- 8 always-on picture without moon and hands
if do('aod'):
    five=np.exp(-((np.abs((d.th+15)%30-15))/2.2)**6)[...,None]; f=d.Lf*M*.42+d.Af*M*d.stone*five*.22; e=np.exp(-((d.r/U-1.665)/.030)**2)*.30+np.exp(-np.maximum(d.r/U-1.665,0)/.22)*(d.r/U>1.6)*.045; f=(f+e[...,None]*np.array([.12,.42,1.])*(1-M*.6)).astype(np.float32)
    t=np.clip(small(T(f)*d.out),0,1); t=sharp(t,.35); t=np.clip((t-.012)/.988,0,1); save('aod',t)
import fcntl      # parts can be made in parallel, so merge into the shared list under a lock
with open(f'{P}/tools/assets.json','a+') as h:
    fcntl.flock(h,fcntl.LOCK_EX); h.seek(0); old=json.loads(h.read() or '{}'); old.update(META); META=old; h.truncate(0); h.write(json.dumps(META,indent=1,default=int))
tot=sum(v['w']*v['h']*4 for v in META.values())/1048576; print('assets',len(META),'decoded MB',round(tot,1),'files KB',sum(os.path.getsize(f'{D}/{k}.webp') for k in META)//1024); print({k:v for k,v in META.items() if not k[-2:].isdigit() or k.endswith('_00')})
