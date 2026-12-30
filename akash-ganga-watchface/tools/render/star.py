"""a star seen from close by: boiling surface, spots, prominences and corona. star.py NAME frame|part"""
import sys,os,math,numpy as np,cv2; from numba import njit,prange,set_num_threads
R_=np.random.default_rng(7); PERM=np.concatenate([p:=R_.permutation(256),p]).astype(np.int64); G3=R_.standard_normal((256,3)); G3/=np.linalg.norm(G3,axis=1,keepdims=True); RND=R_.random((512,3))
@njit(fastmath=True,inline='always')
def fade(t): return t*t*t*(t*(t*6-15)+10)
@njit(fastmath=True)
def n3(x,y,z,P,G):
    fx,fy,fz=math.floor(x),math.floor(y),math.floor(z); X,Y,Z=int(fx)&255,int(fy)&255,int(fz)&255; x-=fx;y-=fy;z-=fz; u,v,w=fade(x),fade(y),fade(z); o=0.
    for i in range(2):
        a=P[(X+i)&255]; wi=u if i else 1-u
        for j in range(2):
            b=P[(a+Y+j)&255]; wj=v if j else 1-v
            for k in range(2): g=P[(b+Z+k)&255]; o+=wi*wj*(w if k else 1-w)*(G[g,0]*(x-i)+G[g,1]*(y-j)+G[g,2]*(z-k))
    return o*1.55
@njit(fastmath=True)
def fbm(x,y,z,o,t,P,G,g=.52):
    a=1.;s=0.;n=0.
    for i in range(o): c=i*1.7; s+=a*n3(x+t*math.cos(c)+i*13.1,y+t*math.sin(c*1.3)+i*7.7,z+t*math.cos(c*.7+1),P,G); n+=a; a*=g; x*=2.03;y*=2.03;z*=2.03; t*=1.5
    return s/n*1.6
@njit(fastmath=True)
def ridge(x,y,z,o,t,P,G,g=.55):
    a=1.;s=0.;n=0.;w=1.
    for i in range(o): c=i*2.1; r=1-abs(n3(x+t*math.cos(c)+i*9.1,y+t*math.sin(c)+i*3.3,z-t*math.cos(c*.6),P,G))*1.55; r=max(r,0.); r=r*r*r; s+=a*r*w; n+=a; w=min(1.,r*1.6)*.7+.3; a*=g; x*=2.07;y*=2.07;z*=2.07; t*=1.4
    return s/n
@njit(fastmath=True)
def cell(x,y,z,t,P,Q):
    """distance to the nearest and second nearest drifting centre"""
    fx,fy,fz=math.floor(x),math.floor(y),math.floor(z); a=9.;b=9.
    for i in range(-1,2):
        for j in range(-1,2):
            for k in range(-1,2):
                X,Y,Z=int(fx)+i,int(fy)+j,int(fz)+k; h=P[(P[(P[X&255]+Y)&255]+Z)&255]; q=6.283; dx=fx+i+.5+.38*math.sin(q*Q[h,0]+t)-x; dy=fy+j+.5+.38*math.sin(q*Q[h,1]+t*1.1)-y; dz=fz+k+.5+.38*math.sin(q*Q[h,2]+t*.9)-z; d=math.sqrt(dx*dx+dy*dy+dz*dz)
                if d<a: b=a;a=d
                elif d<b: b=d
    return a,b
@njit(fastmath=True)
def pal(v,C):
    v=min(max(v,0.),.9999)*(C.shape[0]-1); i=int(v); f=v-i; return C[i,0]*(1-f)+C[i+1,0]*f,C[i,1]*(1-f)+C[i+1,1]*f,C[i,2]*(1-f)+C[i+1,2]*f
