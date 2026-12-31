"""Takes the belt of small rocks and the meteor from the first Akash Ganga watch face's finished pictures, and makes the Earth's map.
Run from the galaxy render folder:  python make_dial.py PROJECT_DIR WATCHFACE_DIR"""
import sys,os,numpy as np,cv2; from PIL import Image
sys.path[:0]=[os.getcwd(),'../sky2']; A,W=sys.argv[1:3]; O=f'{A}/assets/dial'; os.makedirs(O,exist_ok=True); D=f'{W}/res/drawable-nodpi'; pic=lambda n:Image.open(f'{D}/{n}.webp')
def rgba(n):
    a=np.asarray(pic(n).convert('RGBA')).copy(); a[a[...,3]==0]=0; return Image.fromarray(a)

for n in('belt_0','belt_1','meteor'): rgba(n).save(f'{O}/{n}.png',optimize=True)
# the Earth: the same land, sea and cloud as on the watch face
import planet
f=[l for l in ('dl/E/package/src/assets/textures/earth-bmng-july-4k.jpg',) if os.path.exists(l)][0]; a=cv2.imread(f)[...,::-1].astype(np.float32)/255; a=cv2.resize(a,(1024,512),interpolation=cv2.INTER_AREA); a=np.clip(a+.5*(a-cv2.GaussianBlur(a,(0,0),3)),0,1)**2.2*3.3
c=np.clip(planet.noise(1024,512,14,6,5,.68)*.6+.02,0,1)[...,None]; g=(a@np.array([.25,.6,.15],np.float32))[...,None]; e=np.maximum(g+(a-g)*1.25,0)+np.array([.004,.022,.075],np.float32); e=e*(1-c)+c*1.75; e=cv2.resize(e.astype(np.float32),(512,256),interpolation=cv2.INTER_AREA)
Image.fromarray((np.clip(e/1.75,0,1)**(1/2.3)*255+.5).astype(np.uint8)).save(f'{A}/assets/earth.jpg',quality=92,subsampling=0,optimize=True)
print({x:os.path.getsize(f'{O}/{x}') for x in sorted(os.listdir(O))},'earth',os.path.getsize(f'{A}/assets/earth.jpg'))
