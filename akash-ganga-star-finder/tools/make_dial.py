"""Packs the Akash Ganga watch face's finished pictures into the few sheets the app draws the dial from, and makes the Earth's map.
Run from the galaxy render folder:  python make_dial.py PROJECT_DIR WATCHFACE_DIR"""
import sys,os,json,numpy as np,cv2; from PIL import Image
sys.path[:0]=[os.getcwd(),'../sky2']; A,W=sys.argv[1:3]; O=f'{A}/assets/dial'; os.makedirs(O,exist_ok=True); D=f'{W}/res/drawable-nodpi'; M=json.load(open(f'{W}/tools/assets.json')); pic=lambda n:Image.open(f'{D}/{n}.webp')
def rgba(n):
    a=np.asarray(pic(n).convert('RGBA')).copy(); a[a[...,3]==0]=0; return Image.fromarray(a)
pic('galaxy').convert('RGB').save(f'{O}/galaxy.jpg',quality=94,subsampling=0,optimize=True)
for n in('stars_0','stars_1','stars_2','frame','frame_lit','wedge','belt_0','belt_1','comet_0','comet_1','galaxy_aod','frame_aod'): rgba(n).save(f'{O}/{n}.png',optimize=True)
# small pieces share one sheet, two clear pixels apart
N=[f'minute_{i:02d}' for i in range(12)]+[f'hour_{i:02d}' for i in range(12)]+['minute_shadow','hour_shadow','corona_0','corona_1','minute_aod','hour_aod','sun','moon','meteor']; P={n:rgba(n) for n in N}; S=1024; sheet=Image.new('RGBA',(S,2*S)); rows=[]; T=[]
for n in sorted(N,key=lambda n:-P[n].height):
    w,h=P[n].size
    for r in rows:
        if h<=r[1] and r[2]+w+3<=S: break
    else: r=[rows[-1][0]+rows[-1][1]+3 if rows else 2,h,2]; rows.append(r)
    sheet.paste(P[n],(r[2],r[0])); m=M[n]; T.append((n,r[2],r[0],w,h,m['x'],m['y'],m['w'],m['h'])); r[2]+=w+3
H=(rows[-1][0]+rows[-1][1]+2+3)//4*4; sheet.crop((0,0,S,H)).save(f'{O}/parts.png',optimize=True); open(f'{O}/parts.tsv','w').write(f'sheet\t{S}\t{H}\n'+'\n'.join('\t'.join(f'{v:g}' if not isinstance(v,str) else v for v in t) for t in T)+'\n')
# the Earth: the same land, sea and cloud as on the watch face
import planet
f=[l for l in ('dl/E/package/src/assets/textures/earth-bmng-july-4k.jpg',) if os.path.exists(l)][0]; a=cv2.imread(f)[...,::-1].astype(np.float32)/255; a=cv2.resize(a,(1024,512),interpolation=cv2.INTER_AREA); a=np.clip(a+.5*(a-cv2.GaussianBlur(a,(0,0),3)),0,1)**2.2*3.3
c=np.clip(planet.noise(1024,512,14,6,5,.68)*.6+.02,0,1)[...,None]; g=(a@np.array([.25,.6,.15],np.float32))[...,None]; e=np.maximum(g+(a-g)*1.25,0)+np.array([.004,.022,.075],np.float32); e=e*(1-c)+c*1.75; e=cv2.resize(e.astype(np.float32),(512,256),interpolation=cv2.INTER_AREA)
Image.fromarray((np.clip(e/1.75,0,1)**(1/2.3)*255+.5).astype(np.uint8)).save(f'{A}/assets/earth.jpg',quality=92,subsampling=0,optimize=True)
print({x:os.path.getsize(f'{O}/{x}') for x in sorted(os.listdir(O))},'earth',os.path.getsize(f'{A}/assets/earth.jpg'),'sheet rows',rows)
