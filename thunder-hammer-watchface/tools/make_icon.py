"""make_icon.py WORK RES: the icon of the app, the charged hammer out of the film, round on nothing"""
import sys,cv2,numpy as np
i=cv2.imread(sys.argv[1]+'/f720/0214.png',-1).astype(np.float32)/65535; c,s=(338,372),236; i=i[c[1]-s:c[1]+s,c[0]-s:c[0]+s]; n=192; i=cv2.resize(i,(n,n),interpolation=cv2.INTER_AREA); i=np.clip(i+(i-cv2.GaussianBlur(i,(0,0),1.))*.5,0,1)
y,x=np.mgrid[0:n,0:n]; r=np.hypot(x-95.5,y-95.5); a=np.clip(95.5-r+.5,0,1); i=i*(1-np.clip((r/96-.62)/.38,0,1)**2*.85)[...,None]; cv2.imwrite(sys.argv[2]+'/mipmap-nodpi/ic_launcher.png',(np.dstack([np.clip(i,0,1),a])*255+.5).astype(np.uint8))
