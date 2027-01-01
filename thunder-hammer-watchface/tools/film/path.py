"""the whole film in numbers: where hammer and camera are, how bright everything is. No Blender in here"""
import numpy as np, act, pose, sand, hammer; from act import ease,CATCH,RAISE0,RAISE1,BOLT,END,n1; from pose import B,I,U; from noise import soft; from body import rot
from scipy.interpolate import PchipInterpolator as PC
FPS=48; LEN=16.6; TAP=3.6; OUT=4.55; HOV=5.5; GO=6.35; SHOW=5.55
HERO=sand.HERO.copy(); HERO[2]=float(sand.ground(np.array([HERO[0]]),np.array([HERO[1]]))[0])-.035
r3=lambda a,d:rot(a,d)
LEAN=r3((1,0,0),-16)@r3((0,1,0),23)@r3((0,0,1),13)@r3((0,1,0),180); REST=np.array([-.035,.02,.212])-LEAN@np.array([0,0,hammer.HEAD]); HD=np.array([0,0,hammer.HEAD])
def slerp(A,Bm,t):
    R=Bm@A.T; c=np.clip((np.trace(R)-1)/2,-1,1); a=np.degrees(np.arccos(c)); w,v=np.linalg.eig(R); ax=np.real(v[:,np.argmin(np.abs(w-1))]); ax/=np.linalg.norm(ax); s=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]]); ax=ax if ax@s>=0 else -ax; return rot(ax,a*t)@A
UP=r3((0,0,1),-18)@r3((0,1,0),8)
def hand(t): act.at(t); R,p=pose.inhand(); return R,p+HERO
_h={}
def inhand(t):
    k=round(t,4)
    if k not in _h: _h[k]=hand(t)
    return _h[k]
def ham(t):
    """rotation and place of the hammer (its grip)"""
    if t>=END: return LEAN,REST
    if t>=CATCH: return inhand(t)
    hc0=REST+LEAN@HD; hov=np.array([.0,.10,1.10])
    if t<OUT: a=.0035*soft(TAP+.1,OUT,t)**2; w=lambda s:a*np.sin(t*(71+13*s)+s*2); R=rot((.3,1,.2),np.degrees(a*9*np.sin(t*83)))@LEAN; c=hc0+np.array([w(1),w(2),w(3)+.018*soft(TAP+.35,OUT,t)]); return R,c-R@HD
    k=1-(1-np.clip((t-OUT)/(HOV-OUT),0,1))**3.2; rk=ease(OUT+.06,HOV+.35,t); c0=hc0+np.array([0,0,.018]); c=c0+(hov-c0)*k+np.array([0,0,.035*np.sin((t-HOV)*3.0)*soft(HOV-.3,HOV+.3,t)]); R=rot((0,0,1),230*(1-rk)**1.0-0+22*(t-HOV)*soft(HOV-.4,HOV+.6,t))@slerp(LEAN,UP,rk) if False else rot((0,0,1),360*ease(OUT,HOV+.5,t))@slerp(LEAN,UP,rk)
    if t>=GO:
        R1,p1=inhand(CATCH); c1=p1+R1@HD; q=(t-GO)/(CATCH-GO); s=q**1.75; back=np.array([-.05,-.42,.10])*np.sin(np.pi*np.clip(q/.28,0,1))*(q<.28); c=c*(1-s)+c1*s+np.array([0,0,1.25*np.sin(np.pi*s)**1.2])+back; spin=rot(U(np.array([1,-.13,0])),-360*3*soft(.03,1.,q)**1.15); R=spin@slerp(rot((0,0,1),0)@UP,R1,ease(0,1,q))
        gz=float(sand.ground(np.array([c[0]]),np.array([c[1]]))[0]); c[2]=max(c[2],gz+.75)
    return R,c-R@HD