@njit(parallel=True,fastmath=True)
def render(N,cx,cy,R,t,rot,kind,C,PR,P,G,Q):
    """HDR picture; kind 0 red supergiant, 1 hot blue-white star; PR prominences: angle, width, height, strength, seed"""
    o=np.zeros((N,N,3),np.float32); cr,sr=math.cos(rot),math.sin(rot); ti=.22; ct,st=math.cos(ti),math.sin(ti)
    for iy in prange(N):
        for ix in range(N):
            X=(ix+.5-cx)/R; Y=(cy-iy-.5)/R; r=math.hypot(X,Y); an=math.atan2(X,Y); wob=0.
            if kind==0: wob=.016*fbm(X/max(r,1e-3)*1.6,Y/max(r,1e-3)*1.6,3.1,3,t*.25,P,G)
            r1=r/(1+wob); cov=min(max((1-r1)*R+.5,0.),1.); a0=a1=a2=0.
            if cov>0:
                k=1/(1+wob); x,y=X*k,Y*k; z=math.sqrt(max(1-x*x-y*y,0.)); y2=y*ct+z*st; z2=-y*st+z*ct; px=x*cr+z2*sr; pz=-x*sr+z2*cr; py=y2
                wx=fbm(px*2.6+1.3,py*2.6,pz*2.6,4,t*.10,P,G); wy=fbm(px*2.6,py*2.6+5.2,pz*2.6,4,t*.10,P,G); wz=fbm(px*2.6,py*2.6,pz*2.6+9.4,4,t*.10,P,G)
                if kind==0:
                    qx,qy,qz=px+.17*wx,py+.17*wy,pz+.17*wz; d,e=cell(qx*2.15,qy*2.15,qz*2.15,t*.55,P,Q); lane=min(max((e-d)/.42,0.),1.); lane=lane*lane*(3-2*lane)
                    d2,e2=cell(qx*7.+wx*.8,qy*7.+wy*.8,qz*7.+wz*.8,t*1.3,P,Q); l2=min(max((e2-d2)/.40,0.),1.); f=fbm(qx*9,qy*9,qz*9,5,t*.5,P,G,.62); rg=ridge(qx*5.5+wx,qy*5.5+wy,qz*5.5+wz,4,t*.35,P,G); hot=fbm(px*1.5+7,py*1.5,pz*1.5,3,t*.16,P,G)
                    v=.13+.36*lane*(.55+.45*l2)+.14*l2*lane+.17*f+.20*(rg-.35)+.30*max(hot,-.4); v*=(1.10-.33*d)
                else:
                    qx,qy,qz=px+.10*wx,py+.10*wy,pz+.10*wz; d2,e2=cell(qx*17+wx*2.2,qy*17+wy*2.2,qz*17+wz*2.2,t*1.8,P,Q); l2=min(max((e2-d2)/.5,0.),1.); rg=ridge(qx*3.6+wx*1.5,qy*3.6+wy*1.5,qz*3.6+wz*1.5,6,t*.40,P,G,.62); f=fbm(qx*7,qy*7,qz*7,5,t*.5,P,G,.6); big=fbm(px*1.7,py*1.7+3,pz*1.7,3,t*.15,P,G)
                    v=.50+.40*(rg-.25)+.13*l2+.15*f+.22*big
                mu=z; v=v*(.60+.40*mu**.55)+.0; rim=math.exp(-(1-r1)/.022)*.30+math.exp(-(1-r1)/.09)*.13; v+=rim
                a0,a1,a2=pal(v,C)
            # corona and prominences, in front of the sky
            if r1>.93:
                h=max(r1-1,0.); sx,sy=X/max(r,1e-3),Y/max(r,1e-3); w=fbm(sx*2.2+3,sy*2.2,h*1.2-t*.05,3,t*.1,P,G); s=ridge(sx*4.2+w*.5,sy*4.2+w*.5,h*.55-t*.10,4,t*.10,P,G); s2=fbm(sx*13,sy*13,h*2.2-t*.35,3,t*.2,P,G); g=(math.exp(-h/.075)*.30+math.exp(-h/.20)*.15*(.22+1.6*s+.35*s2)+math.exp(-h/.60)*.022*(.2+1.6*s))*(1-cov)
                c0,c1,c2=pal(.80 if kind==0 else .97,C); c0*=1.35;c1*=(1.02 if kind==0 else 1.35);c2*=1.35; m0,m1,m2=pal(.50,C); u=math.exp(-h/.10); e0=g*(m0*(1-u)+c0*u*.55); e1=g*(m1*(1-u)+c1*u*.55); e2_=g*(m2*(1-u)+c2*u*.55); pr=0.
                for j in range(PR.shape[0]):
                    da=an-PR[j,0]; da=math.atan2(math.sin(da),math.cos(da)); W,Hh=PR[j,1],PR[j,2]
                    if abs(da)<W*1.7 and r1<1+Hh*1.5:
                        tx=da; ty=r1-.985; ed=max(1-(da/(W*1.7))**2,0.)**1.5*max(1-(ty/(Hh*1.5)),0.); nz=fbm(tx*24+PR[j,4],ty*24-t*.6,PR[j,4],4,t*.6,P,G,.6); n2=fbm(tx*9,ty*9-t*.3,PR[j,4]+4,3,t*.3,P,G); 
                        for q in range(3): z_=1-.23*q; ux=(tx+n2*.030)/(W*z_); uy=(ty+n2*.026)/(Hh*z_); dd=abs(math.sqrt(ux*ux+uy*uy)-1)*min(W,Hh)*z_; th=.0085+.012*max(nz,0.); pr+=PR[j,3]*math.exp(-(dd/th)**2)*(.55+.9*max(nz+.25,0.))*(.8-.15*q)*ed; pr+=PR[j,3]*.10*math.exp(-(dd/.045)**2)*ed
                pr*=(1-cov); p0,p1,p2=pal(.74,C); a0+=e0+pr*p0; a1+=e1+pr*p1; a2+=e2_+pr*p2
                o[iy,ix,0]=a0*cov+(1-cov)*a0; o[iy,ix,1]=a1; o[iy,ix,2]=a2
            else: o[iy,ix,0]=a0;o[iy,ix,1]=a1;o[iy,ix,2]=a2
    return o
