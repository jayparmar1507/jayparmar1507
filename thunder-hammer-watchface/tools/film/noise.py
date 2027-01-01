import numpy as np, numba as nb
@nb.njit(inline='always')
def _h(i,j,k,s):
    n=(i*374761393+j*668265263+k*2147483647+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
@nb.njit(inline='always')
def _v(x,y,z,s):
    i,j,k=np.floor(x),np.floor(y),np.floor(z); u,v,w=x-i,y-j,z-k; i,j,k=int(i),int(j),int(k); u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10); w=w*w*w*(w*(w*6-15)+10)
    def l(k): return (_h(i,j,k,s)*(1-u)+_h(i+1,j,k,s)*u)*(1-v)+(_h(i,j+1,k,s)*(1-u)+_h(i+1,j+1,k,s)*u)*v
    return (l(k)*(1-w)+l(k+1)*w if w>0 else l(k))*2-1
@nb.njit(parallel=True,cache=True)
def _f(x,y,z,o,s,g,l,out):
    for n in nb.prange(x.size):
        r=0.; a=1.; t=0.; q=1.
        for i in range(o): r+=a*_v(x[n]*q+i*17.3,y[n]*q-i*9.1,z[n]*q,s+i); t+=a; a*=g; q*=l
        out[n]=r/t
def fbm(x,y,z=0.,o=5,s=0,g=.5,l=2.03):
    x,y,z=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float),np.asarray(z,float)); out=np.empty(x.size); _f(np.ascontiguousarray(x).ravel(),np.ascontiguousarray(y).ravel(),np.ascontiguousarray(z).ravel(),o,s,g,l,out); return out.reshape(x.shape)
def value(x,y,z=0.,s=0): return fbm(x,y,z,1,s)
def soft(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
