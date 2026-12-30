"""stars and planets as they come forward: linear light + cover, on a patch of N px"""
import sys; sys.path[:0]=['../sky2']; import math,numpy as np,cv2; import star,planet
from star import ramp; P=900
star.PALS['amber']=ramp([(0,.16,.022,.004),(.15,.40,.075,.011),(.30,.82,.21,.030),(.45,1.35,.48,.08),(.60,2.0,.95,.21),(.75,2.7,1.6,.50),(.88,3.4,2.4,1.0),(1,4.4,3.5,1.9)])
star.PALS['white']=ramp([(0,.10,.15,.28),(.15,.28,.38,.62),(.30,.70,.88,1.25),(.45,1.25,1.48,1.9),(.60,1.9,2.12,2.55),(.75,2.7,2.9,3.2),(.88,3.5,3.65,3.9),(1,4.6,4.7,4.9)])
star.STARS.update(antares=dict(kind=1,pal='amber',spd=.030,rot=.0016,pr=[(1.05,.15,.09,.30,3.),(-2.0,.11,.07,.25,8.)]),vega=dict(kind=1,pal='white',spd=.045,rot=.0032,pr=[(.9,.08,.05,.0,5.)]))
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def tex():
    t='dl/E/package/src/assets/textures/'; r=lambda f:cv2.imread(t+f)[...,::-1].astype(np.float32)/255
    j=cv2.resize(r('jupiter-2k.jpg'),(4096,2048),interpolation=cv2.INTER_CUBIC).clip(0,1); j=j+.55*(j-cv2.GaussianBlur(j,(0,0),2.2)); g=j.mean(-1,keepdims=True); j=np.clip(g+(j-g)*.98,0,1)*np.array([1.03,.985,.90],np.float32); j=j**2.35
    s=cv2.resize(r('saturn-2k.jpg'),(2048,1024),interpolation=cv2.INTER_AREA); g=s@np.array([.3,.6,.1],np.float32); g=g.mean()*(g/g.mean())**1.5; s=s*.45+g[...,None]*np.array([1.06,.95,.74],np.float32)*.55; s=s+.8*(s-cv2.GaussianBlur(s,(1,0+1),0) if False else s-cv2.blur(s,(1,31))); planet.T.update(jup=j.astype(np.float32),sat=(np.clip(s,0,1)**2.3).astype(np.float32),ring=np.load('../sky2/cu/ring.npy'))
SIZE=dict(antares=1.95,vega=1.62,jupiter=2.65,saturn=1.92)                       # disc radius in face units (window 8.18)
def draw(name,f,R):
    """R: disc radius in px"""
    if name in('antares','vega'):
        a=star.star(name,f,P,R); y,x=np.ogrid[0:P,0:P]; r=np.hypot(x+.5-P/2,y+.5-P/2)/R; h=np.maximum(r-1,0); c=np.array(dict(antares=(1.,.50,.17),vega=(.66,.82,1.))[name],np.float32); a=a*.70*(1-ss(1.45,2.5,r))[...,None]; g=(1.05*np.exp(-h/.08)+.30*np.exp(-h/.32)+.055*np.exp(-h/1.0))*ss(.97,1.03,r)*(1-ss(P*.36/R,P*.5/R,r)); return (a+g[...,None]*c).astype(np.float32),(1-ss(.985,1.004,r)).astype(np.float32)
    if not planet.T: tex()
    E=planet.look; T=planet.T; no=np.zeros((0,7))
    if name=='jupiter':
        a=rad(-96+f*.075); D=7.; cam=np.array([D*math.cos(a),D*math.sin(a),-.55]); s=a-.72; sun=np.array([math.cos(s),math.sin(s),.10]); sun/=np.linalg.norm(sun); m=a-.40+f*.0016; mo=np.array([[2.9*math.cos(m),2.9*math.sin(m),-.22,.037,.95,.74,.32]]); o=planet.trace(P,cam,E(cam,(0,0,0),.16),R*math.sqrt(D*D-1),P/2,P/2,sun,.0649,T['jup'],4.62-f*.0060,T['ring'],False,mo,2); return o[...,:3]*1.42,o[...,3]
    u=f/150; a=rad(-62+13*u); el=rad(11+6*u); D=7.; cam=np.array([D*math.cos(a)*math.cos(el),D*math.sin(a)*math.cos(el),D*math.sin(el)]); s=a-1.02; se=rad(22); sun=np.array([math.cos(s)*math.cos(se),math.sin(s)*math.cos(se),math.sin(se)]); o=planet.trace(P,cam,E(cam,(0,0,0),.26),R*math.sqrt(D*D-1),P/2,P/2,sun,.0980,T['sat'],f*.004,T['ring'],True,no,2); return o[...,:3]*1.22,o[...,3]
rad=math.radians
