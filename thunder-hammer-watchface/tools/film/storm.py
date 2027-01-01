"""a thunderhead in three dimensions: light is followed through it step by step"""
import numpy as np, numba as nb, time, sys; from noise import _v
@nb.njit(fastmath=True)
def bil(x,y,z,o,sd):
    r=0.;a=1.;t=0.
    for i in range(o):
        n=_v(x,y,z,sd+i); r+=a*(1-2*abs(n)) if i>0 else a*n*1.1; t+=a; a*=.5; x,y,z=(.00*x+.80*y+.60*z)*2.07+3.1,(-.80*x+.36*y-.48*z)*2.07+1.7,(-.60*x-.48*y+.64*z)*2.07+5.3
    return r/t
@nb.njit(fastmath=True)
def dens(x,y,z,o):
    s=-9.
    for cx,cy,cz,rx,ry,rz in ((.2,6.4,2.6,2.5,1.9,4.4),(-1.9,6.0,1.5,2.0,1.6,2.5),(2.4,6.3,1.9,2.1,1.7,3.0),(-4.6,7.2,.7,2.9,1.9,1.7),(5.4,7.4,.8,3.1,1.9,1.9),(-.6,5.0,.30,7.5,1.3,.85),(-9.5,6.5,.3,5.5,2.2,1.5),(10.5,6.8,.3,6.,2.2,1.7),(-1.1,6.2,4.3,2.1,1.6,1.9)):
        q=1-np.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2); s=max(s,q)+.10*max(0.,.25-abs(s-q)) if s>-5 else q
    if s<-.55: return 0.
    n=bil(x*.62,y*.62,z*.62,o,71); d=s*1.15+.80*n-.10
    return min(max(d*5.5,0.),1.)
LI=np.array([[-2.5,5.1,1.7],[.25,5.3,2.9],[3.1,5.2,1.9]])
@nb.njit(parallel=True,fastmath=True)
def march(az,el,LI,md,K):
    h,w=az.shape; out=np.zeros((h,w,5))
    for i in nb.prange(h):
        for j in range(w):
            ce=np.cos(el[i,j]); dx,dy,dz=ce*np.sin(az[i,j]),ce*np.cos(az[i,j]),np.sin(el[i,j]); T=1.; m=0.; f0=0.; f1=0.; f2=0.; far=13.; t=3.0; jit=(52.9829189*((.06711056*i+.00583715*j)%1.))%1.; step=.115; t+=jit*step
            while t<far and T>.015:
                x,y,z=dx*t,dy*t,dz*t; d=dens(x,y,z,K) if z>-.6 else 0.
                if d<=0: t+=step*1.6; continue
                a=1-np.exp(-d*step*6.5); od=0.
                for q in (.12,.32,.7,1.3): od+=dens(x+md[0]*q,y+md[1]*q,z+md[2]*q,3)*q*1.0
                m+=T*a*(np.exp(-od*2.2)*1.0+.10*max(min(z*.25,1.),.1))
                for l in range(3):
                    lx,ly,lz=LI[l,0]-x,LI[l,1]-y,LI[l,2]-z; r=np.sqrt(lx*lx+ly*ly+lz*lz)+1e-6; u=min(r,.55)/r; o2=dens(x+lx*u*.35,y+ly*u*.35,z+lz*u*.35,4)+dens(x+lx*u,y+ly*u,z+lz*u,3); v=T*a*(np.exp(-o2*.95*min(r,1.)-r*.40)/(.22+r*r*.42)+.62*np.exp(-r*.80)*np.exp(-o2*.28))
                    if l==0: f0+=v
                    elif l==1: f1+=v
                    else: f2+=v
                T*=1-a; t+=step
            out[i,j,0]=T; out[i,j,1]=m; out[i,j,2]=f0; out[i,j,3]=f1; out[i,j,4]=f2
    return out
def storm(h,w,K=6,ss=1.):
    """for the whole sky, on the grid of sand.sky()"""
    el=np.pi/2-(np.arange(h)+.5)/h*np.pi; az=(np.arange(w)+.5)/w*2*np.pi-np.pi; r=np.flatnonzero((el>-.10)&(el<1.30)); c=np.flatnonzero(np.abs(az)<1.45); E,A=np.meshgrid(el[r],az[c],indexing='ij'); md=np.array([-.72,-.25,.64]); md/=np.linalg.norm(md); o=march(A,E,LI,md,K); R=np.zeros((h,w,5)); R[...,0]=1; q=np.clip((1.45-np.abs(A))/.3,0,1)[...,None]; from scipy.ndimage import gaussian_filter as GF; o=np.stack([GF(o[...,k],h/2048*1.1) for k in range(5)],-1); o=o*q+np.array([1,0,0,0,0])*(1-q); R[r[0]:r[-1]+1,c[0]:c[-1]+1]=o; return R
if __name__=='__main__':
    import cv2; n=int(sys.argv[1]) if len(sys.argv)>1 else 1024; t=time.time(); R=storm(n,n*2); print('storm',round(time.time()-t,1)); np.save( __import__('os').environ['FILM']+'/cache_storm.npy',R.astype(np.float32)); f=lambda x:np.clip((x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)),0,1)**(1/2.2)*255; k=slice(int(n*.10),int(n*.52)); w=slice(int(n*.62),int(n*1.38)); tint=np.array([1.,.70,.50]); sky=np.array([.030,.014,.008])
    a=R[k,w,0:1]*sky+R[k,w,1:2]*np.array([.06,.038,.026])*1.3; b=a+(R[k,w,2:]@np.array([.1,1.,.1]))[...,None]*tint*1.; c=a+(R[k,w,2:]@np.array([1,.35,1]))[...,None]*tint*1.; print('most light',R[...,2:].max((0,1)),np.percentile(R[...,3][R[...,0]<.5],[50,90,99])); cv2.imwrite( __import__('os').environ['FILM']+'/sky.png',np.hstack([f(a),f(b),f(c)]).astype(np.uint8))
