"""what he does, second by second. The hammer reaches his hand at CATCH, the bolt strikes at BOLT"""
import numpy as np,pose; from noise import soft,fbm; from pose import B,I,U
CATCH,RAISE0,RAISE1,BOLT,END=8.0,9.55,10.4,10.75,13.6
def ease(a,b,t): t=np.clip((t-a)/(b-a),0,1); return t*t*t*(t*(t*6-15)+10)
def n1(t,s): return float(fbm(np.array([t*1.3+s*7.7]),np.array([s*3.1]),0.,3,s)[0])
W_,C_,R_=pose.wait(),pose.caught(),pose.raised()
def at(t):
    """moves the bones of B to where they are at t"""
    k=float(ease(CATCH-.02,CATCH+.34,t)); back=.20*np.exp(-max(t-CATCH,0)*5)*np.sin(max(t-CATCH,0)*13) if t>CATCH else 0.; mv=pose.mix(W_,C_,np.clip(k+back,-.1,1.15)); r=float(ease(RAISE0,RAISE1,t))
    if r>0: mv=pose.mix(mv,R_,r)
    hit=np.exp(-max(t-BOLT,0)*2.2) if t>BOLT else 0.; sh=(.35+2.2*hit)
    mv['spine04']=('rot',(1,0,0),1.2*np.sin(t*2.1)+sh*.5*n1(t*6,3)); mv['spine01']=('rot',(0,0,1),sh*.8*n1(t*5,4))
    hr=float(ease(RAISE0,RAISE1,t)); mv['head']=[('rot',(0,0,1),-10*(1-hr)-7*hr-6*(1-float(ease(CATCH-.3,CATCH+.2,t)))),('rot',(1,0,0),9*hr),('rot',(1,0,0),1.2*n1(t,5)+3*hit),('rot',(0,0,1),1.5*n1(t,6))]
    close=float(soft(CATCH-.07,CATCH+.03,t)); pose.fingers('R',close+.02,mv,1-close); pose.fingers('L',.35+.75*float(soft(CATCH,CATCH+.5,t)),mv); pose.solve(mv); return mv
def eyes(t):
    """the light in his eyes: wakes the moment the hammer is in the hand"""
    if t<CATCH: return 0.
    a=float(soft(CATCH,CATCH+.16,t)); f=1+.35*np.exp(-(t-CATCH)*3)*np.sin(t*70)+.12*n1(t*7,9); return a*f*(1+1.4*np.exp(-max(t-BOLT,0)*1.6)*(t>BOLT))
def wind(t):
    """how hard it blows round him: a push when the hammer lands, a bigger one when the bolt strikes"""
    g=3.3+1.1*n1(t*.9,11)
    for t0,a,d in ((CATCH,5.0,2.4),(BOLT,7.5,1.7)): g+=a*np.exp(-max(t-t0,0)*d)*(t>t0)*float(soft(t0,t0+.06,t))
    return g
