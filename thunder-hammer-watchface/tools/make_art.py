"""make_art.py WORK OUT: the pictures of the resting face, from the rendered scene.
WORK is the folder of the film scripts (tools/film) with the baked film in f720 and the scene in four lights in lit_l, lit_r, lit_p; OUT is assets/."""
import os,sys,types,struct
W,O=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; os.environ.setdefault('FT',W+'/../wf/fonts/f500.ttf'); os.chdir(W); sys.path.insert(0,W); sys.argv=['x','all']
import cv2,numpy as np; from PIL import Image,ImageFont,ImageDraw
def big(dial):      # the finishing script, drawn for another size of the dial
    m=types.ModuleType('post%d'%dial); m.__file__=W+'/post.py'; exec(compile(open(W+'/post.py').read().replace('DIAL=800','DIAL=%d'%dial),'post.py','exec'),m.__dict__); return m
N=450; P=big(4*N); S=P.S; rr=np.hypot(P.XX,P.YY); R=(1-P.soft(.955,.998,rr))*(1-.60*P.soft(.68,.97,rr)); small=lambda a:cv2.resize(a.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)
def save(n,a): a=np.clip(a,0,1); Image.fromarray((a*255+.5).astype(np.uint8),{3:'RGB',4:'RGBA'}[a.shape[-1]]).save(f'{O}/{n}.png',optimize=True); print(n,os.path.getsize(f'{O}/{n}.png')//1024,'KB')
yy,xx=np.mgrid[0:N,0:N]; r=np.hypot((xx+.5)/N*2-1,(yy+.5)/N*2-1)
def dress(i,sharp=.55):       # from 720 to the size of the glass, crisp, sinking into the black edge
    i=np.clip(cv2.resize(i.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA),0,1); i=np.clip(i+(i-cv2.GaussianBlur(i,(0,0),.8))*sharp,0,1).astype(np.float64); hi=P.soft(.55,.95,i.min(-1)); return i*((1-P.soft(.955,.998,r))*(1-.60*P.soft(.68,.97,r)*(1-.55*hi)))[...,None]**(1.60,1.16,.86)
if __name__=='__main__':
    base=cv2.imread('f720/0170.png',-1)[...,::-1]/65535.; z=cv2.imread('all/z0170.exr',-1); z=(z if z.ndim==2 else z[...,2]).astype(np.float64); zero=P.finish(170,'lit_0')
    near=np.where(z>900,0,np.clip(.62/np.maximum(z,.1),.016,1)); near=cv2.morphologyEx(near.astype(np.float32),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); sky=near<.01; n=cv2.resize(near,(N,N),interpolation=cv2.INTER_AREA); far=cv2.resize(sky.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)>.5; n=np.where(far,0,np.maximum(n,.02)); n=np.maximum(n,np.where(n>.12,n,cv2.dilate(np.where((n>.30)&(n<.50),n,0).astype(np.float32),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))))); n=np.maximum(n,np.where(cv2.dilate((n>0).astype(np.uint8),np.ones((3,3),np.uint8))>0,.02,0));      # the edge itself does not drift with the clouds
    print('depth of the hammer',near[int(.52*720),int(.48*720)])
    save('night',np.dstack([dress(base,.42),n]))
    for name,d in (('left','lit_l'),('right','lit_r'),('rune','lit_p')): save(name,dress(np.clip(base+(P.finish(170,d)-zero),0,1),.30))      # only what the light adds, so the noise of the renders stays out
    k=P.marks(np.zeros((4*N,4*N,3)),1.); w=P.marks(np.ones((4*N,4*N,3)),1.); save('marks',np.dstack([small(k*R[...,None]),small(1-np.clip((w-k).mean(-1),0,1))]))
    q=P.aod(); an=np.arctan2(P.XX,-P.YY)%(2*np.pi); hr=np.round(an/(np.pi/6)); dh=np.abs(an-hr*np.pi/6)*rr; q=P.over(q*1.15,(.50,.57,.66),P.aa(np.maximum(dh-.0034-.0012*(hr%3==0),np.maximum(.868-.033*(hr%3==0)-rr,rr-.940)))); q=q*(1-P.soft(.955,.998,rr))[...,None]; save('quiet',np.dstack([small(q),small(P.FR/1.1)]))
    rs=np.random.RandomState(4); M=256; f=np.fft.fftfreq(M)*M; fy,fx=np.meshgrid(f,f,indexing='ij')
    def cloud(p,lo,sx=1.): a=np.fft.ifft2(np.fft.fft2(rs.normal(size=(M,M)))*np.maximum(np.hypot(fx*sx,fy),lo)**-p*(np.hypot(fx,fy)>0)).real; a=(a-a.mean())/a.std(); return np.clip(.5+a*.19,0,1)
    save('noise',np.dstack([cloud(1.5,2),cloud(1.7,2),rs.uniform(0,1,(M,M))]))
    g=[]; sheet=np.zeros((96,512)); x=y=0; row=0
    for s,(chars,font,size) in enumerate((('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789','f600',15.5),('0123456789:','f500',25))):
        F=ImageFont.truetype(W+f'/../wf/fonts/{font}.ttf',int(size*8)); up,dn=F.getmetrics(); hh=int(np.ceil((up+dn)/8))+2; x=0; y+=row; row=hh; gap=(2.2,1.3)[s]
        for c in chars:
            adv=F.getlength(c)/8; wd=int(np.ceil(adv))+4; im=Image.new('L',(wd*8,hh*8)); ImageDraw.Draw(im).text((16,8),c,255,F); a=np.asarray(im.resize((wd,hh),Image.BOX),float)/255
            if x+wd>512: x=0; y+=hh
            sheet[y:y+hh,x:x+wd]=a; g.append((s,ord(c),x,y,wd,hh,int(round((adv+gap)*64)))); x+=wd
        if s==0: g.append((0,32,0,0,1,1,int(round((size*.30+gap)*64))))
    h=y+row; open(O+'/letters.bin','wb').write(struct.pack('>HHH',512,h,len(g))+b''.join(struct.pack('>7H',*q) for q in g)+(np.clip(sheet[:h],0,1)*255+.5).astype(np.uint8).tobytes()); print('letters',h,len(g))
