# Run in a work folder holding src.jpg and iron.jpg (faces/*/source), with site/ and duel/ folders to write into.
import runpy,cv2,json,numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates
ns=runpy.run_path(__import__('os').path.join(__import__('os').path.dirname(__file__),'cut_deadpool.py')); lap_fast=ns['lap_fast']; bleed=ns['bleed']
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
out={}
def pm(sh,P,K=1):
    a=np.zeros(sh[:2],np.uint8);cv2.fillPoly(a,[np.array(np.array(P,float)*K,np.int32)],255);return a
def smooth(m,s): return np.where(cv2.GaussianBlur(m,(0,0),s)>127,255,0).astype(np.uint8)
def inflate(mask,h,f):
    s=cv2.resize(mask,None,fx=1/f,fy=1/f,interpolation=cv2.INTER_AREA)>100;n=s.sum();idx=-np.ones(s.shape,int);idx[s]=np.arange(n);yy,xx=np.where(s)
    r=[np.arange(n)];c=[np.arange(n)];v=[np.full(n,4.)]
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
        Y=np.clip(yy+dy,0,s.shape[0]-1);X=np.clip(xx+dx,0,s.shape[1]-1);k=np.where(s[Y,X])[0];r.append(k);c.append(idx[Y[k],X[k]]);v.append(-np.ones(len(k)))
    q=spsolve(coo_matrix((np.concatenate(v),(np.concatenate(r),np.concatenate(c))),shape=(n,n)).tocsc(),np.ones(n));z=np.zeros(s.shape);z[s]=np.sqrt(np.maximum(q/q.max(),0))*h
    return gaussian_filter(z,1.1)
def rnd(P,N,u,I):return dict(p=np.round(P.reshape(-1),1).tolist(),n=np.round(N.reshape(-1),2).tolist(),u=np.round(u.reshape(-1),4).tolist(),i=I)
def layer(name,img,mask,K,h,piv,nx,ny,tex,extra=None,f=None):
    f=f or 2*K; ys,xs=np.where(mask>0);pad=6*K;x0,x1=max(0,xs.min()-pad),min(mask.shape[1]-1,xs.max()+pad);y0,y1=max(0,ys.min()-pad),min(mask.shape[0]-1,ys.max()+pad)
    im=bleed(img,mask,5 if K==1 else 9);a=cv2.GaussianBlur(cv2.erode(mask,np.ones((3,3),np.uint8)),(0,0),.8*(K**.5));r=np.dstack([im,a])[y0:y1,x0:x1]
    t=tex/max(r.shape[:2]);r=cv2.resize(r,None,fx=t,fy=t,interpolation=cv2.INTER_AREA if t<1 else cv2.INTER_CUBIC);cv2.imwrite(f'duel/{name}.webp',r,[cv2.IMWRITE_WEBP_QUALITY,92])
    z=inflate(mask,h,f); 
    if extra is not None:z=z+extra(z.shape,f)
    X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny));Z=map_coordinates(z,[Y/f-.5,X/f-.5],order=1,mode='nearest')
    D=map_coordinates(cv2.dilate(mask,np.ones((9*K,9*K),np.uint8)).astype(float),[Y,X],order=1,mode='nearest')>1
    P=np.dstack([X/K-piv[0],piv[1]-Y/K,Z]);N=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1));N/=np.linalg.norm(N,axis=2,keepdims=True)
    if N[...,2].mean()<0:N=-N
    u=np.dstack([(X-x0)/(x1-x0),1-(Y-y0)/(y1-y0)]);I=[]
    for i in range(ny-1):
        for j in range(nx-1):
            if D[i:i+2,j:j+2].any():q=i*nx+j;I+=[q,q+nx,q+1,q+1,q+nx,q+nx+1]
    out[name]=rnd(P,N,u,I);out[name]['box']=[float(v)/K for v in(x0,x1,y0,y1)];return r
# ---- Deadpool, re-cut to stand
K=3;im=ns['im'];bi=ns['bodyimg'].copy();full=ns['full'];H,W=im.shape[:2]
aL=[(214,553),(232,560),(236,580),(231,602),(222,628),(211,660),(206,675),(191,677),(189,694),(182,706),(160,712),(166,698),(174,690),(170,668),(177,653),(193,612),(196,595),(204,570)]
aR=[(400,553),(414,556),(426,578),(436,603),(433,612),(446,640),(464,695),(474,708),(462,712),(445,702),(440,688),(430,670),(418,645),(411,628),(404,618),(396,600),(391,580),(393,560)]
fg=ns['fg'];
for n,p,pv in(('dArmL',aL,(218,575)),('dArmR',aR,(406,575))):
    m=smooth(cv2.bitwise_and(fg,pm(im.shape,p,K)),3);layer(n,im,m,K,24,pv,20,40,300)
