import sys; sys.path[:0]=['../ec2']; import numpy as np,OpenEXR,cv2; from PIL import Image
def ex(p):
    with OpenEXR.File(p) as q: c=q.channels(); k=next(k for k in c if k.endswith('RGBA') or k.endswith('RGB')); a=np.asarray(c[k].pixels).astype(np.float32)
    return np.nan_to_num(a if a.shape[-1]==4 else np.dstack([a,np.ones(a.shape[:2],np.float32)]))
def film(x,e=1.0):
    x=np.maximum(x,0)*e*1.12; m=x.max(-1,keepdims=True); t=(1-np.exp(-1.55*np.maximum(m-.0025,0)))**1.10; c=x/np.maximum(m,1e-5); w=np.clip((t-.75)/.25,0,1)**2*.5; c=c*(1-w)+w; o=np.clip(c*t,0,1); return np.where(o<.0031308,12.92*o,1.055*o**(1/2.4)-.055).astype(np.float32)
if __name__=='__main__': Image.fromarray((np.hstack([film(ex(p)[...,:3]) for p in sys.argv[2:]])*255).astype(np.uint8)).save(sys.argv[1])
