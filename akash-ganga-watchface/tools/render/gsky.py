"""the real sky in any direction, at any moment"""
import json,math,numpy as np,cv2,ephem,datetime as DT; from numba import njit
LAT,LON=28.61,77.21; rad=math.radians; D='../data/sky/package/data/'
AG=np.array([[-.0548755604,-.8734370902,-.4838350155],[.4941094279,-.4448296300,.7469822445],[-.8676661490,-.1980763734,.4559837762]])      # equatorial -> galactic
def eqv(ra,de): r,d=np.radians(ra),np.radians(de); return np.stack([np.cos(d)*np.cos(r),np.cos(d)*np.sin(r),np.sin(d)],-1)
def gv(l,b): return eqv(l,b)
def observer(t): o=ephem.Observer(); o.lat,o.lon=str(LAT),str(LON); o.pressure=0; o.date=(t-DT.timedelta(hours=5,minutes=30)).strftime('%Y/%m/%d %H:%M:%S'); return o
def eq2enu(t):
    L=float(observer(t).sidereal_time()); s,c=math.sin(rad(LAT)),math.cos(rad(LAT)); return np.array([[-math.sin(L),math.cos(L),0],[-s*math.cos(L),-s*math.sin(L),c],[c*math.cos(L),c*math.sin(L),s]])
def basis(alt,az,roll=0):
    a,z=rad(alt),rad(az); f=np.array([math.cos(a)*math.sin(z),math.cos(a)*math.cos(z),math.sin(a)]); r=np.array([math.cos(z),-math.sin(z),0]); return turn(np.stack([r,np.cross(r,f),f]),roll)
def turn(b,roll): c,s=math.cos(rad(roll)),math.sin(rad(roll)); return np.stack([b[0]*c-b[1]*s,b[1]*c+b[0]*s,b[2]])
def gbasis(l,b,roll):
    """a view of the galaxy itself: centre l,b; band turned by roll"""
    f=gv(l,b); r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); return turn(np.stack([r,np.cross(r,f),f]),roll)
def bvc(bv): return np.stack([np.interp(bv,[-.3,0,.6,1.1,1.8],c) for c in((.72,.84,1,1.04,1.08),(.84,.92,.96,.86,.74),(1.18,1.08,.90,.68,.50))],-1).astype(np.float32)
@njit(fastmath=True)
def splat(im,V,M,C,B,k,cx,cy,q,gain,t):
    h,w=im.shape[0],im.shape[1]
    for i in range(V.shape[0]):
        z=V[i,0]*B[2,0]+V[i,1]*B[2,1]+V[i,2]*B[2,2]
        if z<.35: continue
        f=2/(1+z)*k; x=cx+(V[i,0]*B[0,0]+V[i,1]*B[0,1]+V[i,2]*B[0,2])*f-.5; y=cy-(V[i,0]*B[1,0]+V[i,1]*B[1,1]+V[i,2]*B[1,2])*f-.5
        if x<-60 or y<-60 or x>w+60 or y>h+60: continue
        m=M[i]; tw=1+(.10*math.sin(t*.11*(1+(i%7)*.13)+i*2.4) if m<5 else 0.); F=gain*10**(-.4*(m-4.6)*.80)*tw; s=q*(.62+.085*max(5.5-m,0.)); pk=min(F,3.4); halo=max(F-1.2,0.)**.62*.030 if m<3.6 else 0.; R=int(min(56.,s*3.2+1 if halo<=.004 else s*3+13*q*halo**.35+6)); s2=1/(2*s*s); hs=1/(s*4.2)
        x0,x1=max(int(x)-R,0),min(int(x)+R+2,w); y0,y1=max(int(y)-R,0),min(int(y)+R+2,h)
        for Y in range(y0,y1):
            for X in range(x0,x1):
                d2=(X-x)**2+(Y-y)**2; a=pk*math.exp(-d2*s2)
                if halo>.004: r=math.sqrt(d2); a+=halo*(math.exp(-r*hs)+.16*math.exp(-r*hs*.3))*max(1-r/R,0.)
                if a>4e-4:
                    e=min(a*.30,1.) if a>1 else 0.
                    for c in range(3): im[Y,X,c]+=a*(C[i,c]*(1-e)+e)
class Sky:
    def __init__(s):
        g=np.load('gmap.npy',mmap_mode='r'); s.H,s.W=g.shape[:2]; p=8; s.g=np.concatenate([g[:,-p:],g,g[:,:p]],1).astype(np.float32); s.p=p
        J=json.load(open(D+'stars.6.json'))['features']; ra,de=np.array([f['geometry']['coordinates'] for f in J],float).T; V=eqv(ra,de)@AG.T; M=np.array([f['properties']['mag'] for f in J]); C=bvc(np.array([float(f['properties']['bv'] or .5) for f in J]))
        r=np.random.default_rng(3); d=np.load('dens.npy').astype(float); h,w=d.shape; la=np.radians(90-(np.arange(h)+.5)/h*180); P=((d/d.max())**.62+.016)*np.cos(la)[:,None]; n=170000; i=r.choice(h*w,n,p=(P/P.sum()).ravel()); y,x=i//w,i%w; l=180-(x+r.random(n))/w*360; b=90-(y+r.random(n))/h*180; m=6.3+4.6*r.random(n)**.52
        s.V=np.concatenate([V,gv(l,b)]); s.M=np.concatenate([M,m]); s.C=np.concatenate([C,bvc(r.normal(.45,.42,n))]).astype(np.float32); s.V=s.V.astype(np.float64)
    def view(s,B,k,w,h,cx,cy,q=1.,gain=1.,t=0.,mg=1.,sg=1.):
        """B: right, up, forward in galactic coordinates"""
        X,Y=np.meshgrid((np.arange(w,dtype=np.float32)+.5-cx)/k,-(np.arange(h,dtype=np.float32)+.5-cy)/k); r2=X*X+Y*Y; f=4/(4+r2); z=(4-r2)/(4+r2); B_=B.astype(np.float32); gx,gy,gz=[X*f*B_[0,i]+Y*f*B_[1,i]+z*B_[2,i] for i in range(3)]
        l=np.arctan2(gy,gx)*57.29578; b=np.arcsin(np.clip(gz,-1,1))*57.29578; im=cv2.remap(s.g,((180-l)/360*s.W-.5+s.p).astype(np.float32),((90-b)/180*s.H-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); im=np.maximum(im,0)*mg*gain; splat(im,s.V,s.M,s.C,B.astype(np.float64),k,cx,cy,q,sg*gain,t); return im
def proj(v,B,k,cx,cy): p=np.asarray(v)@B.T; z=2/np.maximum(1+p[...,2],.05); return cx+p[...,0]*z*k,cy-p[...,1]*z*k,p[...,2]
if __name__=='__main__':
    import sys,time; sys.path[:0]=['../sky2']; from show import film; from PIL import Image; S=Sky(); n=1000; k=500/(2*math.tan(rad(17.5))); T=DT.datetime(2027,6,4,22,9,36); E=AG@eq2enu(T).T; o=[]
    for B in(gbasis(2,1,38),basis(33,152)@E.T,basis(58,75)@E.T,gbasis(80,1,-30)): t=time.time(); o.append(film(S.view(B,k,n,n,n/2,n/2,1.,1.25))); print(round(time.time()-t,2))
    Image.fromarray((np.vstack([np.hstack(o[:2]),np.hstack(o[2:])])*255).astype(np.uint8)).save('g2.png')