tor=[(236,520),(390,520),(396,556),(398,600),(410,632),(424,664),(442,672),(442,712),(436,745),(420,778),(405,795),(218,795),(202,778),(190,745),(186,712),(186,676),(206,674),(216,640),(226,602),(226,556)]
m=smooth(cv2.bitwise_and(pm(im.shape,tor,K),cv2.bitwise_or(full,pm(im.shape,[(186,700),(442,700),(442,800),(186,800)],K))),4)
hip=pm(im.shape,[(186,714),(230,714),(262,735),(272,800),(186,800)],K)|pm(im.shape,[(442,714),(398,714),(366,735),(356,800),(442,800)],K)
hm=cv2.GaussianBlur(hip,(0,0),6)[...,None]/255.;sel=(bi.max(axis=2)<60)[...,None]|(hm>.98);bi=np.where(sel,(bi*(1-hm)+np.array([34,33,35])*hm),bi).astype(np.uint8)
def buckle(sh,f):
    a=np.zeros((H,W),np.uint8);cv2.circle(a,(314*K,703*K),34*K,255,-1);return gaussian_filter(cv2.resize(a,(sh[1],sh[0]),interpolation=cv2.INTER_AREA)/255.,1)*8
dbg1=layer('dBody',bi,m,K,62,(312,565),60,64,760,buckle)
for n,mk,pv in(('dFootL',ns['fl'],(194,760)),('dFootR',ns['fr'],(443,760))):layer(n,im,mk,K,34,pv,22,28,300)
# ---- Iron Man
I0=cv2.imread('iron.jpg');im=cv2.bilateralFilter(I0,5,12,3);b=cv2.GaussianBlur(im,(0,0),1.4);im=cv2.addWeighted(im,1.35,b,-.35,0);H,W=im.shape[:2]
mk=np.zeros((H+2,W+2),np.uint8)
for s in[(3,3),(W-4,3),(3,60),(W-4,60),(5,900),(W-5,900),(3,700),(W-4,700),(240,860),(652,880),(255,1010),(640,1015)]:
    cv2.floodFill(I0.copy(),mk,s,0,(14,)*3,(14,)*3,4|(255<<8)|cv2.FLOODFILL_MASK_ONLY|cv2.FLOODFILL_FIXED_RANGE)
fg=cv2.morphologyEx(255-mk[1:-1,1:-1],cv2.MORPH_OPEN,np.ones((5,5),np.uint8));fg=cv2.erode(fg,np.ones((3,3),np.uint8))
head=cv2.bitwise_and(fg,pm(im.shape,[(0,30),(914,30),(914,735),(722,748),(700,766),(640,787),(540,803),(440,808),(340,803),(260,785),(200,765),(178,748),(0,735)]))
iL=[(180,750),(255,780),(252,832),(234,842),(236,890),(248,905),(240,935),(246,960),(247,1010),(250,1035),(243,1060),(232,1072),(205,1085),(170,1110),(0,1110),(0,880),(130,800)]
iR=[(714,745),(645,780),(645,860),(655,868),(661,885),(651,905),(649,960),(645,1010),(642,1040),(643,1072),(662,1085),(690,1106),(914,1115),(914,880),(765,800)]
# shoulder caps continue under the head
ex=im.copy();cap=np.zeros((H,W),np.uint8)
for cx in(212,684):cv2.ellipse(cap,(cx,775),(38,40),0,0,360,255,-1)
capn=(cap>0)&((head>0)|(fg==0));ex[capn]=(48,28,190)
for n,p,pv in(('iArmL',iL,(212,785)),('iArmR',iR,(684,785))):
    m=cv2.bitwise_and(fg,pm(im.shape,p))&~head|(cap&pm(im.shape,[(0,700),(914,700),(914,800),(0,800)])&pm(im.shape,[(0,0),(446,0),(446,1255),(0,1255)] if n=='iArmL' else [(446,0),(914,0),(914,1255),(446,1255)]))
    m=smooth(m,2.5);layer(n,ex,m,1,74,pv,34,48,460,f=4)
T=[(258,700),(636,700),(643,790),(641,880),(634,950),(632,985),(622,1020),(640,1045),(640,1060),(650,1085),(672,1090),(700,1150),(725,1200),(715,1225),(690,1240),(665,1230),(655,1243),(590,1242),(585,1235),(575,1243),(550,1242),(545,1228),(520,1222),(500,1200),(482,1160),(478,1130),(460,1098),(428,1098),(428,1112),(420,1130),(410,1170),(395,1200),(375,1222),(346,1230),(343,1243),(312,1240),(303,1232),(300,1243),(240,1243),(225,1236),(215,1232),(205,1236),(185,1232),(170,1205),(180,1190),(235,1090),(240,1070),(262,1040),(280,1015),(272,990),(263,960),(262,880),(255,840),(250,790)]
m=smooth(pm(im.shape,T),2);ex=im.copy()
for x in range(250,650):
    c=np.where(head[:,x]>0)[0].max()+7;ex[690:c,x]=im[c+1:c+6,x].mean(axis=0)
def disc(sh,f):
    a=np.zeros((H,W),np.uint8);cv2.fillPoly(a,[np.array([(372,845),(512,845),(543,915),(512,990),(380,990),(350,915)])],255);return gaussian_filter(cv2.resize(a,(sh[1],sh[0]),interpolation=cv2.INTER_AREA)/255.,1.2)*9
