"""Turns the path-traced render layers into the 450 px drawables the watch face uses.
Run from the render folder (the one that holds out/ and comp.py)."""
import sys,os,json; sys.path.insert(0,os.getcwd())
from comp import *
OUT=sys.argv[1]; D=f'{OUT}/drawable-nodpi'; os.makedirs(D,exist_ok=True); META={}; N=450
fc=Face()
def unpre(a): r=a.copy(); r[...,:3]/=np.maximum(a[...,3:],1e-4); return np.clip(r,0,1)
def small(a,n=N):
    """area-accurate downsample of a premultiplied layer, plus a touch of sharpening for the small screen"""
    ch=[np.asarray(Image.fromarray(a[...,k].astype(np.float32),'F').resize((n,n),Image.LANCZOS)) for k in range(a.shape[-1])]
    return np.clip(np.stack(ch,-1),0,1)
def sharpen(a,k=.35):
    b=cv2.GaussianBlur(a[...,:3],(0,0),.8); r=a.copy(); r[...,:3]=np.clip(a[...,:3]+k*(a[...,:3]-b),0,1); return r
def save(name,a,box=None,lossy=None,pre=True):
    if box: x0,y0,x1,y1=box; a=a[y0:y1,x0:x1]
    if a.shape[-1]==4: a=unpre(a) if pre else a
    im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8))
    im.save(f'{D}/{name}.webp',**(dict(quality=lossy,method=6) if lossy else dict(lossless=True,quality=100,method=6,exact=False)))
    META[name]=dict(w=im.width,h=im.height,x=box[0] if box else 0,y=box[1] if box else 0)
def grade(a):
    """the preview's print grade, applied to one premultiplied layer"""
    if a.shape[-1]==3: return finish(a)
    u=unpre(a); g=u.copy(); l=u[...,:3].mean(-1,keepdims=True); k=np.clip(l,0,1); s=.5*(1-np.cos(np.pi*k)); s=s**1.06; t=.55*s+.45*k**1.12
    c=u[...,:3]*(t/np.maximum(l,1e-4)); m=c.mean(-1,keepdims=True); g[...,:3]=np.clip(m+(c-m)*1.12,0,1)*a[...,3:]; return g
def bbox(a,pad=2):
    ys,xs=np.where(a[...,3]>.004); return [max(0,xs.min()-pad),max(0,ys.min()-pad),min(a.shape[1],xs.max()+1+pad),min(a.shape[0],ys.max()+1+pad)]
def movement(i,rev=None):
    f=fc.idle[i].copy()
    if rev is not None: m=fc.rm; q=f[503-22:503-22+284,245-22:245-22+370]; q*=1-m; q+=hot(fc.rev[rev])*m
    full=np.zeros((S,S,3),np.float32); full[22:838,22:838]=f; full*=fc.vig; return grade(full)
# 1 movement loop: 60 frames, 2 s at 30 fps
MB=(19,19,431,431)
for i in range(60): save(f'mv_{i:02d}',sharpen(small(movement(i))),MB,lossy=93)
# 2 engine rev: 54 frames + a clear frame at each end, so the overlay is invisible at rest
mask=np.zeros((S,S,1),np.float32); mask[503:787,245:615]=fc.rm; ms=small(mask); ys,xs=np.where(ms[...,0]>.004); RB=(int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1)
clear=np.zeros((N,N,4),np.float32); save('rev_00',clear,RB)
for k in range(54):
    mix=min(1,(k+1)/3)*min(1,(54-k)/5); c=sharpen(small(movement(0,k))); al=ms*mix; a=np.dstack([c,al]); save(f'rev_{k+1:02d}',a,RB,lossy=92,pre=False)