def ramp(q,n=256): x=np.linspace(0,1,n); q=np.array(q,float); return np.stack([np.interp(x,q[:,0],q[:,i]) for i in(1,2,3)],1)
PALS=dict(red=ramp([(0,.020,.0016,.0006),(.14,.085,.0065,.0014),(.28,.33,.034,.004),(.42,.88,.135,.012),(.56,1.55,.38,.040),(.70,2.3,1.0,.12),(.84,3.1,1.95,.36),(1,4.4,3.7,1.35)]),
 blue=ramp([(0,.006,.030,.18),(.15,.022,.11,.52),(.30,.11,.36,1.20),(.45,.40,.92,2.1),(.60,1.25,1.9,3.0),(.75,2.5,2.95,3.7),(.88,3.6,3.9,4.5),(1,4.6,4.8,5.2)]))
STARS=dict(betelgeuse=dict(kind=0,pal='red',spd=.055,rot=.0022,pr=[(1.15,.20,.13,.9,3.),(-1.9,.13,.10,.8,8.),(2.55,.26,.09,.6,15.),(-.62,.10,.16,.85,22.)]),sirius=dict(kind=1,pal='blue',spd=.075,rot=.0045,pr=[(.85,.11,.085,.55,5.),(-2.2,.15,.07,.5,11.),(-1.05,.09,.11,.6,19.)]))
def star(name,f,N=900,R=None,cx=None,cy=None):
    s=STARS[name]; t=20+f*s['spd']; pr=np.array([(a+.02*math.sin(f*.02+i),w*(1+.05*math.sin(f*.05+i)),h*(1+.14*math.sin(f*.045+2*i)),k*(.85+.15*math.sin(f*.07+3*i)),q) for i,(a,w,h,k,q) in enumerate(s['pr'])]); return render(N,cx or N/2,cy or N/2,R or N*.335,t,.6+f*s['rot'],s['kind'],PALS[s['pal']],pr,PERM,G3,RND)
if __name__=='__main__':
    from show import film; from PIL import Image; import time; o=[]
    for n in('betelgeuse','sirius'):
        star(n,0,64); t=time.time(); a=star(n,0,900); print(n,'sec',round(time.time()-t,2),a.max()); h=np.clip(a-1,0,6); a=a+.10*cv2.GaussianBlur(h,(0,0),6)+.09*cv2.GaussianBlur(h,(0,0),26)+.05*cv2.GaussianBlur(h,(0,0),80); o.append(film(a,.85))
    Image.fromarray((np.hstack(o)*255).astype(np.uint8)).save('out/d.png')