dbg2=layer('iBody',ex,m,1,105,(446,790),62,64,820,disc,f=4)
# iron head
ok=[];xl=np.zeros(H);xr=np.zeros(H)
for y in range(H):
    r=np.where(head[y]>0)[0]
    if len(r)>30:ok.append(y);xl[y],xr[y]=r[0]+1,r[-1]-1
ok=np.array(ok);y0,y1=ok[0],ok[-1];sl=gaussian_filter1d(xl[ok],5);sr=gaussian_filter1d(xr[ok],5);cx=gaussian_filter1d((sl+sr)/2,40);hw=(sr-sl)/2
nv,nu=84,52;v=np.linspace(0,np.pi,nv);yv=y0+(y1-y0)*(1-np.cos(v))/2;hv=np.interp(yv,ok,hw);cv_=np.interp(yv,ok,cx)
e=np.sin(v);hv=np.minimum(hv,hv.max()*np.minimum(1,e*2.6));hv[0]=hv[-1]=0
ear=(yv>345)&(yv<592);dv=hv.copy();g=np.where(~ear)[0];dv=np.interp(yv,yv[g],hv[g]);dv=gaussian_filter1d(dv,2)*.9;dv[0]=dv[-1]=0
P=np.zeros((nv,2*nu+1,3));uv=np.zeros((nv,2*nu+1,2));th=np.linspace(np.pi,-np.pi,2*nu+1);c,s=np.cos(th),np.sin(th);cs=np.sign(c)*abs(c)**.92;ss=np.sign(s)*abs(s)**.84
for i in range(nv):
    x=cv_[i]+hv[i]*cs;P[i]=np.stack([x-446,np.full_like(x,790-yv[i]),dv[i]*ss],1);uv[i]=np.stack([x/W,np.full_like(x,1-yv[i]/H)],1)
N=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1));N[:,0]=N[:,-1]=(N[:,1]+N[:,-2]);N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-9;N[0]=[0,1,0];N[-1]=[0,-1,0]
if N[nv//2,nu//2,2]<0:N=-N
def pk(a,b,u):
    p,n,q=P[:,a:b],N[:,a:b],u[:,a:b];C=b-a;I=[]
    for i in range(nv-1):
        for j in range(C-1):k=i*C+j;I+=[k,k+C,k+1,k+1,k+C,k+C+1]
    return rnd(p,n,q,I)
hh=(y1+12)/H;u2=uv.copy();u2[...,1]=1-(1-uv[...,1])/hh
fr=bleed(im,head,9)[:y1+12];cv2.imwrite('duel/iHeadF.webp',cv2.resize(fr,(1024,int(1024*fr.shape[0]/W)),interpolation=cv2.INTER_CUBIC),[cv2.IMWRITE_WEBP_QUALITY,92])
bk=np.zeros_like(fr);rc=np.array([48,30,196]);yy=np.arange(fr.shape[0])[:,None];sh=(1.06-.32*(yy/fr.shape[0]))[...,None];bk[:]=np.clip(rc*sh,0,255)
for l in([(446,0),(446,900)],[(150,250),(742,250)],[(200,600),(692,600)],[(250,40),(330,250)],[(642,40),(562,250)]):
    cv2.line(bk,l[0],l[1],(26,14,96),7,cv2.LINE_AA);cv2.line(bk,(l[0][0]+5,l[0][1]+5),(l[1][0]+5,l[1][1]+5),(80,66,226),2,cv2.LINE_AA)
yel=pm(fr.shape,[(0,585),(110,585),(230,800),(0,800)])|pm(fr.shape,[(914,585),(785,585),(660,800),(914,800)]);yy2=cv2.GaussianBlur(yel,(0,0),2)[...,None]/255.
bk=(bk*(1-yy2)+np.array([82,178,226])*yy2).astype(np.uint8);cv2.imwrite('duel/iHeadB.webp',bk,[cv2.IMWRITE_WEBP_QUALITY,90])
out['iHeadF']=pk(0,nu+1,u2);out['iHeadB']=pk(nu,2*nu+1,u2);out['iHeadF']['hh']=int(y1+12)
for k in('headF','headB'):out['d'+k[0].upper()+k[1:]]=ns['out'][k]
import shutil
shutil.copy('site/head_front.webp','duel/dHeadF.webp');shutil.copy('site/head_back.webp','duel/dHeadB.webp')
json.dump(out,open('duel/model.json','w'),separators=(',',':'))
# contact sheet
S=[]
for n in('dBody','dArmL','dArmR','iBody','iArmL','iArmR','iHeadF','iHeadB'):
    r=cv2.imread(f'duel/{n}.webp',-1);
    if r.shape[2]==4:a=r[...,3:]/255.;r=(r[...,:3]*a+np.array([90,170,60])*(1-a)).astype(np.uint8)
    k=360/max(r.shape[:2]);r=cv2.resize(r,None,fx=k,fy=k);q=np.zeros((370,370,3),np.uint8);q[:r.shape[0],:r.shape[1]]=r;S.append(q)
cv2.imwrite('dbg2.png',np.vstack([np.hstack(S[:4]),np.hstack(S[4:])]))
