"""between.py dir n k : pictures between rendered ones, where things only drift: both neighbours are moved along and blended"""
import os,sys; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; import cv2,numpy as np,plan; cv2.setNumThreads(1); D=sys.argv[1]; n=int(sys.argv[2]); k=int(sys.argv[3]); O=sys.argv[4]; os.makedirs(O,exist_ok=True)
rd=lambda p:cv2.imread(p,-1)[...,:3].astype(np.float32); tm=lambda i:(np.clip(i.mean(-1)*3.5,0,1)**.45*255).astype(np.uint8)
for a,b in plan.gaps[k::n]:
    if b==653: continue
    f=[D+f'/i{x:04d}.exr' for x in (a,b)]; zf=[x.replace('/i','/z') for x in f]
    if not all(map(os.path.exists,f+zf)): print('missing',a,b); continue
    if all(os.path.exists(O+f'/z{j:04d}.exr') for j in range(a+1,b)): continue
    A,B=map(rd,f); ZA,ZB=map(rd,zf); g=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g.setFinestScale(0); s=6 if b-a>2 else 3; ab=cv2.GaussianBlur(g.calc(tm(A),tm(B),None),(0,0),s); ba=cv2.GaussianBlur(g.calc(tm(B),tm(A),None),(0,0),s); h,w=A.shape[:2]; y,x=np.mgrid[0:h,0:w].astype(np.float32); m=lambda i,fl,q,it=cv2.INTER_CUBIC:cv2.remap(i,x+fl[...,0]*q,y+fl[...,1]*q,it,borderMode=cv2.BORDER_REPLICATE)
    for j in range(a+1,b): q=(j-a)/(b-a); o=m(A,ab,-q)*(1-q)+m(B,ba,-(1-q))*q; cv2.imwrite(O+f'/i{j:04d}.exr',np.maximum(o,0),[cv2.IMWRITE_EXR_TYPE,cv2.IMWRITE_EXR_TYPE_HALF]); cv2.imwrite(O+f'/z{j:04d}.exr',m(ZA if q<.5 else ZB,ab if q<.5 else ba,-q if q<.5 else -(1-q),cv2.INTER_NEAREST))
