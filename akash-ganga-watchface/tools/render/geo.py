"""the view: facing south, sky slides sideways as it turns; every star keeps its true place"""
import numpy as np,math,json,cv2
TAU=2*math.pi; LAT=28.61; LON=77.21; NN=.62; F_=13.1; R=7.5; HY=-4.35; ZH=1720/17.4      # cone constant, scale, window radius, horizon height, hi-res pixels per unit
rho=lambda d:F_*np.tan(np.pi/4+np.radians(np.clip(d,-89.9,89))/2)**NN; irho=lambda r:np.degrees(2*np.arctan((np.maximum(r,1e-4)/F_)**(1/NN))-np.pi/2); PV=HY-float(rho(-(90-LAT)))      # PV: height of the turning point, below the picture
def fwd(H,d): t=np.radians(H)*NN; r=rho(d); return r*np.sin(t),PV+r*np.cos(t)       # hour angle (west positive) and declination in degrees
def inv(x,y): r=np.hypot(x,y-PV); return np.degrees(np.arctan2(x,y-PV))/NN,irho(r)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def altaz(x,y):
    """altitude and azimuth from south (west positive) of a point of the picture"""
    H,d=inv(x,y); H=np.radians(H); d=np.radians(d); f=math.radians(LAT); sa=math.sin(f)*np.sin(d)+math.cos(f)*np.cos(d)*np.cos(H); a=np.arcsin(np.clip(sa,-1,1)); az=np.arctan2(np.sin(H)*np.cos(d),np.cos(H)*np.cos(d)*math.sin(f)-np.sin(d)*math.cos(f)); return np.degrees(a),np.degrees(az)
def fb(n,o0,octs,seed,g=.6,m=None):
    m=m or n; o=np.zeros((m,n),np.float32);t=0;a=1
    for k in range(octs): q=o0*2**k; qm=max(2,round(q*m/n)); o+=a*cv2.resize(np.random.default_rng(seed+k).standard_normal((qm+3,q+3)).astype(np.float32),(n,m),interpolation=cv2.INTER_CUBIC); t+=a*a; a*=g
    return o/math.sqrt(t)
D='../data/sky/package/data/'; J=lambda f:json.load(open(D+f))['features']
SR=19.6; WS=round(2*SR*ZH); HS=round((SR+SR*math.cos(math.radians(180*NN))*-1+.3)*ZH); CX=WS/2; CY=SR*ZH      # star sheet: a fan that turns about its own centre
def sp(ra,de):
    """sheet pixel of a sky position, for hour angle -ra (sidereal time 0 at the top)"""
    H=(-np.asarray(ra,float)+180)%360-180; x,y=fwd(H,np.asarray(de,float)); return CX+x*ZH,CY-(y-PV)*ZH
