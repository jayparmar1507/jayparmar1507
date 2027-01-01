"""bake.py k n [from to]: the finished scene alone, 720 px, 16 bit, without watch, date or digits"""
import sys,os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; k,n=int(sys.argv[1]),int(sys.argv[2]); a,b=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (165,720)
import post,cv2,numpy as np; os.makedirs('f720',exist_ok=True)
for f in range(a+k,b,n):
    o=f'f720/{f:04d}.png'
    if os.path.exists(o): continue
    i=post.finish(f,'all'); cv2.imwrite(o[:-4]+'.tmp.png',(np.clip(i,0,1)[...,::-1]*65535+.5).astype(np.uint16)); os.rename(o[:-4]+'.tmp.png',o)
