"""lit720.py k n : the resting scene in its four lights, and the last flash seen from the camera of the resting scene. 720 px, 16 bit"""
import sys,os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; T=__import__('os').environ['FILM']+'/'; U=T+'end/'; [os.makedirs(U+d,exist_ok=True) for d in ('lit','src','end720')]; sys.path.insert(0,T); os.chdir(T)
import post,cv2,numpy as np; k,n=int(sys.argv[1]),int(sys.argv[2]); v0=post.view
def save(o,i): cv2.imwrite(o[:-4]+'.tmp.png',(np.clip(i,0,1)[...,::-1]*65535+.5).astype(np.uint16)); os.rename(o[:-4]+'.tmp.png',o)
for j,d in enumerate(('lit_0','lit_l','lit_r','lit_p')):
    o=U+f'lit/{d}.png'
    if j%n==k and not os.path.exists(o): save(o,post.finish(170,d))
post.view=lambda t:v0(170/48) if t>=post.END else v0(t)
if k==0:
    for f in range(653,720):
        for q in 'iz':
            p=U+f'src/{q}{f:04d}.exr'; os.path.lexists(p) or os.symlink(T+f'lit_0/{q}0170.exr',p)
import time; time.sleep(1)
for f in range(653+k,720,n):
    o=U+f'end720/{f:04d}.png'
    if not os.path.exists(o): save(o,post.finish(f,U+'src'))