H_=lambda x,y,z:HERO+np.array([x,y,z])
K0=[(0.,(.00,-1.68,.60),(.03,0,.275),44),(TAP,(.11,-1.60,.53),(.03,0,.275),44),(OUT,(.16,-1.62,.44),(.02,0,.34),42),(5.0,(.26,-1.92,.44),(.01,.03,.72),39),(HOV,(.40,-2.20,.55),(.02,.1,1.02),37),(GO,(.16,-2.75,1.02),(.10,.6,1.18),35)]
K1=[(8.05,H_(-1.05,-4.5,1.05),H_(-.30,0,1.50),38),(8.42,H_(-1.06,-1.72,1.84),H_(-.58,-.14,1.93),46),(8.82,H_(-.46,-1.24,1.96),H_(-.06,-.07,1.975),64),(9.46,H_(-.21,-1.03,1.985),H_(.032,-.07,1.985),77),(9.90,H_(-.50,-1.72,1.45),H_(-.07,0,1.97),40),(10.45,H_(-.78,-1.95,.78),H_(-.20,0,2.10),22.5),(BOLT,H_(-.80,-2.05,.66),H_(-.22,0,2.20),21.5),(12.05,H_(-.30,-1.98,.62),H_(-.19,0,2.17),22),(END,H_(.52,-1.80,.74),H_(-.13,0,2.15),23)]
def track(K): T=[k[0] for k in K]; return PC(T,[np.r_[k[1],k[2],k[3]] for k in K],axis=0)
C0,C1=track(K0),track(K1)
def cam(t):
    """place, where it looks, lens, focus distance, aperture"""
    if t<=GO or t>=END: k=C0(t if t<END else TAP*(.35+.3*(t-END)/(LEN-END)))
    elif t<8.05:
        a=C0(GO); b=C1(8.05); q=(t-GO)/(CATCH-GO); y0=a[1]; y1=b[1]; R,p=ham(t); c=p+R@HD; w=3.2; yc=c[1]-2.9+1.35*soft(0,.34,q)-.45*q+.02; y=-w*np.logaddexp(-yc/w,-(y1+.0)/w)+w*np.log(1+np.exp(-abs(yc-y1)/w))*0
        # soft limit, then pulled exactly to the end point
        e=ease(CATCH-.36,8.05,t); y=y*(1-e)+y1*e; y=min(y,c[1]-1.75) if t<7.94 else y; y=max(y,y0) if q<.1 else y; f=np.clip((y-y0)/(y1-y0),0,1); x=a[0]+(b[0]-a[0])*f-.35*np.sin(np.pi*f); z=a[2]+(b[2]-a[2])*f+.45*np.sin(np.pi*f); gz=float(np.max(sand.ground(np.full(5,x),y+np.linspace(-1,1.5,5)))); z=max(z,gz+.50); tw=ease(7.25,8.05,t); lk=(c+np.array([.0,.5,.1]))*(1-tw)+b[3:6]*tw; s0=soft(0,.12,q); lk=a[3:6]*(1-s0)+lk*s0; k=np.r_[x,y,z,lk,a[6]+(30-a[6])*np.sin(np.pi*f)**.5+(b[6]-a[6])*f]
    else: k=C1(t)
    p,l,ln=k[:3].copy(),k[3:6].copy(),float(k[6]); sh=.0016+.004*soft(TAP+.2,OUT,t)*(t<HOV)
    for t0,a,d in ((OUT,.012,4.),(CATCH,.075,5.),(BOLT,.13,2.6)):
        if t>t0 and t<END: sh+=a*np.exp(-(t-t0)*d)
    if GO<t<8: sh+=.022
    p=p+sh*np.array([n1(t*6,21),n1(t*6,22),n1(t*6,23)])*.8; l=l+sh*np.array([n1(t*5,24),n1(t*5,25),n1(t*5,26)]); 
    R,hp=ham(t); hc=hp+R@HD; face=H_(0,-.12,2.0); w=soft(8.42,8.74,t)*(t<END); foc=np.linalg.norm((hc*(1-w)+face*w)-p); fs=2.6 if t<OUT or t>=END else (4. if t<GO else (5.6 if t<8.2 else (5.6+10.4*float(soft(8.875,9.03,t)) if t<9.7 else 8.+8.*float(1-soft(9.7,9.9,t)))))
    return p,l,ln,float(foc),fs
def view(t):
    """columns: right, up, backwards"""
    p,l,ln,_,_=cam(t); f=U(l-p); r=U(np.cross(f,(0,0,1))); return p,np.stack([r,np.cross(r,f),-f],1),ln
def pulse(t,t0,d): return np.exp(-(t-t0)/d)*(t>=t0)
def power(t):
    """light in the runes"""
    if t>=END: return .30+.10*np.sin((t-END)*2.1)+3*pulse(t,END,.5)
    a=.30+.14*np.sin(t*2.1); a+=(3.2+.8*np.sin(t*37)*n1(t*9,31))*soft(TAP,OUT,t)*1.; a+=5*pulse(t,OUT,.35)+2.0*soft(GO-.2,GO+.3,t)+9*pulse(t,CATCH,.4)+5*soft(RAISE0,BOLT,t)+40*pulse(t,BOLT,.55)+4*(t>BOLT)*(1+.5*n1(t*11,32)); return float(max(a,.05))
def flash(t):
    """the three places in the clouds that light up"""
    f=np.array([.035,.05,.03])*(1+.5*n1(t,33))
    for t0,k,a,d in ((1.1,0,.9,.09),(1.24,0,.5,.16),(2.75,2,.8,.10),(3.95,1,1.2,.10),(4.1,1,.8,.2),(4.62,0,2.2,.10),(4.75,1,1.4,.25),(5.72,1,5.5,.07),(5.86,1,7.,.22),(6.02,2,2.5,.2),(6.6,0,3.5,.15),(7.15,1,4.,.12),(7.3,1,3.,.25),(CATCH,1,9,.3),(8.32,0,5,.10),(8.46,0,4,.16),(8.78,2,5,.12),(9.02,1,4,.10),(9.12,1,5,.2),(9.50,2,5,.14),(9.84,0,6,.12),(9.98,1,7,.2),(10.30,2,7,.12),(10.42,0,6,.15),(BOLT,1,30,.40),(BOLT,0,14,.35),(BOLT,2,14,.4),(11.35,0,10,.10),(11.50,1,9,.20),(11.85,2,8,.12),(12.20,2,11,.12),(12.34,1,7,.2),(12.72,0,11,.10),(12.84,0,7,.2),(13.15,1,13,.12),(13.32,2,9,.15),(14.7,0,.9,.12),(15.8,2,.8,.15)): f[k]+=a*pulse(t,t0,d)*(1+.4*n1(t*19,34+k))
    if GO-.8<t<END: f+=np.array([.055,.12,.055])*soft(GO-.8,8,t)
    return f
def crater(t): return 0. if t>=END else float(ease(OUT-.10,OUT+.42,t))
if __name__=='__main__':
    print('hero',HERO)
    for t in (0,3.6,4.5,4.7,5,5.5,6,6.35,6.6,6.9,7.2,7.5,7.8,7.95,8.05,8.5,9.1,10,10.4,13):
        R,p=ham(t); c=cam(t); print(t,'head',(p+R@HD).round(2),'cam',c[0].round(2),'look',c[1].round(2),'lens',round(c[2],1),'foc',round(c[3],2),'pw',round(power(t),1),'fl',flash(t).round(1))