save('rev_55',clear,RB)
# 3 static layers
save('bezel',sharpen(small(grade(fc.bez))))
dt=grade(fc.date); d=small(dt); save('date',sharpen(d),bbox(d))
# hands at 2x so they stay crisp at any angle
for n,sp in(('hour',fc.h),('minute',fc.m)):
    a=small(grade(sp),N*2); b=bbox(a); cx=N; w=max(cx-b[0],b[2]-cx); b[0],b[2]=cx-w,cx+w; b=[b[0]//2*2,b[1]//2*2,-(-b[2]//2)*2,-(-b[3]//2)*2]; save(n,a,b); META[n]['scale']=2
    dim=a.copy(); dim[...,:3]*=.62; save(n+'_aod',dim,b); META[n+'_aod']['scale']=2
    r=small(sp); al=r[...,3]; sg,op=((4.5,.62) if n=='hour' else (7,.52)); s=np.zeros_like(r); s[...,3]=cv2.GaussianBlur(al,(0,0),sg*N/S)*op; b=bbox(s); w=max(225-b[0],b[2]-225); b[0],b[2]=225-w,225+w; save(n+'_sh',s,b)
cp=np.zeros((S,S,4),np.float32); cp[387:473,387:473]=fc.cap; c=small(grade(cp)); b=bbox(c); save('cap',c,b); dim=c.copy(); dim[...,:3]*=.35; save('cap_aod',dim,b)
# needle, 2x, square about its pivot
nd=fc.nd; k=round(nd.shape[0]/3*N/S*2); nn=np.zeros(nd.shape,np.float32)+nd; k+=k%2; a=np.stack([np.asarray(Image.fromarray(nn[...,q],'F').resize((k,k),Image.LANCZOS)) for q in range(4)],-1); a=grade(np.clip(a,0,1)); save('needle',a); META['needle']['scale']=2
s=np.zeros((k//2,k//2,4),np.float32); s[...,3]=cv2.GaussianBlur(cv2.resize(a[...,3],(k//2,k//2),interpolation=cv2.INTER_AREA),(0,0),1.2)*.6; save('needle_sh',s)
# seconds comet, upper half only (pivot on the lower edge)
c=small(fc.sec); save('seconds',c,(0,0,450,225))
# glass reflection, wider than the screen so it can slide with the tilt
g2=np.zeros((450,730,4),np.float32); yy,xx=np.mgrid[0:450,0:730].astype(np.float32); g=((xx-365)*.80+(yy-225)*.60)*S/N; al=np.exp(-((g+190)/95)**2)*.050+np.exp(-((g+345)/26)**2)*.030; g2[...,:3]=al[...,None]; g2[...,3]=al; save('glare',g2)
# icons
for n in('steps','battery'):
    k=16; im=Image.new('L',(24*k,24*k)); d=ImageDraw.Draw(im); q=k*N/S*2*.96; c0=12*k
    if n=='battery': d.polygon([(c0+x*q,c0+y*q) for x,y in[(2,-10),(-6,2),(-1,2),(-2,10),(6,-2),(1,-2)]],fill=255)
    else:
        for sx,sy in((-4.5,2.5),(4.5,-2.5)):
            for ax,ay,rx,ry in((0,-3,3.1,4.6),(0,5,2.3,2.5)): d.ellipse([c0+(sx+ax-rx)*q,c0+(sy+ay-ry)*q,c0+(sx+ax+rx)*q,c0+(sy+ay+ry)*q],fill=255)
    al=np.asarray(im.resize((24,24),Image.LANCZOS)).astype(np.float32)/255; a=np.dstack([np.full_like(al,150/255),np.full_like(al,190/255),np.ones_like(al),al]); save('ic_'+n,a,pre=False); META['ic_'+n]['scale']=2
# 4 always-on image (hands are separate)
ao=small(finish(fc.aod*fc.disc)); ao=np.clip((ao-.012)/.988,0,1); save('aod',ao)
json.dump(META,open(f'{OUT}/../tools/assets.json','w'),indent=1,default=int)
tot=sum(v['w']*v['h']*4 for v in META.values()); print('assets',len(META),'decoded MB',round(tot/1048576,1)); print({k:v for k,v in META.items() if not k[:3] in('mv_','rev')}); print('rev box',RB)
