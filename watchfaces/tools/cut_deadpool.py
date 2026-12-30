# Run in a work folder holding src.jpg (faces/deadpool/source), with a site/ folder to write into.
import cv2, numpy as np, json
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
im0=cv2.imread('src.jpg'); K=3
den=cv2.bilateralFilter(im0,5,14,3)
im=cv2.resize(den,None,fx=K,fy=K,interpolation=cv2.INTER_LANCZOS4)
bl=cv2.GaussianBlur(im,(0,0),2.2); im=cv2.addWeighted(im,1.55,bl,-.55,0)
H,W=im.shape[:2]
low=lambda P:np.array([[x/2.4*K,(y/2.4+540)*K] for x,y in P],np.int32)
mid=lambda P:np.array([[x/2.4*K,(y/2.4+260)*K] for x,y in P],np.int32)
# background flood
ff=im.copy(); m=np.zeros((H+2,W+2),np.uint8)
for s in [(3,3),(W-4,3),(3,H//2),(W-4,H//2)]:
    cv2.floodFill(ff,m,s,(0,0,0),(9,)*3,(9,)*3,4|(255<<8)|cv2.FLOODFILL_MASK_ONLY|cv2.FLOODFILL_FIXED_RANGE)
fg=255-m[1:-1,1:-1]; fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
def poly(P):
    a=np.zeros((H,W),np.uint8); cv2.fillPoly(a,[P],255); return a
chin=[(440,0),(470,35),(560,65),(650,78),(750,83),(850,76),(930,58),(1000,25),(1028,0)]
hp=np.vstack([[[0,0],[0,545*K]],low([(400,5)]+chin+[(1060,5)]),[[W,545*K],[W,0]]]).astype(np.int32)
head=cv2.bitwise_and(fg,poly(hp))
# head rows -> silhouette
ys=np.arange(H); xl=np.full(H,np.nan); xr=xl.copy()
for y in ys:
    r=np.where(head[y]>0)[0]
    if len(r)>4: xl[y],xr[y]=r[0]+2,r[-1]-2
ok=np.where(~np.isnan(xl))[0]; y0,y1=ok[0],ok[-1]
print('head',y0/K,y1/K,np.nanmin(xl)/K,np.nanmax(xr)/K)
# sockets: remove whites + squint fold
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
L=mid([(320,300),(335,240),(385,218),(440,222),(530,285),(600,360),(626,425),(612,490),(560,525),(490,528),(410,492),(345,425),(315,360)])
R=mid([(812,400),(850,325),(930,268),(1020,222),(1090,222),(1145,265),(1155,340),(1128,420),(1085,455),(1050,510),(960,530),(890,515),(835,470)])
hole=cv2.bitwise_or(poly(L),poly(R))
def laplace(img,mask,it=6):
    f=img.astype(np.float32).copy(); mk=mask>0
    ysz,xsz=np.where(mk); a,b,c,d=ysz.min()-3,ysz.max()+4,xsz.min()-3,xsz.max()+4
    a=max(a,1);c=max(c,1)
    sub=f[a:b,c:d]; sm=mk[a:b,c:d]
    idx=-np.ones(sm.shape,int); idx[sm]=np.arange(sm.sum()); n=sm.sum()
    yy,xx=np.where(sm); rows=[];cols=[];vals=[];rhs=np.zeros((n,3))
    rows.append(np.arange(n));cols.append(np.arange(n));cnt=np.zeros(n)
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
        Y,X=yy+dy,xx+dx; inb=(Y>=0)&(X>=0)&(Y<sm.shape[0])&(X<sm.shape[1]); Y2,X2=np.clip(Y,0,sm.shape[0]-1),np.clip(X,0,sm.shape[1]-1)
        cnt+=inb; u=inb&sm[Y2,X2]; k=np.where(u)[0]
        rows.append(k);cols.append(idx[Y2[k],X2[k]]);vals.append(-np.ones(len(k)))
        k=np.where(inb&~sm[Y2,X2])[0]; rhs[k]+=sub[Y2[k],X2[k]]
    A=coo_matrix((np.concatenate([cnt]+vals),(np.concatenate(rows),np.concatenate(cols))),shape=(n,n)).tocsc()
    for ch in range(3): sub[...,ch][sm]=spsolve(A,rhs[:,ch])
    return np.clip(f,0,255).astype(np.uint8)
small=lambda a,f=3:cv2.resize(a,None,fx=1/f,fy=1/f,interpolation=cv2.INTER_AREA)
def lap_fast(img,mask):
    s=laplace(small(img),(small(mask)>0).astype(np.uint8)*255)
    up=cv2.resize(s,(img.shape[1],img.shape[0]),interpolation=cv2.INTER_CUBIC)
    a=cv2.GaussianBlur(mask,(0,0),2.5).astype(np.float32)[...,None]/255
    a=np.maximum(a,(mask>0)[...,None])
    return (img*(1-a)+up*a).astype(np.uint8)
def bleed(img,mask,e=9):
    er=cv2.erode(mask,np.ones((e,e),np.uint8))
    from scipy.ndimage import distance_transform_edt as edt
    _,i=edt(er==0,return_indices=True); return img[i[0],i[1]]
front=lap_fast(im,hole); front=bleed(front,head,19)
# back: plain red shell
_sp=np.zeros((H,W),np.uint8);cv2.circle(_sp,(236*K,102*K),6*K,255,-1);front=lap_fast(front,_sp)
dark=((front.max(axis=2)<120)).astype(np.uint8)*255
dark[(cv2.erode(head,np.ones((9,9),np.uint8))==0)]=0
dk=cv2.dilate(dark,np.ones((19,19),np.uint8))
inn=(cv2.erode(head,np.ones((25,25),np.uint8))>0)&(dk==0)&(front[...,2]>150)
rowc=np.zeros((H,3)); last=None
for y in range(H):
    q=np.where(inn[y])[0]
    if len(q)>10:
        e=np.concatenate([q[:40],q[-40:]]); last=np.median(front[y,e],axis=0)
    rowc[y]=last if last is not None else (45,45,215)
f0=np.where(inn.any(axis=1))[0][0]; rowc[:f0]=rowc[f0]
rowc=gaussian_filter1d(rowc,60,axis=0); back=np.repeat(rowc[:,None,:],W,axis=1).astype(np.uint8)
from scipy.ndimage import distance_transform_edt as _edt
_d=_edt(head>0)/K;_a=np.clip(1-(_d-4)/9,0,1);_a=_a*_a*(3-2*_a);_dk=cv2.GaussianBlur(cv2.dilate(dark,np.ones((5,5),np.uint8)),(0,0),2)/255.
_dk[(_d<6)]*=0
_a=(_a*(1-_dk))[...,None];front=(front*(1-_a)+back*_a).astype(np.uint8)
_x=(np.arange(W)/K-312)*1024/464;_w=np.exp(-(_x/7.)**4)[None,:,None];_h=np.exp(-((_x-13)/6.)**2)[None,:,None]
back=np.clip(back*(1-_w)+np.array([28,26,26])*_w+_h*22,0,255).astype(np.uint8)
# crop square-ish frame for head textures
X0,X1,Y0,Y1=70,534,62,582
crop=lambda a:cv2.resize(a[Y0*K:Y1*K,X0*K:X1*K],(1024,1024),interpolation=cv2.INTER_AREA)
cv2.imwrite('site/head_front.webp',crop(front),[cv2.IMWRITE_WEBP_QUALITY,93]); cv2.imwrite('site/head_back.webp',crop(back),[cv2.IMWRITE_WEBP_QUALITY,88])
cv2.imwrite('dbg_front.png',crop(front)); cv2.imwrite('dbg_back.png',crop(back))
# --- head mesh
NV,NU=84,52
rows=np.arange(y0,y1+1); sl=gaussian_filter1d(np.interp(rows,ok,xl[ok]),10); sr=gaussian_filter1d(np.interp(rows,ok,xr[ok]),10)
cxr=gaussian_filter1d((sl+sr)/2,30); hw=(sr-sl)/2
# round off poles as ellipse caps
v=np.linspace(0,np.pi,NV); yv=y0+(y1-y0)*(1-np.cos(v))/2
hwv=np.interp(yv,rows,hw); cv=np.interp(yv,rows,cxr)
hwv[0]=hwv[-1]=0; 
t=(yv-y0)/(y1-y0); cap=(y1-y0)/2*np.sin(v)*(hw.max()/((y1-y0)/2))
for n in range(1,7): 
    hwv[n]=min(hwv[n],cap[n]*1.0) if n<4 else hwv[n]; hwv[-1-n]=hwv[-1-n]
patch=cv2.GaussianBlur(cv2.morphologyEx(dark,cv2.MORPH_OPEN,np.ones((31,31),np.uint8)),(0,0),9).astype(np.float32)/255
SX,PY=312,565
def head_grid():
    P=np.zeros((NV,2*NU+1,3)); uv=np.zeros((NV,2*NU+1,2))
    th=np.linspace(np.pi,-np.pi,2*NU+1)  # pi=left edge ->0 = right via front (sin>0), then back
    for i in range(NV):
        x=cv[i]+hwv[i]*np.cos(th); z=hwv[i]*.94*np.sin(th)
        b=map_coordinates(patch,[np.full_like(x,yv[i]),x],order=1)*(np.sin(th)>.05)
        P[i,:,0]=x/K-SX; P[i,:,1]=PY-yv[i]/K; P[i,:,2]=z/K
        uv[i,:,0]=x/K; uv[i,:,1]=yv[i]/K
        P[i,:,2]+=b*7
    return P,uv
P,uv=head_grid()
du=np.gradient(P,axis=1); du[:,0]=du[:,-1]=(P[:,1]-P[:,-2])/2
dv=np.gradient(P,axis=0); N=np.cross(dv,du); N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-9
N[0]=[0,1,0];N[-1]=[0,-1,0]
if N[NV//2,NU//2,2]<0:N=-N
def pack(P,N,uv,a,b):
    p=P[:,a:b];n=N[:,a:b];u=uv[:,a:b].copy(); r,c=p.shape[:2]
    u[...,0]=(u[...,0]-X0)/(X1-X0); u[...,1]=1-(u[...,1]-Y0)/(Y1-Y0)
    I=[]
    for i in range(r-1):
        for j in range(c-1):
            q=i*c+j; I+=[q,q+c,q+1,q+1,q+c,q+c+1]
    return dict(p=np.round(p.reshape(-1),2).tolist(),n=np.round(n.reshape(-1),3).tolist(),u=np.round(u.reshape(-1),4).tolist(),i=I)
out={'headF':pack(P,N,uv,0,NU+1),'headB':pack(P,N,uv,NU,2*NU+1)}
# --- body + feet
footL=low([(353,500),(362,450),(385,418),(425,399),(478,400),(532,425),(565,470),(577,530),(574,610),(552,665),(512,694),(470,695),(425,672),(385,625),(360,565)])
footR=low([(1174,470),(1160,428),(1125,396),(1075,386),(1025,398),(980,435),(957,485),(953,550),(970,615),(1005,662),(1055,684),(1100,680),(1140,645),(1163,590),(1172,530)])
def smooth(mask,s=4): 
    g=cv2.GaussianBlur(mask,(0,0),s); return np.where(g>127,255,0).astype(np.uint8)
fl,fr=smooth(poly(footL)),smooth(poly(footR))
bp=low([(278,505),(283,482),(300,460),(335,440),(372,430),(395,380),(380,300),(420,180),(440,100),(495,20),(520,-10),(985,-10),(1030,60),(1060,170),(1100,280),(1135,385),(1180,420),(1225,450),(1243,490),(1238,518),(1215,527),(1165,524),(1120,600),(960,612),(872,614),(760,619),(655,615),(575,610),(420,600),(355,538),(305,536),(285,524)])
body=cv2.bitwise_and(cv2.erode(fg,np.ones((5,5),np.uint8)),poly(bp)); body=cv2.bitwise_and(body,cv2.bitwise_not(cv2.dilate(head,np.ones((9,9),np.uint8))))
feet=cv2.bitwise_or(fl,fr)
bodyimg=im.copy()
# fill behind feet
fm=cv2.GaussianBlur(cv2.dilate(feet,np.ones((9,9),np.uint8)),(0,0),3)[...,None]/255.
bodyimg=(bodyimg*(1-fm)+np.array([27,26,28])*fm).astype(np.uint8)
# extend neck upward
full=body.copy()
for x in range(int(216*K),int(404*K)):
    c=np.where(body[:600*K,x]>0)[0]
    if len(c)==0: continue
    t=c[0]; u=(x/K-310)/94; top=int((528+26*u*u)*K)
    if top<t+8:
        src=bodyimg[t+8:t+14,x].mean(axis=0); bodyimg[top:t+8,x]=src; full[top:t+8,x]=255
full=smooth(full,3)
bi=bleed(bodyimg,full); fimgL=bleed(im,fl); fimgR=bleed(im,fr)
BX0,BX1,BY0,BY1=110,524,520,836
def rgba(img,mask,name):
    a=cv2.GaussianBlur(cv2.erode(mask,np.ones((3,3),np.uint8)),(0,0),1.3)
    r=np.dstack([img,a])[BY0*K:BY1*K,BX0*K:BX1*K]; r=cv2.resize(r,(1024,784),interpolation=cv2.INTER_AREA)
    cv2.imwrite('site/'+name+'.webp',r,[cv2.IMWRITE_WEBP_QUALITY,93]); return r
b_=rgba(bi,full,'body'); 
ft=np.where(fl[...,None]>0,fimgL,fimgR); 
mx=np.zeros_like(ft); mx[:, :W//2]=fimgL[:, :W//2]; mx[:,W//2:]=fimgR[:,W//2:]
f_=rgba(mx,feet,'feet')
def inflate(mask,h,pw=.5):
    s=cv2.resize(mask,None,fx=1/6,fy=1/6,interpolation=cv2.INTER_AREA)>100
    n=s.sum(); idx=-np.ones(s.shape,int); idx[s]=np.arange(n); yy,xx=np.where(s); r=[np.arange(n)];c=[np.arange(n)];va=[np.full(n,4.)]
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
        Y=np.clip(yy+dy,0,s.shape[0]-1);X=np.clip(xx+dx,0,s.shape[1]-1);k=np.where(s[Y,X])[0]
        r.append(k);c.append(idx[Y[k],X[k]]);va.append(-np.ones(len(k)))
    sol=spsolve(coo_matrix((np.concatenate(va),(np.concatenate(r),np.concatenate(c))),shape=(n,n)).tocsc(),np.ones(n))
    z=np.zeros(s.shape); z[s]=(sol/sol.max())**pw*h
    return gaussian_filter(z,1.2)
def field(mask,h,x0,x1,y0_,y1_,nx,ny,z0=0,extra=None):
    z=inflate(mask,h); 
    if extra is not None: z=z+extra(z.shape)
    gx=np.linspace(x0,x1,nx);gy=np.linspace(y0_,y1_,ny);X,Y=np.meshgrid(gx,gy)
    Z=map_coordinates(z,[Y*K/6-.5,X*K/6-.5],order=1,mode='nearest')
    D=map_coordinates(cv2.dilate(mask,np.ones((25,25),np.uint8)).astype(float),[Y*K,X*K],order=1,mode='nearest')>1
    P=np.dstack([X-SX,790-Y,Z+z0]); a=np.gradient(P,axis=1);b=np.gradient(P,axis=0);N=np.cross(b,a);N/=np.linalg.norm(N,axis=2,keepdims=True)
    if N[...,2].mean()<0:N=-N
    u=np.dstack([(X-BX0)/(BX1-BX0),1-(Y-BY0)/(BY1-BY0)]); I=[]
    for i in range(ny-1):
        for j in range(nx-1):
            if D[i:i+2,j:j+2].any(): q=i*nx+j; I+=[q,q+nx,q+1,q+1,q+nx,q+nx+1]
    return dict(p=np.round(P.reshape(-1),2).tolist(),n=np.round(N.reshape(-1),3).tolist(),u=np.round(u.reshape(-1),4).tolist(),i=I)
# belt buckle & belt relief
def relief(sh):
    a=np.zeros((H,W),np.uint8); cv2.circle(a,tuple(int(q) for q in low([(755,392)])[0]),int(82/2.4*K),255,-1)
    s=cv2.resize(a,(sh[1],sh[0]),interpolation=cv2.INTER_AREA)/255.; return gaussian_filter(s,1.)*7
out['body']=field(full,58,BX0,BX1,BY0,BY1,88,68,extra=relief)
out['footL']=field(fl,26,140,248,698,834,26,32); out['footR']=field(fr,26,388,496,694,830,26,32)
json.dump(out,open('site/model.json','w'),separators=(',',':'))
def on(bg,r): a=r[...,3:]/255.; return (r[...,:3]*a+np.array(bg)*(1-a)).astype(np.uint8)
g=(200,160,40)
cv2.imwrite('dbg.png',np.vstack([np.hstack([crop(front),crop(back)]),np.hstack([cv2.copyMakeBorder(on(g,b_),0,0,0,0,0),on(g,f_)])]))
