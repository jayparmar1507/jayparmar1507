"""make_film.py WORK OUT.bin [quality]: packs the baked film for the watch: see Film.java for the file, and Shaders.FILM_F for the lifted dark parts"""
import io,os,struct,sys; Q=int(sys.argv[3]) if len(sys.argv)>3 else 88; out=os.path.abspath(sys.argv[2]); sys.argv=[sys.argv[0],sys.argv[1],os.path.dirname(out)]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
import make_art as A; from make_art import np,cv2,Image; TAP=3.6; FIRST,LAST=173,int(14.95*48)
def one(f):
    p=f'f720_end/{f:04d}.png'      # the end, seen from where the resting face is seen, so that the picture does not shift when the watch comes back
    if not os.path.exists(p): p=f'f720/{f:04d}.png'
    if not os.path.exists(p): return None
    i=cv2.imread(p,-1)[...,::-1]/65535.; q=f/48-TAP; h=i.shape[0]
    if q<.75: y,x=np.mgrid[0:h,0:h]; e=np.hypot((x+.5)/h*2-1-.02,(y+.5)/h*2-1-.05); i=i+((np.exp(-((e-.05-q*1.9)/.014)**2)*.45+np.exp(-((e-.03-q*1.4)/.04)**2)*.16+np.exp(-(e/.07)**2)*.7*np.exp(-q*9))*np.clip(1-q/.65,0,1))[...,None]*np.array([.70,.86,1.])      # the ring that runs out from the touch
    i=A.dress(i)**(1/1.5); b=io.BytesIO(); Image.fromarray((np.clip(i,0,1)*255+.5).astype(np.uint8)).save(b,'JPEG',quality=Q,subsampling=2,optimize=True); return b.getvalue()
if __name__=='__main__':
    with ProcessPoolExecutor(2) as e: l=list(e.map(one,range(FIRST,LAST+1),chunksize=8))
    for k in range(len(l)):
        if l[k] is None: l[k]=l[k-1]; print('missing',k+FIRST,end=' ')
    open(out,'wb').write(struct.pack('>I',len(l))+b''.join(struct.pack('>I',len(x)) for x in l)+b''.join(l)); print(len(l),'pictures,',os.path.getsize(out)//1024,'KB, largest',max(map(len,l))//1024,'KB')
